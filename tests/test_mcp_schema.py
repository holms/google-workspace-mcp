"""Test suite for MCP tool schema validation.

Verifies that every registered MCP tool has:
- A valid name (snake_case, no collisions)
- A meaningful description
- Correct input schema (required vs optional params, types)
- Proper return type annotations

Run with: .venv/bin/pytest tests/test_mcp_schema.py -v
"""

import asyncio
import inspect
import os
import sys
import pytest
from typing import get_type_hints, List, Dict, Any, Optional

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_DIR)

import workspace_mcp_server


@pytest.fixture(scope="module")
def all_tools():
    """Load all MCP tools once."""
    return asyncio.run(workspace_mcp_server.mcp.list_tools())


# ─── Tool Registration ─────────────────────────────────────────

def test_tool_count(all_tools):
    """Verify we have the expected number of tools."""
    assert len(all_tools) == 55, f"Expected 55 tools, got {len(all_tools)}"


def test_no_duplicate_names(all_tools):
    """No two tools should share the same name."""
    names = [t.name for t in all_tools]
    duplicates = [n for n in names if names.count(n) > 1]
    assert not duplicates, f"Duplicate tool names: {duplicates}"


def test_all_names_snake_case(all_tools):
    """All tool names must be snake_case."""
    for t in all_tools:
        assert t.name.replace('_', '').replace('2', '').isalnum(), \
            f"Tool name '{t.name}' is not valid snake_case"
        assert '_' in t.name or t.name.islower(), \
            f"Tool name '{t.name}' should use snake_case"


# ─── Tool Descriptions ─────────────────────────────────────────

def test_all_tools_have_description(all_tools):
    """Every tool must have a non-empty description."""
    for t in all_tools:
        assert t.description, f"Tool '{t.name}' has no description"
        assert len(t.description) > 10, \
            f"Tool '{t.name}' description too short: '{t.description}'"


# ─── Tool Input Schemas ────────────────────────────────────────

def test_all_tools_have_input_schema(all_tools):
    """Every tool must have a parameters schema."""
    for t in all_tools:
        assert t.parameters is not None, f"Tool '{t.name}' has no parameters"
        assert 'properties' in t.parameters, \
            f"Tool '{t.name}' parameters missing 'properties'"
        assert 'type' in t.parameters, \
            f"Tool '{t.name}' parameters missing 'type'"


def test_required_params_have_types(all_tools):
    """Every parameter in the schema must have a type."""
    for t in all_tools:
        props = t.parameters.get('properties', {})
        for param_name, param_schema in props.items():
            assert 'type' in param_schema or 'anyOf' in param_schema, \
                f"Tool '{t.name}' param '{param_name}' missing type"


def test_required_params_list_valid(all_tools):
    """Required params must exist in properties."""
    for t in all_tools:
        props = t.parameters.get('properties', {})
        required = t.parameters.get('required', [])
        for r in required:
            assert r in props, \
                f"Tool '{t.name}' required param '{r}' not in properties"


# ─── Per-Service Tool Counts ───────────────────────────────────

def test_calendar_tools(all_tools):
    cal = [t for t in all_tools if 'calendar' in t.name or 'free_busy' in t.name]
    assert len(cal) == 7, f"Expected 7 calendar tools, got {len(cal)}"


def test_gmail_tools(all_tools):
    gmail = [t for t in all_tools if 'gmail' in t.name]
    assert len(gmail) == 11, f"Expected 11 gmail tools, got {len(gmail)}"


def test_drive_tools(all_tools):
    drive = [t for t in all_tools if 'drive' in t.name]
    assert len(drive) == 8, f"Expected 8 drive tools, got {len(drive)}"


def test_docs_tools(all_tools):
    docs = [t for t in all_tools if 'google_doc' in t.name]
    assert len(docs) == 5, f"Expected 5 docs tools, got {len(docs)}"


def test_sheets_tools(all_tools):
    sheets = [t for t in all_tools if 'sheet' in t.name]
    assert len(sheets) == 6, f"Expected 6 sheets tools, got {len(sheets)}"


def test_slides_tools(all_tools):
    slides = [t for t in all_tools if 'slide' in t.name]
    assert len(slides) == 5, f"Expected 5 slides tools, got {len(slides)}"


def test_tasks_tools(all_tools):
    tasks = [t for t in all_tools if 'task' in t.name]
    assert len(tasks) == 7, f"Expected 7 tasks tools, got {len(tasks)}"


def test_forms_tools(all_tools):
    forms = [t for t in all_tools if 'form' in t.name]
    assert len(forms) == 3, f"Expected 3 forms tools, got {len(forms)}"


def test_keep_tools(all_tools):
    keep = [t for t in all_tools if 'keep' in t.name]
    assert len(keep) == 3, f"Expected 3 keep tools, got {len(keep)}"


# ─── Specific Tool Schema Checks ───────────────────────────────

def test_create_calendar_event_schema(all_tools):
    """Verify create_calendar_event has the right required params."""
    tool = next(t for t in all_tools if t.name == 'create_calendar_event')
    required = tool.parameters.get('required', [])
    assert 'summary' in required
    assert 'start_iso' in required
    assert 'end_iso' in required
    assert 'description' not in required
    assert 'calendar_id' not in required


def test_send_gmail_schema(all_tools):
    """Verify send_gmail has the right required params."""
    tool = next(t for t in all_tools if t.name == 'send_gmail')
    required = tool.parameters.get('required', [])
    assert 'to' in required
    assert 'subject' in required
    assert 'body' in required
    assert 'cc' not in required


def test_write_google_sheet_schema(all_tools):
    """Verify write_google_sheet has the right required params."""
    tool = next(t for t in all_tools if t.name == 'write_google_sheet')
    required = tool.parameters.get('required', [])
    assert 'spreadsheet_id' in required
    assert 'range_name' in required
    assert 'values' in required


def test_create_task_schema(all_tools):
    """Verify create_task has the right required params."""
    tool = next(t for t in all_tools if t.name == 'create_task')
    required = tool.parameters.get('required', [])
    assert 'task_list_id' in required
    assert 'title' in required
    assert 'notes' not in required
    assert 'due_iso' not in required


def test_search_gmail_schema(all_tools):
    """Verify search_gmail has the right required params."""
    tool = next(t for t in all_tools if t.name == 'search_gmail')
    required = tool.parameters.get('required', [])
    assert 'query' in required
    assert 'max_results' not in required


def test_get_free_busy_schema(all_tools):
    """Verify get_free_busy has the right required params."""
    tool = next(t for t in all_tools if t.name == 'get_free_busy')
    required = tool.parameters.get('required', [])
    assert 'time_min_iso' in required
    assert 'time_max_iso' in required
    assert 'calendar_ids' not in required
