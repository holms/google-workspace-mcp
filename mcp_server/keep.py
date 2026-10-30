"""Google Keep MCP tools."""

from typing import List, Dict, Any
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds


def register(mcp: FastMCP):
    @mcp.tool()
    def list_keep_notes(page_size: int = 50) -> List[Dict[str, Any]]:
        """List all Google Keep notes."""
        service = build('keep', 'v1', credentials=get_creds())
        result = service.notes().list(pageSize=page_size).execute()
        return [
            {
                "name": n.get('name'),
                "title": n.get('title', ''),
                "body": n.get('body', {}).get('text', '') if isinstance(n.get('body'), dict) else '',
                "createTime": n.get('createTime', '')
            }
            for n in result.get('notes', [])
        ]

    @mcp.tool()
    def read_keep_note(note_name: str) -> Dict[str, Any]:
        """Read a single Google Keep note by its name (e.g. 'notes/12345')."""
        service = build('keep', 'v1', credentials=get_creds())
        note = service.notes().get(name=note_name).execute()
        return {
            "name": note.get('name'),
            "title": note.get('title', ''),
            "body": note.get('body', {}).get('text', '') if isinstance(note.get('body'), dict) else '',
            "createTime": note.get('createTime', ''),
            "updateTime": note.get('updateTime', '')
        }

    @mcp.tool()
    def create_keep_note(title: str, text: str) -> Dict[str, str]:
        """Create a new Google Keep note with a title and text body."""
        service = build('keep', 'v1', credentials=get_creds())
        body = {
            'title': title,
            'body': {'text': text}
        }
        result = service.notes().create(body=body).execute()
        return {"name": result.get('name'), "title": result.get('title', '')}
