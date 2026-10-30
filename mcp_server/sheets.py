"""Google Sheets MCP tools."""

from typing import List, Dict, Any
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds


def register(mcp: FastMCP):
    @mcp.tool()
    def read_google_sheet(spreadsheet_id: str, range_name: str = "A1:Z1000") -> Dict[str, Any]:
        """Read values from a Google Sheet. Range example: 'Sheet1!A1:D50'."""
        service = build('sheets', 'v4', credentials=get_creds())
        result = service.spreadsheets().values().get(spreadsheetId=spreadsheet_id, range=range_name).execute()
        return {
            "spreadsheetId": spreadsheet_id,
            "range": result.get('range', ''),
            "values": result.get('values', [])
        }

    @mcp.tool()
    def write_google_sheet(spreadsheet_id: str, range_name: str, values: List[List[str]]) -> Dict[str, Any]:
        """Write values to a Google Sheet. Range example: 'Sheet1!A1'. Values is a 2D array of strings."""
        service = build('sheets', 'v4', credentials=get_creds())
        body = {'values': values}
        result = service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption='RAW',
            body=body
        ).execute()
        return {"updatedCells": result.get('updatedCells'), "updatedRange": result.get('updatedRange')}

    @mcp.tool()
    def append_to_google_sheet(spreadsheet_id: str, range_name: str, values: List[List[str]]) -> Dict[str, Any]:
        """Append rows to a Google Sheet after the last row of data."""
        service = build('sheets', 'v4', credentials=get_creds())
        body = {'values': values}
        result = service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption='RAW',
            insertDataOption='INSERT_ROWS',
            body=body
        ).execute()
        return {"updatedRange": result.get('updates', {}).get('updatedRange'), "updatedCells": result.get('updates', {}).get('updatedCells')}

    @mcp.tool()
    def create_google_sheet(title: str) -> Dict[str, str]:
        """Create a new Google Sheet and return its ID."""
        service = build('sheets', 'v4', credentials=get_creds())
        result = service.spreadsheets().create(body={'properties': {'title': title}}).execute()
        return {"spreadsheetId": result.get('spreadsheetId'), "title": title}

    @mcp.tool()
    def clear_google_sheet(spreadsheet_id: str, range_name: str) -> Dict[str, str]:
        """Clear values in a range of a Google Sheet."""
        service = build('sheets', 'v4', credentials=get_creds())
        service.spreadsheets().values().clear(spreadsheetId=spreadsheet_id, range=range_name, body={}).execute()
        return {"spreadsheetId": spreadsheet_id, "range": range_name, "status": "cleared"}

    @mcp.tool()
    def add_sheet_tab(spreadsheet_id: str, tab_title: str) -> Dict[str, str]:
        """Add a new tab/sheet to an existing Google Sheet."""
        service = build('sheets', 'v4', credentials=get_creds())
        requests = [{'addSheet': {'properties': {'title': tab_title}}}]
        result = service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body={'requests': requests}).execute()
        sheet_id = result['replies'][0]['addSheet']['properties']['sheetId']
        return {"spreadsheetId": spreadsheet_id, "tabTitle": tab_title, "sheetId": sheet_id}
