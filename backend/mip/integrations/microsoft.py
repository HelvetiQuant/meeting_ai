"""Microsoft Graph API integration — email via Outlook."""
from __future__ import annotations

from typing import Optional
import structlog

from mip.core.config import settings

log = structlog.get_logger(__name__)


async def get_ms_access_token(user_id: str, refresh_token: str) -> Optional[str]:
    """Acquire access token from Microsoft identity platform using refresh token."""
    import msal
    app = msal.ConfidentialClientApplication(
        client_id=settings.MICROSOFT_CLIENT_ID,
        client_credential=settings.MICROSOFT_CLIENT_SECRET,
        authority=f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}",
    )
    result = app.acquire_token_by_refresh_token(
        refresh_token,
        scopes=["https://graph.microsoft.com/Mail.Send"],
    )
    if "access_token" in result:
        return result["access_token"]
    log.error("ms_graph.token_failed", error=result.get("error_description"))
    return None


async def send_outlook_email(
    access_token: str,
    to: list[str],
    subject: str,
    body_html: str,
    cc: Optional[list[str]] = None,
) -> bool:
    """Send email via Microsoft Graph /sendMail endpoint."""
    import httpx

    recipients = [{"emailAddress": {"address": addr}} for addr in to]
    cc_list = [{"emailAddress": {"address": addr}} for addr in (cc or [])]

    payload = {
        "message": {
            "subject": subject,
            "body": {"contentType": "HTML", "content": body_html},
            "toRecipients": recipients,
            "ccRecipients": cc_list,
        },
        "saveToSentItems": True,
    }

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://graph.microsoft.com/v1.0/me/sendMail",
            json=payload,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
        )

    if resp.status_code == 202:
        log.info("ms_graph.email_sent", to=to)
        return True

    log.error("ms_graph.email_failed", status=resp.status_code, body=resp.text)
    return False


def get_ms_auth_url(redirect_uri: str) -> str:
    """Generate Microsoft OAuth2 authorization URL."""
    import msal
    app = msal.PublicClientApplication(
        client_id=settings.MICROSOFT_CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}",
    )
    flow = app.initiate_auth_code_flow(
        scopes=["https://graph.microsoft.com/Mail.Send", "offline_access"],
        redirect_uri=redirect_uri,
    )
    return flow["auth_uri"]
