"""AI Gateway endpoints — direct access to AI capabilities."""
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from mip.core.security import require_role
from mip.ai.orchestrator import ai_orchestrator
from mip.ai.prompts import list_prompts

router = APIRouter(prefix="/ai", tags=["ai"])


class TranscribeRequest(BaseModel):
    audio_url: Optional[str] = None
    language: Optional[str] = None


class SummarizeRequest(BaseModel):
    transcript: str
    meeting_type: str = "unknown"


class ExtractInsightsRequest(BaseModel):
    transcript: str
    meeting_type: str = "unknown"


class GenerateTasksRequest(BaseModel):
    transcript: str


class GenerateEmailRequest(BaseModel):
    email_type: str = "follow_up"
    meeting_summary: str
    recipient_name: str
    sender_name: str


class ClassifyRequest(BaseModel):
    transcript: str


class KnowledgeGraphRequest(BaseModel):
    transcript: str


@router.post("/summarize")
async def summarize(
    body: SummarizeRequest,
    claims: dict = Depends(require_role("member")),
) -> dict[str, str]:
    summary = await ai_orchestrator.summarize(body.transcript, body.meeting_type)
    return {"summary": summary}


@router.post("/extract-insights")
async def extract_insights(
    body: ExtractInsightsRequest,
    claims: dict = Depends(require_role("member")),
) -> dict[str, Any]:
    entities = await ai_orchestrator.extract_entities(body.transcript)
    if body.meeting_type == "sales":
        sales = await ai_orchestrator.extract_sales_intelligence(body.transcript)
        return {"entities": entities, "sales_intelligence": sales}
    return {"entities": entities}


@router.post("/generate-tasks")
async def generate_tasks(
    body: GenerateTasksRequest,
    claims: dict = Depends(require_role("member")),
) -> dict[str, Any]:
    tasks = await ai_orchestrator.generate_tasks(body.transcript)
    return {"tasks": tasks}


@router.post("/generate-email")
async def generate_email(
    body: GenerateEmailRequest,
    claims: dict = Depends(require_role("member")),
) -> dict[str, Any]:
    email = await ai_orchestrator.generate_email(
        body.email_type,
        body.meeting_summary,
        body.recipient_name,
        body.sender_name,
    )
    return email


@router.post("/classify-meeting")
async def classify_meeting(
    body: ClassifyRequest,
    claims: dict = Depends(require_role("member")),
) -> dict[str, str]:
    meeting_type = await ai_orchestrator.classify_meeting(body.transcript)
    return {"meeting_type": meeting_type}


@router.post("/build-knowledge-graph")
async def build_knowledge_graph(
    body: KnowledgeGraphRequest,
    claims: dict = Depends(require_role("member")),
) -> dict[str, Any]:
    graph_data = await ai_orchestrator.build_knowledge_graph_data(body.transcript)
    return graph_data


@router.get("/prompts")
async def list_prompt_keys(claims: dict = Depends(require_role("admin"))) -> list[str]:
    return list_prompts()
