"""Google Tasks MCP tools."""

from typing import List, Dict, Any
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds


def register(mcp: FastMCP):
    @mcp.tool()
    def list_task_lists() -> List[Dict[str, Any]]:
        """List all Google Tasks task lists."""
        service = build('tasks', 'v1', credentials=get_creds())
        result = service.tasklists().list().execute()
        return [
            {"id": t.get('id'), "title": t.get('title')}
            for t in result.get('items', [])
        ]

    @mcp.tool()
    def list_tasks(task_list_id: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """List tasks in a task list. Use list_task_lists to get the task_list_id."""
        service = build('tasks', 'v1', credentials=get_creds())
        result = service.tasks().list(tasklist=task_list_id, maxResults=max_results).execute()
        return [
            {
                "id": t.get('id'),
                "title": t.get('title'),
                "notes": t.get('notes', ''),
                "status": t.get('status'),
                "due": t.get('due', ''),
                "completed": t.get('completed', '')
            }
            for t in result.get('items', [])
        ]

    @mcp.tool()
    def create_task(task_list_id: str, title: str, notes: str = "", due_iso: str = None) -> Dict[str, Any]:
        """Create a new task in a task list. Due date should be ISO-8601 format."""
        service = build('tasks', 'v1', credentials=get_creds())
        body = {'title': title, 'notes': notes}
        if due_iso:
            body['due'] = due_iso
        result = service.tasks().insert(tasklist=task_list_id, body=body).execute()
        return {"id": result.get('id'), "title": result.get('title'), "status": result.get('status')}

    @mcp.tool()
    def complete_task(task_list_id: str, task_id: str) -> Dict[str, str]:
        """Mark a task as completed."""
        service = build('tasks', 'v1', credentials=get_creds())
        body = {'id': task_id, 'status': 'completed'}
        service.tasks().patch(tasklist=task_list_id, task=task_id, body=body).execute()
        return {"task_id": task_id, "status": "completed"}

    @mcp.tool()
    def delete_task(task_list_id: str, task_id: str) -> Dict[str, str]:
        """Delete a task from a task list."""
        service = build('tasks', 'v1', credentials=get_creds())
        service.tasks().delete(tasklist=task_list_id, task=task_id).execute()
        return {"task_id": task_id, "status": "deleted"}

    @mcp.tool()
    def update_task(task_list_id: str, task_id: str, title: str = None, notes: str = None, due_iso: str = None) -> Dict[str, Any]:
        """Update a task. Only provided fields will be changed."""
        service = build('tasks', 'v1', credentials=get_creds())
        body = {'id': task_id}
        if title is not None:
            body['title'] = title
        if notes is not None:
            body['notes'] = notes
        if due_iso is not None:
            body['due'] = due_iso
        result = service.tasks().patch(tasklist=task_list_id, task=task_id, body=body).execute()
        return {"id": result.get('id'), "title": result.get('title'), "status": result.get('status')}

    @mcp.tool()
    def create_task_list(title: str) -> Dict[str, str]:
        """Create a new Google Tasks task list."""
        service = build('tasks', 'v1', credentials=get_creds())
        result = service.tasklists().insert(body={'title': title}).execute()
        return {"id": result.get('id'), "title": result.get('title')}
