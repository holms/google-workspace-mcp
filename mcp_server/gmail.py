"""Gmail MCP tools."""

import base64
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Any, Optional
from fastmcp import FastMCP
from googleapiclient.discovery import build
from .config import get_creds, USER_EMAIL


def _get_signature(service, from_email: str) -> str:
    """Fetch the HTML signature for a 'Send mail as' alias. Returns empty string if not found."""
    if not from_email:
        from_email = USER_EMAIL
    try:
        send_as_list = service.users().settings().sendAs().list(userId='me').execute()
        for sa in send_as_list.get('sendAs', []):
            if sa.get('sendAsEmail') == from_email:
                return sa.get('signature', '')
    except Exception:
        pass
    return ''


def _build_message(to: str, subject: str, body: str, cc: str, from_email: str,
                   attachment_paths: Optional[List[str]], service) -> MIMEMultipart:
    """Build a MIME message with plain+HTML body (with signature) and attachments."""
    sender = from_email if from_email else USER_EMAIL
    signature_html = _get_signature(service, sender)

    full_msg = MIMEMultipart('mixed')
    full_msg['to'] = to
    full_msg['from'] = sender
    if cc:
        full_msg['cc'] = cc
    full_msg['subject'] = subject

    # Plain text body
    body_plain = body

    # HTML body with signature appended
    body_html = f'<div dir="ltr">{body.replace(chr(10), "<br>")}</div>'
    if signature_html:
        body_html += f'<br>{signature_html}'

    alt = MIMEMultipart('alternative')
    alt.attach(MIMEText(body_plain, 'plain', 'utf-8'))
    alt.attach(MIMEText(body_html, 'html', 'utf-8'))
    full_msg.attach(alt)

    if attachment_paths:
        for path in attachment_paths:
            filename = os.path.basename(path)
            with open(path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', 'attachment', filename=filename)
                full_msg.attach(part)

    return full_msg


def register(mcp: FastMCP):
    @mcp.tool()
    def list_gmail_labels() -> List[Dict[str, Any]]:
        """List all Gmail labels for the user."""
        service = build('gmail', 'v1', credentials=get_creds())
        result = service.users().labels().list(userId='me').execute()
        return [
            {"id": l.get('id'), "name": l.get('name'), "type": l.get('type')}
            for l in result.get('labels', [])
        ]

    @mcp.tool()
    def search_gmail(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search Gmail messages. Uses Gmail search syntax (e.g. 'from:someone@example.com subject:report newer_than:7d')."""
        service = build('gmail', 'v1', credentials=get_creds())
        result = service.users().messages().list(userId='me', q=query, maxResults=max_results).execute()
        messages = result.get('messages', [])
        detailed = []
        for msg in messages:
            full = service.users().messages().get(userId='me', id=msg['id'], format='metadata', metadataHeaders=['From', 'Subject', 'Date']).execute()
            headers = {h['name']: h['value'] for h in full.get('payload', {}).get('headers', [])}
            detailed.append({
                "id": full.get('id'),
                "threadId": full.get('threadId'),
                "from": headers.get('From', ''),
                "subject": headers.get('Subject', ''),
                "date": headers.get('Date', ''),
                "snippet": full.get('snippet', '')
            })
        return detailed

    def _extract_body(payload) -> str:
        """Walk MIME parts; prefer text/plain, fall back to stripped text/html."""
        import re
        plain, html = '', ''

        def _walk(part):
            nonlocal plain, html
            mt = part.get('mimeType', '')
            data = part.get('body', {}).get('data')
            if data:
                text = base64.urlsafe_b64decode(data).decode('utf-8', errors='replace')
                if mt == 'text/plain' and not plain:
                    plain = text
                elif mt == 'text/html' and not html:
                    html = text
            for sub in part.get('parts', []):
                _walk(sub)

        _walk(payload)
        if plain:
            return plain
        if html:
            text = re.sub(r'<(br|/p|/div|/tr)\s*/?>', '\n', html)
            text = re.sub(r'<[^>]+>', '', text)
            import html as html_mod
            return html_mod.unescape(text).strip()
        return ''

    @mcp.tool()
    def read_gmail_message(message_id: str) -> Dict[str, Any]:
        """Read a full Gmail message by ID, including body text."""
        service = build('gmail', 'v1', credentials=get_creds())
        msg = service.users().messages().get(userId='me', id=message_id, format='full').execute()
        headers = {h['name']: h['value'] for h in msg.get('payload', {}).get('headers', [])}
        body = _extract_body(msg.get('payload', {}))
        return {
            "id": msg.get('id'),
            "from": headers.get('From', ''),
            "to": headers.get('To', ''),
            "subject": headers.get('Subject', ''),
            "date": headers.get('Date', ''),
            "body": body,
            "snippet": msg.get('snippet', '')
        }

    @mcp.tool()
    def list_gmail_attachments(message_id: str) -> List[Dict[str, Any]]:
        """List attachments of a Gmail message (filename, mime type, size). Does not download."""
        service = build('gmail', 'v1', credentials=get_creds())
        msg = service.users().messages().get(userId='me', id=message_id, format='full').execute()
        found = []

        def _walk(part):
            fname = part.get('filename')
            if fname and part.get('body', {}).get('attachmentId'):
                found.append({
                    "filename": fname,
                    "mimeType": part.get('mimeType', ''),
                    "size": part.get('body', {}).get('size', 0),
                })
            for sub in part.get('parts', []):
                _walk(sub)

        _walk(msg.get('payload', {}))
        return found

    @mcp.tool()
    def download_gmail_attachments(message_id: str, save_dir: str = "", filename: str = "") -> List[Dict[str, Any]]:
        """Download attachments from a Gmail message to a local directory (default ~/Downloads). If filename is given, only that attachment is saved. Returns saved file paths."""
        service = build('gmail', 'v1', credentials=get_creds())
        msg = service.users().messages().get(userId='me', id=message_id, format='full').execute()
        target_dir = os.path.expanduser(save_dir) if save_dir else os.path.expanduser('~/Downloads')
        os.makedirs(target_dir, exist_ok=True)
        saved = []

        def _walk(part):
            fname = part.get('filename')
            att_id = part.get('body', {}).get('attachmentId')
            if fname and att_id and (not filename or fname == filename):
                att = service.users().messages().attachments().get(
                    userId='me', messageId=message_id, id=att_id).execute()
                data = base64.urlsafe_b64decode(att['data'])
                path = os.path.join(target_dir, fname)
                with open(path, 'wb') as f:
                    f.write(data)
                saved.append({"filename": fname, "path": path, "size": len(data)})
            for sub in part.get('parts', []):
                _walk(sub)

        _walk(msg.get('payload', {}))
        return saved

    @mcp.tool()
    def send_gmail(to: str, subject: str, body: str, cc: str = "", attachment_paths: Optional[List[str]] = None, from_email: str = "") -> Dict[str, str]:
        """Send an email. Recipients should be comma-separated. Optional attachment_paths is a list of local file paths to attach. Optional from_email specifies a 'Send mail as' alias configured in Gmail (e.g. 'otaku@otaku.lt'). The signature for the from_email alias is automatically appended."""
        service = build('gmail', 'v1', credentials=get_creds())
        msg = _build_message(to, subject, body, cc, from_email, attachment_paths, service)
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
        result = service.users().messages().send(userId='me', body={'raw': raw}).execute()
        return {"id": result.get('id'), "threadId": result.get('threadId'), "status": "sent"}

    @mcp.tool()
    def reply_to_gmail(thread_id: str, body: str, attachment_paths: Optional[List[str]] = None, from_email: str = "") -> Dict[str, str]:
        """Reply to an existing Gmail thread. Optional attachment_paths is a list of local file paths to attach. Optional from_email specifies a 'Send mail as' alias. The signature for the from_email alias is automatically appended."""
        service = build('gmail', 'v1', credentials=get_creds())
        thread = service.users().threads().get(userId='me', id=thread_id, format='metadata').execute()
        last_msg = thread['messages'][-1]
        headers = {h['name']: h['value'] for h in last_msg.get('payload', {}).get('headers', [])}
        subject = headers.get('Subject', '')
        to = headers.get('From', '')
        if not subject.lower().startswith('re:'):
            subject = f"Re: {subject}"
        msg = _build_message(to, subject, body, "", from_email, attachment_paths, service)
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
        result = service.users().messages().send(userId='me', body={'raw': raw, 'threadId': thread_id}).execute()
        return {"id": result.get('id'), "threadId": result.get('threadId'), "status": "replied"}

    @mcp.tool()
    def create_gmail_draft(to: str, subject: str, body: str, attachment_paths: Optional[List[str]] = None, from_email: str = "") -> Dict[str, str]:
        """Create a Gmail draft (not sent). Optional attachment_paths is a list of local file paths to attach. Optional from_email specifies a 'Send mail as' alias. The signature for the from_email alias is automatically appended."""
        service = build('gmail', 'v1', credentials=get_creds())
        msg = _build_message(to, subject, body, "", from_email, attachment_paths, service)
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
        draft = service.users().drafts().create(userId='me', body={'message': {'raw': raw}}).execute()
        return {"draftId": draft.get('id'), "status": "drafted"}

    @mcp.tool()
    def mark_gmail_read(message_id: str) -> Dict[str, str]:
        """Mark a Gmail message as read."""
        service = build('gmail', 'v1', credentials=get_creds())
        service.users().messages().modify(userId='me', id=message_id, body={'removeLabelIds': ['UNREAD']}).execute()
        return {"message_id": message_id, "status": "read"}

    @mcp.tool()
    def mark_gmail_unread(message_id: str) -> Dict[str, str]:
        """Mark a Gmail message as unread."""
        service = build('gmail', 'v1', credentials=get_creds())
        service.users().messages().modify(userId='me', id=message_id, body={'addLabelIds': ['UNREAD']}).execute()
        return {"message_id": message_id, "status": "unread"}

    @mcp.tool()
    def delete_gmail_message(message_id: str) -> Dict[str, str]:
        """Delete (trash) a Gmail message."""
        service = build('gmail', 'v1', credentials=get_creds())
        service.users().messages().trash(userId='me', id=message_id).execute()
        return {"message_id": message_id, "status": "trashed"}
