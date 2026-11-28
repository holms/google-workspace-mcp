#!/usr/bin/env python3
"""Backwards-compatible entry point — the real implementation lives in
mcp_server.main. New installs should use the console script or
`uvx google-workspace-headless-mcp` instead."""

from mcp_server.main import main

if __name__ == "__main__":
    main()
