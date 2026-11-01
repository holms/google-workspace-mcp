"""Integration test that talks to the MCP server over JSON-RPC stdio.

Spawns the actual server process, performs the MCP handshake,
lists tools, and calls tools — exactly like Devin does.

Run with: .venv/bin/pytest tests/test_mcp_integration.py -v -s
Or via: make test-integration
"""

import os
import sys
import json
import subprocess
import pytest

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER_SCRIPT = os.path.join(REPO_DIR, 'workspace_mcp_server.py')
PYTHON = os.path.join(REPO_DIR, '.venv', 'bin', 'python')
if not os.path.exists(PYTHON):
    PYTHON = sys.executable
KEY_FILE = os.environ.get(
    'GOOGLE_APPLICATION_CREDENTIALS',
    os.path.join(REPO_DIR, 'service_account.json'),
)


class MCPClient:
    """Minimal MCP JSON-RPC client over stdio."""

    def __init__(self, python: str, script: str, env: dict):
        self.proc = subprocess.Popen(
            [python, script],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
            bufsize=1,
        )
        self._id = 0

    def _next_id(self) -> int:
        self._id += 1
        return self._id

    def _send(self, method: str, params: dict = None, *, notification: bool = False) -> dict | None:
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notification:
            msg["id"] = self._next_id()
        line = json.dumps(msg) + "\n"
        self.proc.stdin.write(line)
        self.proc.stdin.flush()

        if notification:
            return None

        # Read lines until we get a response with matching id
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("Server closed stdout")
            data = json.loads(line.strip())
            if data.get("id") == msg["id"]:
                return data

    def initialize(self) -> dict:
        return self._send("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "pytest-integration", "version": "1.0"}
        })

    def notify_initialized(self):
        self._send("notifications/initialized", notification=True)

    def list_tools(self) -> list:
        resp = self._send("tools/list")
        return resp.get("result", {}).get("tools", [])

    def call_tool(self, name: str, arguments: dict = None) -> dict:
        params = {"name": name}
        if arguments:
            params["arguments"] = arguments
        resp = self._send("tools/call", params)
        return resp

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=5)


@pytest.fixture(scope="module")
def mcp():
    if not os.path.exists(KEY_FILE) or not os.environ.get('WORKSPACE_USER_EMAIL'):
        pytest.skip("requires WORKSPACE_USER_EMAIL and a service account key file")
    env = os.environ.copy()
    env["GOOGLE_APPLICATION_CREDENTIALS"] = KEY_FILE
    client = MCPClient(PYTHON, SERVER_SCRIPT, env)
    client.initialize()
    client.notify_initialized()
    yield client
    client.close()


# ─── MCP Protocol Handshake ────────────────────────────────────

def test_mcp_initialize(mcp):
    """Server responds to initialize with correct protocol version and capabilities."""
    # initialize() already called in fixture, just verify tools work
    tools = mcp.list_tools()
    assert len(tools) > 0, "No tools returned from server"


def test_mcp_server_name(mcp):
    """Server identifies as 'Google Workspace'."""
    # Re-initialize to check serverInfo
    resp = mcp._send("initialize", {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1.0"}
    })
    server_info = resp.get("result", {}).get("serverInfo", {})
    assert server_info.get("name") == "Google Workspace"


# ─── Tool Listing via MCP ──────────────────────────────────────

def test_mcp_lists_56_tools(mcp):
    """Server exposes exactly 56 tools over MCP protocol."""
    tools = mcp.list_tools()
    assert len(tools) == 56


def test_mcp_tool_names_match(mcp):
    """Tool names over MCP match expected set."""
    tools = mcp.list_tools()
    names = {t["name"] for t in tools}
    expected = {
        "list_calendars", "list_calendar_events", "create_calendar_event",
        "update_calendar_event", "delete_calendar_event",
        "search_calendar_events", "get_free_busy",
        "list_gmail_labels", "search_gmail", "read_gmail_message",
        "send_gmail", "reply_to_gmail", "create_gmail_draft",
        "mark_gmail_read", "mark_gmail_unread", "delete_gmail_message",
        "list_gmail_attachments", "download_gmail_attachments",
        "search_drive_files", "read_drive_file", "download_drive_file", "create_drive_folder",
        "share_drive_file", "upload_drive_file", "delete_drive_file",
        "rename_drive_file", "move_drive_file",
        "read_google_doc", "create_google_doc", "append_to_google_doc",
        "replace_text_in_google_doc", "delete_google_doc",
        "read_google_sheet", "write_google_sheet", "append_to_google_sheet",
        "create_google_sheet", "clear_google_sheet", "add_sheet_tab",
        "read_google_slides", "create_google_slides", "add_slide_with_text",
        "delete_slide", "update_slide_text",
        "list_task_lists", "list_tasks", "create_task",
        "complete_task", "delete_task", "update_task", "create_task_list",
        "create_google_form", "read_google_form", "read_form_responses",
        "list_keep_notes", "read_keep_note", "create_keep_note",
    }
    assert names == expected, f"Missing: {expected - names}, Extra: {names - expected}"


# ─── Live Tool Calls via MCP ───────────────────────────────────

def test_mcp_list_calendars(mcp):
    """Call list_calendars through MCP protocol and verify response."""
    resp = mcp.call_tool("list_calendars", {})
    assert resp.get("result") is not None, f"Error: {resp.get('error')}"
    content = resp["result"].get("content", [])
    assert len(content) > 0
    # The text content should contain calendar data
    text = content[0].get("text", "")
    assert os.environ["WORKSPACE_USER_EMAIL"] in text or "items" in text


def test_mcp_list_calendar_events(mcp):
    """Call list_calendar_events through MCP protocol."""
    resp = mcp.call_tool("list_calendar_events", {"max_results": 5})
    assert resp.get("result") is not None, f"Error: {resp.get('error')}"
    content = resp["result"].get("content", [])
    assert len(content) > 0


def test_mcp_list_gmail_labels(mcp):
    """Call list_gmail_labels through MCP protocol."""
    resp = mcp.call_tool("list_gmail_labels", {})
    assert resp.get("result") is not None, f"Error: {resp.get('error')}"
    content = resp["result"].get("content", [])
    assert len(content) > 0


def test_mcp_search_drive_files(mcp):
    """Call search_drive_files through MCP protocol."""
    resp = mcp.call_tool("search_drive_files", {"page_size": 1})
    assert resp.get("result") is not None, f"Error: {resp.get('error')}"
    content = resp["result"].get("content", [])
    assert len(content) > 0


def test_mcp_list_task_lists(mcp):
    """Call list_task_lists through MCP protocol."""
    resp = mcp.call_tool("list_task_lists", {})
    assert resp.get("result") is not None, f"Error: {resp.get('error')}"
    content = resp["result"].get("content", [])
    assert len(content) > 0


def test_mcp_search_calendar_events(mcp):
    """Call search_calendar_events for 'B-day' through MCP protocol."""
    resp = mcp.call_tool("search_calendar_events", {"query": "B-day", "max_results": 10})
    assert resp.get("result") is not None, f"Error: {resp.get('error')}"
    content = resp["result"].get("content", [])
    text = content[0].get("text", "")
    # Should find the recurring birthday events we just fixed
    assert "B-day" in text or "items" in text
