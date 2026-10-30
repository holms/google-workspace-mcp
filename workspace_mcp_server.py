#!/usr/bin/env python3
"""
FastMCP Google Workspace Server for Devin.
Entry point — imports and registers all tool modules.
Uses Service Account authentication with domain-wide delegation
(impersonated user set via WORKSPACE_USER_EMAIL).
"""

from fastmcp import FastMCP
from mcp_server import calendar, gmail, drive, docs, sheets, slides, tasks, forms, keep

mcp = FastMCP("Google Workspace")

# Register all tool modules
calendar.register(mcp)
gmail.register(mcp)
drive.register(mcp)
docs.register(mcp)
sheets.register(mcp)
slides.register(mcp)
tasks.register(mcp)
forms.register(mcp)
keep.register(mcp)


if __name__ == "__main__":
    mcp.run()
