"""Google Drive MCP tools."""

import io
from typing import List, Dict, Any, Optional
from fastmcp import FastMCP
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaFileUpload
from .config import get_creds


def register(mcp: FastMCP):
    @mcp.tool()
    def search_drive_files(query: str = "", page_size: int = 10) -> List[Dict[str, Any]]:
        """Search or list files in Google Drive. Example queries: "name contains 'Invoice'" or "mimeType = 'application/vnd.google-apps.document'"."""
        service = build('drive', 'v3', credentials=get_creds())
        q = query if query else None
        results = service.files().list(
            q=q,
            pageSize=page_size,
            fields="nextPageToken, files(id, name, mimeType, modifiedTime, webViewLink)"
        ).execute()
        return results.get('files', [])

    @mcp.tool()
    def read_drive_file(file_id: str) -> Dict[str, Any]:
        """Read a file's content from Google Drive. For Google Docs/Sheets/Slides, exports as text."""
        service = build('drive', 'v3', credentials=get_creds())
        meta = service.files().get(fileId=file_id, fields='id, name, mimeType').execute()
        mime = meta.get('mimeType', '')
        export_map = {
            'application/vnd.google-apps.document': 'text/plain',
            'application/vnd.google-apps.spreadsheet': 'text/csv',
            'application/vnd.google-apps.presentation': 'text/plain',
        }
        if mime in export_map:
            content = service.files().export(fileId=file_id, mimeType=export_map[mime]).execute()
            return {"id": meta.get('id'), "name": meta.get('name'), "mimeType": mime, "content": content.decode('utf-8', errors='replace')}
        else:
            content = service.files().get_media(fileId=file_id).execute()
            return {"id": meta.get('id'), "name": meta.get('name'), "mimeType": mime, "content": content.decode('utf-8', errors='replace')}

    @mcp.tool()
    def download_drive_file(file_id: str, save_dir: str = "", save_name: str = "") -> Dict[str, Any]:
        """Download a Drive file to a local path. Saves to `save_dir` (default ~/Downloads) under the file's Drive name unless `save_name` is given. For Google Docs/Sheets/Slides, exports to a suitable office format."""
        import os
        service = build('drive', 'v3', credentials=get_creds())
        meta = service.files().get(fileId=file_id, fields='id, name, mimeType').execute()
        mime = meta.get('mimeType', '')
        export_map = {
            'application/vnd.google-apps.document': ('application/vnd.openxmlformats-officedocument.wordprocessingml.document', '.docx'),
            'application/vnd.google-apps.spreadsheet': ('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', '.xlsx'),
            'application/vnd.google-apps.presentation': ('application/vnd.openxmlformats-officedocument.presentationml.presentation', '.pptx'),
        }
        dest_dir = os.path.expanduser(save_dir) if save_dir else os.path.expanduser('~/Downloads')
        os.makedirs(dest_dir, exist_ok=True)
        name = save_name or meta.get('name')
        if mime in export_map:
            content = service.files().export(fileId=file_id, mimeType=export_map[mime][0]).execute()
            if not name.lower().endswith(export_map[mime][1]):
                name += export_map[mime][1]
        else:
            content = service.files().get_media(fileId=file_id).execute()
        path = os.path.join(dest_dir, name)
        with open(path, 'wb') as fh:
            fh.write(content)
        return {"id": meta.get('id'), "name": meta.get('name'), "mimeType": mime, "path": path, "size": len(content)}

    @mcp.tool()
    def create_drive_folder(name: str, parent_folder_id: str = None) -> Dict[str, Any]:
        """Create a new folder in Google Drive."""
        service = build('drive', 'v3', credentials=get_creds())
        body = {'name': name, 'mimeType': 'application/vnd.google-apps.folder'}
        if parent_folder_id:
            body['parents'] = [parent_folder_id]
        result = service.files().create(body=body, fields='id, name, webViewLink').execute()
        return result

    @mcp.tool()
    def share_drive_file(file_id: str, email: str, role: str = "reader") -> Dict[str, str]:
        """Share a Drive file with a user. Role can be 'reader', 'commenter', 'writer', or 'owner'."""
        service = build('drive', 'v3', credentials=get_creds())
        permission = {'type': 'user', 'role': role, 'emailAddress': email}
        result = service.permissions().create(fileId=file_id, body=permission).execute()
        return {"id": result.get('id'), "status": "shared", "email": email, "role": role}

    @mcp.tool()
    def upload_drive_file(file_name: str, content: Optional[str] = None, mime_type: str = "text/plain", parent_folder_id: str = None, local_path: Optional[str] = None) -> Dict[str, Any]:
        """Upload a file to Google Drive. Pass `content` (a text string) for small text files, or `local_path` (a local filesystem path) for binary/large files."""
        service = build('drive', 'v3', credentials=get_creds())
        body = {'name': file_name}
        if parent_folder_id:
            body['parents'] = [parent_folder_id]
        if local_path:
            media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)
        elif content is not None:
            media = MediaIoBaseUpload(io.BytesIO(content.encode('utf-8')), mimetype=mime_type, resumable=False)
        else:
            raise ValueError("Either 'content' or 'local_path' is required")
        result = service.files().create(body=body, media_body=media, fields='id, name, webViewLink').execute()
        return result

    @mcp.tool()
    def delete_drive_file(file_id: str) -> Dict[str, str]:
        """Delete a file from Google Drive."""
        service = build('drive', 'v3', credentials=get_creds())
        service.files().delete(fileId=file_id).execute()
        return {"file_id": file_id, "status": "deleted"}

    @mcp.tool()
    def rename_drive_file(file_id: str, new_name: str) -> Dict[str, str]:
        """Rename a file in Google Drive."""
        service = build('drive', 'v3', credentials=get_creds())
        service.files().update(fileId=file_id, body={'name': new_name}).execute()
        return {"file_id": file_id, "new_name": new_name, "status": "renamed"}

    @mcp.tool()
    def move_drive_file(file_id: str, new_parent_folder_id: str) -> Dict[str, str]:
        """Move a file to a different folder in Google Drive."""
        service = build('drive', 'v3', credentials=get_creds())
        file = service.files().get(fileId=file_id, fields='parents').execute()
        old_parents = ','.join(file.get('parents', []))
        service.files().update(fileId=file_id, addParents=new_parent_folder_id, removeParents=old_parents).execute()
        return {"file_id": file_id, "new_parent": new_parent_folder_id, "status": "moved"}
