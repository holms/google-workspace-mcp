#!/usr/bin/env python3
"""Verify Google Workspace API access across all enabled services."""

import os
import sys
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.environ.get(
    'GOOGLE_APPLICATION_CREDENTIALS',
    os.path.join(SCRIPT_DIR, 'service_account.json'),
)
USER_EMAIL = os.environ.get('WORKSPACE_USER_EMAIL')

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

def get_creds():
    return service_account.Credentials.from_service_account_file(
        KEY_FILE, scopes=SCOPES
    ).with_subject(USER_EMAIL)

def test_api(name, test_fn):
    try:
        result = test_fn()
        print(f"  ✓ {name}: OK")
        return True
    except HttpError as e:
        print(f"  ✗ {name}: {e._get_reason()}")
        return False
    except Exception as e:
        print(f"  ✗ {name}: {str(e)}")
        return False

def main():
    if not USER_EMAIL:
        print('ERROR: WORKSPACE_USER_EMAIL is not set (the Workspace user to impersonate).')
        sys.exit(1)
    creds = get_creds()
    passed = 0
    failed = 0

    print(f"Verifying Google Workspace API access for {USER_EMAIL}...\n")

    # Calendar
    def test_calendar():
        svc = build('calendar', 'v3', credentials=creds)
        svc.calendarList().list().execute()
    if test_api("Google Calendar", test_calendar): passed += 1
    else: failed += 1

    # Gmail
    def test_gmail():
        svc = build('gmail', 'v1', credentials=creds)
        svc.users().labels().list(userId='me').execute()
    if test_api("Gmail", test_gmail): passed += 1
    else: failed += 1

    # Drive
    def test_drive():
        svc = build('drive', 'v3', credentials=creds)
        svc.files().list(pageSize=1).execute()
    if test_api("Google Drive", test_drive): passed += 1
    else: failed += 1

    # Sheets
    def test_sheets():
        svc = build('sheets', 'v4', credentials=creds)
        svc.spreadsheets().get(spreadsheetId='test').execute()
    # Sheets will fail with 404 (not found) not 403, which means auth works
    try:
        svc = build('sheets', 'v4', credentials=creds)
        svc.spreadsheets().get(spreadsheetId='nonexistent').execute()
    except HttpError as e:
        if e.resp.status == 404:
            print(f"  ✓ Google Sheets: OK (auth works, 404 expected)")
            passed += 1
        else:
            print(f"  ✗ Google Sheets: {e._get_reason()}")
            failed += 1
    except Exception as e:
        print(f"  ✗ Google Sheets: {str(e)}")
        failed += 1

    # Tasks
    def test_tasks():
        svc = build('tasks', 'v1', credentials=creds)
        svc.tasklists().list().execute()
    if test_api("Google Tasks", test_tasks): passed += 1
    else: failed += 1

    # Docs - can't easily test without a doc ID, but we can build the service
    def test_docs():
        svc = build('docs', 'v1', credentials=creds)
        svc.documents().get(documentId='nonexistent').execute()
    try:
        svc = build('docs', 'v1', credentials=creds)
        svc.documents().get(documentId='nonexistent').execute()
    except HttpError as e:
        if e.resp.status == 404:
            print(f"  ✓ Google Docs: OK (auth works, 404 expected)")
            passed += 1
        else:
            print(f"  ✗ Google Docs: {e._get_reason()}")
            failed += 1
    except Exception as e:
        print(f"  ✗ Google Docs: {str(e)}")
        failed += 1

    # Slides
    try:
        svc = build('slides', 'v1', credentials=creds)
        svc.presentations().get(presentationId='nonexistent').execute()
    except HttpError as e:
        if e.resp.status == 404:
            print(f"  ✓ Google Slides: OK (auth works, 404 expected)")
            passed += 1
        else:
            print(f"  ✗ Google Slides: {e._get_reason()}")
            failed += 1
    except Exception as e:
        print(f"  ✗ Google Slides: {str(e)}")
        failed += 1

    print(f"\n{'='*40}")
    print(f"Results: {passed} passed, {failed} failed")
    if failed == 0:
        print("All Google Workspace APIs are accessible!")
    else:
        print("Some APIs failed. Check Domain-Wide Delegation scopes.")

if __name__ == '__main__':
    main()
