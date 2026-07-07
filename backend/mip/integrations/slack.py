"""Slack integration — post meeting summaries and task notifications."""
from __future__ import annotations

from typing import Any, Optional
import structlog

from mip.core.config import settings

log = structlog.get_logger(__name__)


async def post_message(
    channel: str,
    text: str,
    blocks: Optional[list[dict[str, Any]]] = None,
    bot_token: Optional[str] = None,
) -> bool:
    import httpx
    token = bot_token or settings.SLACK_BOT_TOKEN
    if not token:
        log.warning("slack.no_token")
        return False

    payload: dict[str, Any] = {"channel": channel, "text": text}
    if blocks:
        payload["blocks"] = blocks

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://slack.com/api/chat.postMessage",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )

    data = resp.json()
    if data.get("ok"):
        log.info("slack.message_sent", channel=channel)
        return True
    log.error("slack.send_failed", error=data.get("error"))
    return False


async def post_meeting_summary(
    channel: str,
    meeting_title: str,
    summary: str,
    tasks: list[dict[str, Any]],
    meeting_url: str,
) -> bool:
    blocks = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": f"📋 Meeting Summary: {meeting_title}"},
        },
        {"type": "divider"},
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": summary[:3000]},
        },
    ]

    if tasks:
        task_lines = "\n".join(
            f"• *{t.get('assignee_name', 'TBD')}*: {t.get('description', '')}" for t in tasks[:10]
        )
        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": f"*Action Items:*\n{task_lines}"},
        })

    blocks.append({
        "type": "actions",
        "elements": [
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "View Full Meeting"},
                "url": meeting_url,
                "style": "primary",
            }
        ],
    })

    return await post_message(channel, f"Meeting Summary: {meeting_title}", blocks=blocks)
