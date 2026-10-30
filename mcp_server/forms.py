"""Google Forms MCP tools."""

from typing import List, Dict, Any
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds


def register(mcp: FastMCP):
    @mcp.tool()
    def create_google_form(title: str) -> Dict[str, str]:
        """Create a new Google Form and return its ID and URL."""
        service = build('forms', 'v1', credentials=get_creds())
        result = service.forms().create(body={'info': {'title': title}}).execute()
        form_id = result.get('formId')
        return {"formId": form_id, "title": title, "responderUri": result.get('responderUri', '')}

    @mcp.tool()
    def read_google_form(form_id: str) -> Dict[str, Any]:
        """Read the structure and questions of a Google Form."""
        service = build('forms', 'v1', credentials=get_creds())
        form = service.forms().get(formId=form_id).execute()
        items = []
        for item in form.get('items', []):
            q = item.get('questionItem', {}).get('question', {})
            items.append({
                "itemId": item.get('itemId'),
                "title": item.get('title', ''),
                "description": item.get('description', ''),
                "questionType": list(q.keys())[0] if q else None,
                "required": q.get('required', False)
            })
        return {
            "formId": form.get('formId'),
            "title": form.get('info', {}).get('title', ''),
            "items": items
        }

    @mcp.tool()
    def read_form_responses(form_id: str) -> List[Dict[str, Any]]:
        """Read all responses to a Google Form."""
        service = build('forms', 'v1', credentials=get_creds())
        result = service.forms().responses().list(formId=form_id).execute()
        return [
            {
                "responseId": r.get('responseId'),
                "submittedAt": r.get('lastSubmittedTime', ''),
                "answers": r.get('answers', {})
            }
            for r in result.get('responses', [])
        ]
