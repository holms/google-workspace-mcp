"""Server assembly and console entry point for google-workspace-headless-mcp."""

from fastmcp import FastMCP

from mcp_server import calendar, docs, drive, forms, gmail, keep, sheets, slides, tasks


def create_server() -> FastMCP:
    """Build the FastMCP server with every Workspace service registered."""
    mcp = FastMCP("Google Workspace")
    calendar.register(mcp)
    gmail.register(mcp)
    drive.register(mcp)
    docs.register(mcp)
    sheets.register(mcp)
    slides.register(mcp)
    tasks.register(mcp)
    forms.register(mcp)
    keep.register(mcp)
    return mcp


def main() -> None:
    """Console script entry point: run the server over stdio."""
    create_server().run()


if __name__ == "__main__":
    main()
