#!/usr/bin/env python3
"""Quick MCP CLI client — calls tools through the real MCP JSON-RPC protocol.

Usage:
    .venv/bin/python mcp_cli.py <tool_name> ['<json_arguments>']

Example:
    .venv/bin/python mcp_cli.py list_calendar_events '{"calendar_id": "you@example.com"}'
"""

import json
import os
import subprocess
import sys

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON = os.path.join(REPO_DIR, '.venv', 'bin', 'python')
if not os.path.exists(PYTHON):
    PYTHON = sys.executable
SERVER = os.path.join(REPO_DIR, 'workspace_mcp_server.py')
KEY_FILE = os.path.join(REPO_DIR, 'service_account.json')


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    tool_name = sys.argv[1]
    tool_args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}

    env = {**os.environ}
    env.setdefault('GOOGLE_APPLICATION_CREDENTIALS', KEY_FILE)
    proc = subprocess.Popen(
        [PYTHON, SERVER],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1, env=env,
    )
    _id = 0

    def send(method, params=None, notification=False):
        nonlocal _id
        msg = {'jsonrpc': '2.0', 'method': method}
        if params:
            msg['params'] = params
        if not notification:
            _id += 1
            msg['id'] = _id
        proc.stdin.write(json.dumps(msg) + '\n')
        proc.stdin.flush()
        if notification:
            return None
        while True:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError('Server closed stdout')
            data = json.loads(line.strip())
            if data.get('id') == _id:
                return data

    # MCP handshake
    send('initialize', {
        'protocolVersion': '2024-11-05',
        'capabilities': {},
        'clientInfo': {'name': 'mcp-cli', 'version': '1.0'},
    })
    send('notifications/initialized', notification=True)

    resp = send('tools/call', {'name': tool_name, 'arguments': tool_args})

    if resp.get('result', {}).get('isError'):
        print(resp['result']['content'][0]['text'], file=sys.stderr)
        sys.exit(1)

    content = resp['result']['content'][0]['text']
    try:
        print(json.dumps(json.loads(content), indent=2, ensure_ascii=False))
    except (json.JSONDecodeError, TypeError):
        print(content)

    proc.stdin.close()
    proc.wait(timeout=5)


if __name__ == '__main__':
    main()
