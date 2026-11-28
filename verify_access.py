#!/usr/bin/env python3
"""Backwards-compatible shim — the implementation lives in mcp_server.verify
and is installed as the google-workspace-headless-mcp-verify console script."""

from mcp_server.verify import main

if __name__ == '__main__':
    main()
