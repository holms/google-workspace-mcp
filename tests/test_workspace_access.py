"""Test suite for Google Workspace API access.

Run with: .venv/bin/pytest tests/test_workspace_access.py -v
Or via: make test
"""

import os
import pytest
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
KEY_FILE = os.environ.get(
    'GOOGLE_APPLICATION_CREDENTIALS',
    os.path.join(REPO_DIR, 'service_account.json'),
)
USER_EMAIL = os.environ.get('WORKSPACE_USER_EMAIL')

pytestmark = pytest.mark.skipif(
    not USER_EMAIL or not os.path.exists(KEY_FILE),
    reason='requires WORKSPACE_USER_EMAIL and a service account key file',
)

SCOPES = [
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/calendar.events',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/documents',
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/presentations',
    'https://www.googleapis.com/auth/forms.body',
    'https://www.googleapis.com/auth/keep',
    'https://www.googleapis.com/auth/tasks'
]


@pytest.fixture(scope="module")
def creds():
    if not os.path.exists(KEY_FILE):
        pytest.skip(f"service_account.json not found at {KEY_FILE}")
    return service_account.Credentials.from_service_account_file(
        KEY_FILE, scopes=SCOPES
    ).with_subject(USER_EMAIL)


def _assert_auth_ok(e: HttpError):
    """Assert the error is 404 (resource not found) not 403 (auth failed)."""
    assert e.resp.status == 404, f"Auth failed: {e._get_reason()}"


# ─── Calendar ──────────────────────────────────────────────────

def test_calendar_list(creds):
    """Calendar API: list calendars for the user."""
    svc = build('calendar', 'v3', credentials=creds)
    result = svc.calendarList().list().execute()
    assert 'items' in result


def test_calendar_events(creds):
    """Calendar Events API: list upcoming events."""
    svc = build('calendar', 'v3', credentials=creds)
    result = svc.events().list(
        calendarId=USER_EMAIL,
        maxResults=1,
        singleEvents=True
    ).execute()
    assert 'items' in result


# ─── Gmail ─────────────────────────────────────────────────────

def test_gmail_labels(creds):
    """Gmail API: list labels."""
    svc = build('gmail', 'v1', credentials=creds)
    result = svc.users().labels().list(userId='me').execute()
    assert 'labels' in result


# ─── Drive ─────────────────────────────────────────────────────

def test_drive_files(creds):
    """Drive API: list files."""
    svc = build('drive', 'v3', credentials=creds)
    result = svc.files().list(pageSize=1).execute()
    assert 'files' in result


# ─── Docs ──────────────────────────────────────────────────────

def test_docs_access(creds):
    """Docs API: auth check via 404 on nonexistent document."""
    svc = build('docs', 'v1', credentials=creds)
    with pytest.raises(HttpError) as exc_info:
        svc.documents().get(documentId='nonexistent_test_doc').execute()
    _assert_auth_ok(exc_info.value)


# ─── Sheets ────────────────────────────────────────────────────

def test_sheets_access(creds):
    """Sheets API: auth check via 404 on nonexistent spreadsheet."""
    svc = build('sheets', 'v4', credentials=creds)
    with pytest.raises(HttpError) as exc_info:
        svc.spreadsheets().get(spreadsheetId='nonexistent_test_sheet').execute()
    _assert_auth_ok(exc_info.value)


# ─── Slides ────────────────────────────────────────────────────

def test_slides_access(creds):
    """Slides API: auth check via 404 on nonexistent presentation."""
    svc = build('slides', 'v1', credentials=creds)
    with pytest.raises(HttpError) as exc_info:
        svc.presentations().get(presentationId='nonexistent_test_slides').execute()
    _assert_auth_ok(exc_info.value)


# ─── Tasks ─────────────────────────────────────────────────────

def test_tasks_list(creds):
    """Tasks API: list task lists."""
    svc = build('tasks', 'v1', credentials=creds)
    result = svc.tasklists().list().execute()
    assert 'items' in result
