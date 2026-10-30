"""Shared configuration and credentials for all MCP tools."""

import os
from typing import List
from google.oauth2 import service_account

SCOPES: List[str] = [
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

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = os.environ.get(
    'GOOGLE_APPLICATION_CREDENTIALS',
    os.path.join(SCRIPT_DIR, 'service_account.json'),
)
USER_EMAIL = os.environ.get('WORKSPACE_USER_EMAIL')


def get_creds() -> service_account.Credentials:
    """Return service account credentials with user impersonation."""
    if not USER_EMAIL:
        raise RuntimeError(
            'WORKSPACE_USER_EMAIL is not set. Point it at the Google Workspace '
            'user the service account should impersonate (requires domain-wide '
            'delegation).'
        )
    return service_account.Credentials.from_service_account_file(
        KEY_FILE, scopes=SCOPES
    ).with_subject(USER_EMAIL)
