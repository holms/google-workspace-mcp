"""Google Calendar MCP tools."""

import datetime
from typing import List, Dict, Any
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds, USER_EMAIL


def register(mcp: FastMCP):
    @mcp.tool()
    def list_calendars() -> List[Dict[str, Any]]:
        """List all calendars accessible to the user."""
        service = build('calendar', 'v3', credentials=get_creds())
        result = service.calendarList().list().execute()
        return [
            {
                "id": c.get('id'),
                "summary": c.get('summary', '(No name)'),
                "accessRole": c.get('accessRole'),
                "primary": c.get('primary', False)
            }
            for c in result.get('items', [])
        ]

    @mcp.tool()
    def list_calendar_events(calendar_id: str = USER_EMAIL, max_results: int = 10) -> List[Dict[str, Any]]:
        """List upcoming calendar events for the specified calendar."""
        service = build('calendar', 'v3', credentials=get_creds())
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        events_result = service.events().list(
            calendarId=calendar_id,
            timeMin=now,
            maxResults=max_results,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        items = events_result.get('items', [])
        return [
            {
                "id": e.get('id'),
                "summary": e.get('summary', '(No title)'),
                "start": e.get('start', {}).get('dateTime', e.get('start', {}).get('date')),
                "end": e.get('end', {}).get('dateTime', e.get('end', {}).get('date')),
                "description": e.get('description', ''),
                "htmlLink": e.get('htmlLink')
            }
            for e in items
        ]

    @mcp.tool()
    def create_calendar_event(summary: str, start_iso: str, end_iso: str, description: str = "", calendar_id: str = USER_EMAIL) -> Dict[str, Any]:
        """Create a new calendar event. Times must be ISO-8601 (e.g. 2026-09-08T15:00:00Z)."""
        service = build('calendar', 'v3', credentials=get_creds())
        event_body = {
            'summary': summary,
            'description': description,
            'start': {'dateTime': start_iso, 'timeZone': 'UTC'},
            'end': {'dateTime': end_iso, 'timeZone': 'UTC'}
        }
        created = service.events().insert(calendarId=calendar_id, body=event_body).execute()
        return {
            "id": created.get('id'),
            "summary": created.get('summary'),
            "status": created.get('status'),
            "htmlLink": created.get('htmlLink')
        }

    @mcp.tool()
    def update_calendar_event(event_id: str, summary: str = None, start_iso: str = None, end_iso: str = None, description: str = None, calendar_id: str = USER_EMAIL) -> Dict[str, Any]:
        """Update an existing calendar event. Only provided fields will be updated."""
        service = build('calendar', 'v3', credentials=get_creds())
        event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()
        if summary is not None:
            event['summary'] = summary
        if description is not None:
            event['description'] = description
        if start_iso is not None:
            event['start'] = {'dateTime': start_iso, 'timeZone': 'UTC'}
        if end_iso is not None:
            event['end'] = {'dateTime': end_iso, 'timeZone': 'UTC'}
        updated = service.events().update(calendarId=calendar_id, eventId=event_id, body=event).execute()
        return {"id": updated.get('id'), "summary": updated.get('summary'), "htmlLink": updated.get('htmlLink')}

    @mcp.tool()
    def delete_calendar_event(event_id: str, calendar_id: str = USER_EMAIL) -> Dict[str, str]:
        """Delete a calendar event by ID."""
        service = build('calendar', 'v3', credentials=get_creds())
        service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
        return {"status": "deleted", "event_id": event_id}

    @mcp.tool()
    def search_calendar_events(query: str, calendar_id: str = USER_EMAIL, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search calendar events by text (e.g. 'team sync', 'dentist')."""
        service = build('calendar', 'v3', credentials=get_creds())
        result = service.events().list(
            calendarId=calendar_id,
            q=query,
            maxResults=max_results,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        return [
            {
                "id": e.get('id'),
                "summary": e.get('summary', '(No title)'),
                "start": e.get('start', {}).get('dateTime', e.get('start', {}).get('date')),
                "end": e.get('end', {}).get('dateTime', e.get('end', {}).get('date')),
                "htmlLink": e.get('htmlLink')
            }
            for e in result.get('items', [])
        ]

    @mcp.tool()
    def get_free_busy(time_min_iso: str, time_max_iso: str, calendar_ids: List[str] = None) -> Dict[str, Any]:
        """Check free/busy status for one or more calendars. Times must be ISO-8601."""
        service = build('calendar', 'v3', credentials=get_creds())
        if calendar_ids is None:
            calendar_ids = [USER_EMAIL]
        body = {
            'timeMin': time_min_iso,
            'timeMax': time_max_iso,
            'items': [{'id': cid} for cid in calendar_ids]
        }
        result = service.freebusy().query(body=body).execute()
        return result.get('calendars', {})
