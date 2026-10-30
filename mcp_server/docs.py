"""Google Docs MCP tools."""

from typing import Dict, Any
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds


def register(mcp: FastMCP):
    @mcp.tool()
    def read_google_doc(document_id: str) -> Dict[str, Any]:
        """Read the full content of a Google Doc by its ID."""
        service = build('docs', 'v1', credentials=get_creds())
        doc = service.documents().get(documentId=document_id).execute()
        content = ""
        for element in doc.get('body', {}).get('content', []):
            if 'paragraph' in element:
                for para_el in element['paragraph'].get('elements', []):
                    if 'textRun' in para_el:
                        content += para_el['textRun'].get('content', '')
        return {
            "documentId": doc.get('documentId'),
            "title": doc.get('title', ''),
            "content": content.strip()
        }

    @mcp.tool()
    def create_google_doc(title: str) -> Dict[str, str]:
        """Create a new Google Doc and return its ID."""
        service = build('docs', 'v1', credentials=get_creds())
        doc = service.documents().create(body={'title': title}).execute()
        return {"documentId": doc.get('documentId'), "title": title}

    @mcp.tool()
    def append_to_google_doc(document_id: str, text: str) -> Dict[str, str]:
        """Append text to the end of a Google Doc."""
        service = build('docs', 'v1', credentials=get_creds())
        requests = [{
            'insertText': {
                'location': {'index': 1},
                'text': text + '\n'
            }
        }]
        service.documents().batchUpdate(documentId=document_id, body={'requests': requests}).execute()
        return {"documentId": document_id, "status": "appended"}

    @mcp.tool()
    def replace_text_in_google_doc(document_id: str, find_text: str, replace_text: str) -> Dict[str, Any]:
        """Find and replace text in a Google Doc."""
        service = build('docs', 'v1', credentials=get_creds())
        requests = [{
            'replaceAllText': {
                'containsText': {'text': find_text, 'matchCase': True},
                'replaceText': replace_text
            }
        }]
        result = service.documents().batchUpdate(documentId=document_id, body={'requests': requests}).execute()
        return {"documentId": document_id, "occurrencesChanged": result.get('replies', [{}])[0].get('replaceAllText', {}).get('occurrencesChanged', 0)}

    @mcp.tool()
    def delete_google_doc(document_id: str) -> Dict[str, str]:
        """Delete a Google Doc (via Drive API)."""
        service = build('drive', 'v3', credentials=get_creds())
        service.files().delete(fileId=document_id).execute()
        return {"documentId": document_id, "status": "deleted"}
