"""Verify Google Workspace API access across all enabled services.

Run as: google-workspace-headless-mcp-verify
"""

import sys

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from mcp_server.config import USER_EMAIL, get_creds


def _test_api(name, test_fn):
    try:
        test_fn()
        print(f"  ✓ {name}: OK")
        return True
    except HttpError as e:
        print(f"  ✗ {name}: {e._get_reason()}")
        return False
    except Exception as e:
        print(f"  ✗ {name}: {str(e)}")
        return False


def _test_api_expect_404(name, test_fn):
    """Read-only probes against a nonexistent object: a 404 means auth and
    scopes are fine (the API evaluated the request), anything else does not."""
    try:
        test_fn()
    except HttpError as e:
        if e.resp.status == 404:
            print(f"  ✓ {name}: OK (auth works, 404 expected)")
            return True
        print(f"  ✗ {name}: {e._get_reason()}")
        return False
    except Exception as e:
        print(f"  ✗ {name}: {str(e)}")
        return False
    print(f"  ✓ {name}: OK")
    return True


def main() -> None:
    if not USER_EMAIL:
        print('ERROR: WORKSPACE_USER_EMAIL is not set (the Workspace user to impersonate).')
        sys.exit(1)
    creds = get_creds()
    results = []

    print(f"Verifying Google Workspace API access for {USER_EMAIL}...\n")

    def list_calendars():
        build('calendar', 'v3', credentials=creds).calendarList().list().execute()
    results.append(_test_api("Google Calendar", list_calendars))

    def list_labels():
        build('gmail', 'v1', credentials=creds).users().labels().list(userId='me').execute()
    results.append(_test_api("Gmail", list_labels))

    def list_files():
        build('drive', 'v3', credentials=creds).files().list(pageSize=1).execute()
    results.append(_test_api("Google Drive", list_files))

    def get_sheet():
        build('sheets', 'v4', credentials=creds).spreadsheets().get(spreadsheetId='nonexistent').execute()
    results.append(_test_api_expect_404("Google Sheets", get_sheet))

    def list_tasklists():
        build('tasks', 'v1', credentials=creds).tasklists().list().execute()
    results.append(_test_api("Google Tasks", list_tasklists))

    def get_doc():
        build('docs', 'v1', credentials=creds).documents().get(documentId='nonexistent').execute()
    results.append(_test_api_expect_404("Google Docs", get_doc))

    def get_presentation():
        build('slides', 'v1', credentials=creds).presentations().get(presentationId='nonexistent').execute()
    results.append(_test_api_expect_404("Google Slides", get_presentation))

    passed = sum(results)
    failed = len(results) - passed
    print(f"\n{'=' * 40}")
    print(f"Results: {passed} passed, {failed} failed")
    if failed == 0:
        print("All Google Workspace APIs are accessible!")
    else:
        print("Some APIs failed. Check Domain-Wide Delegation scopes.")
    sys.exit(0 if failed == 0 else 1)


if __name__ == '__main__':
    main()
