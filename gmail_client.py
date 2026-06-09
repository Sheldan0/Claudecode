"""Gmail API client — authenticate and fetch Metro receipt emails."""

import base64
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
TOKEN_PATH = Path(__file__).parent / "token.json"
CREDS_PATH = Path(__file__).parent / "credentials.json"

# Default search query — adjust if your Metro emails use a different sender/subject.
DEFAULT_QUERY = (
    'from:(metro.ca OR metro-richelieu OR no-reply@metro.ca) OR '
    'subject:("Metro" receipt) OR '
    'subject:(receipt metro) OR '
    'label:"Metro receipts"'
)


def _authenticate() -> Credentials:
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_PATH.exists():
                raise FileNotFoundError(
                    f"Missing {CREDS_PATH}. "
                    "Download your OAuth credentials from Google Cloud Console and save "
                    "them as credentials.json in this directory. "
                    "See README.md for instructions."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json())
    return creds


def get_service():
    return build("gmail", "v1", credentials=_authenticate())


def _decode_part(part: dict) -> str | None:
    data = part.get("body", {}).get("data")
    if data:
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    return None


def _get_html_from_message(msg: dict) -> str | None:
    payload = msg.get("payload", {})
    mime = payload.get("mimeType", "")

    if mime == "text/html":
        return _decode_part(payload)

    if mime.startswith("multipart/"):
        return _find_html_in_parts(payload.get("parts", []))

    return None


def _find_html_in_parts(parts: list) -> str | None:
    for part in parts:
        mime = part.get("mimeType", "")
        if mime == "text/html":
            html = _decode_part(part)
            if html:
                return html
        if mime.startswith("multipart/"):
            html = _find_html_in_parts(part.get("parts", []))
            if html:
                return html
    return None


def _get_header(headers: list, name: str) -> str:
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def fetch_receipt_emails(
    query: str = DEFAULT_QUERY,
    max_results: int = 500,
    year: int | None = None,
) -> list[dict]:
    """
    Fetch Metro receipt emails from Gmail.

    Returns a list of dicts with keys: gmail_id, date, subject, html.
    """
    service = get_service()

    if year:
        query = f"{query} after:{year}/01/01 before:{year + 1}/01/01"

    print(f"Searching Gmail: {query}")

    messages = []
    page_token = None
    while True:
        kwargs = {"userId": "me", "q": query, "maxResults": min(max_results, 100)}
        if page_token:
            kwargs["pageToken"] = page_token
        result = service.users().messages().list(**kwargs).execute()
        batch = result.get("messages", [])
        messages.extend(batch)
        page_token = result.get("nextPageToken")
        if not page_token or len(messages) >= max_results:
            break

    print(f"Found {len(messages)} matching email(s).")

    emails = []
    for i, msg_stub in enumerate(messages, 1):
        msg_id = msg_stub["id"]
        print(f"  Fetching {i}/{len(messages)}: {msg_id}", end="\r")
        full = service.users().messages().get(
            userId="me", id=msg_id, format="full"
        ).execute()
        headers = full.get("payload", {}).get("headers", [])
        html = _get_html_from_message(full)
        if html is None:
            print(f"\n  Skipping {msg_id}: no HTML body found.")
            continue
        emails.append({
            "gmail_id": msg_id,
            "date": _get_header(headers, "Date"),
            "subject": _get_header(headers, "Subject"),
            "html": html,
        })
    print()
    return emails
