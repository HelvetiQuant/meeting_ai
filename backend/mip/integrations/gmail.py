"""Gmail integration via Google API."""
from __future__ import annotations

import base64
import json
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

import structlog

from mip.core.config import settings

log = structlog.get_logger(__name__)


def _build_gmail_service(credentials_json: str):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_info(json.loads(credentials_json))
    return build("gmail", "v1", credentials=creds)


async def send_gmail(
    to: list[str],
    subject: str,
    body_html: str,
    credentials_json: Optional[str] = None,
    cc: Optional[list[str]] = None,
) -> bool:
    """Send email via Gmail API. Returns True on success."""
    if not credentials_json:
        log.warning("gmail.no_credentials")
        return False

    try:
        service = _build_gmail_service(credentials_json)
        message = MIMEMultipart("alternative")
        message["to"] = ", ".join(to)
        message["subject"] = subject
        if cc:
            message["cc"] = ", ".join(cc)

        html_part = MIMEText(body_html, "html")
        message.attach(html_part)

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        service.users().messages().send(userId="me", body={"raw": raw}).execute()
        log.info("gmail.sent", to=to, subject=subject)
        return True
    except Exception as exc:
        log.error("gmail.send_failed", error=str(exc))
        return False


def get_gmail_auth_url(redirect_uri: Optional[str] = None) -> str:
    """Generate OAuth2 authorization URL for Gmail."""
    from google_auth_oauthlib.flow import Flow
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uris": [redirect_uri or settings.GOOGLE_REDIRECT_URI],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=["https://www.googleapis.com/auth/gmail.send"],
    )
    flow.redirect_uri = redirect_uri or settings.GOOGLE_REDIRECT_URI
    auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
    return auth_url


async def exchange_gmail_code(code: str, redirect_uri: Optional[str] = None) -> str:
    """Exchange OAuth2 code for credentials JSON string."""
    from google_auth_oauthlib.flow import Flow
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uris": [redirect_uri or settings.GOOGLE_REDIRECT_URI],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=["https://www.googleapis.com/auth/gmail.send"],
    )
    flow.redirect_uri = redirect_uri or settings.GOOGLE_REDIRECT_URI
    flow.fetch_token(code=code)
    return flow.credentials.to_json()
