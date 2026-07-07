"""AI Orchestrator — centralised gateway with provider abstraction and fallback."""
from __future__ import annotations

import json
from typing import Any, Optional

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from mip.core.config import settings

log = structlog.get_logger(__name__)


class AIProvider:
    """Base class for LLM providers."""

    async def chat_completion(
        self,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        raise NotImplementedError

    async def embed(self, text: str) -> list[float]:
        raise NotImplementedError


class OpenAIProvider(AIProvider):
    def __init__(self) -> None:
        from openai import AsyncOpenAI
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def chat_completion(
        self,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": settings.OPENAI_MODEL_CHAT,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self._client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def embed(self, text: str) -> list[float]:
        response = await self._client.embeddings.create(
            model=settings.OPENAI_MODEL_EMBEDDING,
            input=text,
        )
        return response.data[0].embedding


class LocalLLMProvider(AIProvider):
    """Ollama-compatible local LLM provider."""

    def __init__(self) -> None:
        from openai import AsyncOpenAI
        self._client = AsyncOpenAI(
            api_key="local",
            base_url=settings.LOCAL_LLM_BASE_URL,
        )

    async def chat_completion(
        self,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": settings.LOCAL_LLM_MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self._client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    async def embed(self, text: str) -> list[float]:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key="local", base_url=settings.LOCAL_LLM_BASE_URL)
        response = await client.embeddings.create(model="nomic-embed-text", input=text)
        return response.data[0].embedding


class AIOrchestrator:
    """Centralised AI gateway with automatic provider fallback."""

    def __init__(self) -> None:
        self._primary: Optional[AIProvider] = None
        self._fallback: Optional[AIProvider] = None
        self._initialized = False

    def _init_providers(self) -> None:
        if self._initialized:
            return
        if settings.OPENAI_API_KEY:
            self._primary = OpenAIProvider()
            log.info("ai.primary_provider", provider="openai")
        if settings.LOCAL_LLM_ENABLED:
            self._fallback = LocalLLMProvider()
            log.info("ai.fallback_provider", provider="local_llm")
        if not self._primary and not self._fallback:
            raise RuntimeError("No AI provider configured")
        self._initialized = True

    async def chat_completion(
        self,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> str:
        self._init_providers()
        try:
            provider = self._primary or self._fallback
            assert provider
            return await provider.chat_completion(system, user, max_tokens, temperature)
        except Exception as exc:
            log.warning("ai.primary_failed", error=str(exc))
            if self._fallback:
                return await self._fallback.chat_completion(system, user, max_tokens, temperature)
            raise

    async def chat_completion_json(
        self,
        system: str,
        user: str,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        self._init_providers()
        try:
            provider = self._primary or self._fallback
            assert provider
            raw = await provider.chat_completion(system, user, max_tokens, json_mode=True)
            return json.loads(raw)
        except Exception as exc:
            log.warning("ai.json_parse_failed", error=str(exc))
            return {}

    async def embed(self, text: str) -> list[float]:
        self._init_providers()
        provider = self._primary or self._fallback
        assert provider
        return await provider.embed(text)

    async def summarize(self, transcript: str, meeting_type: str) -> str:
        from mip.ai.prompts import render_prompt
        prompt = render_prompt("meeting.summarize", {"transcript": transcript, "type": meeting_type})
        return await self.chat_completion(
            system="You are an expert meeting analyst. Produce a concise, structured summary.",
            user=prompt,
            max_tokens=800,
        )

    async def extract_entities(self, transcript: str) -> dict[str, Any]:
        from mip.ai.prompts import render_prompt
        prompt = render_prompt("meeting.extract_entities", {"transcript": transcript})
        return await self.chat_completion_json(
            system="Extract named entities from a meeting transcript. Return JSON.",
            user=prompt,
        )

    async def generate_tasks(self, transcript: str) -> list[dict[str, Any]]:
        from mip.ai.prompts import render_prompt
        prompt = render_prompt("meeting.generate_tasks", {"transcript": transcript})
        result = await self.chat_completion_json(
            system="Extract actionable tasks from meeting transcript. Return JSON array under key 'tasks'.",
            user=prompt,
        )
        return result.get("tasks", [])

    async def generate_email(
        self,
        email_type: str,
        meeting_summary: str,
        recipient_name: str,
        sender_name: str,
    ) -> dict[str, str]:
        from mip.ai.prompts import render_prompt
        prompt = render_prompt(
            f"email.{email_type}",
            {
                "summary": meeting_summary,
                "recipient": recipient_name,
                "sender": sender_name,
            },
        )
        return await self.chat_completion_json(
            system="Generate a professional email. Return JSON with keys: subject, body_html, body_text.",
            user=prompt,
        )

    async def classify_meeting(self, transcript: str) -> str:
        from mip.engines.workflow.engine import MeetingType
        valid = [t.value for t in MeetingType if t != MeetingType.UNKNOWN]
        valid_types = ", ".join(valid)
        result = await self.chat_completion(
            system=f"Classify the meeting type. Reply with exactly one of: {valid_types}",
            user=f"Transcript excerpt:\n{transcript[:3000]}",
            max_tokens=20,
        )
        detected = result.strip().lower().replace('"', "").replace("'", "")
        if detected in valid:
            return detected
        for v in valid:
            if v in detected:
                return v
        return MeetingType.UNKNOWN

    async def extract_sales_intelligence(self, transcript: str) -> dict[str, Any]:
        from mip.ai.prompts import render_prompt
        prompt = render_prompt("sales.extract_intelligence", {"transcript": transcript})
        return await self.chat_completion_json(
            system="Extract sales intelligence from meeting. Return structured JSON.",
            user=prompt,
        )

    async def generate_advice(
        self,
        conversation_window: str,
        memory_context: str = "No prior context available.",
    ) -> dict[str, Any]:
        """Real-time co-pilot advice based on the recent conversation + memory."""
        from mip.ai.prompts import render_prompt
        prompt = render_prompt(
            "meeting.live_advice",
            {"window": conversation_window, "memory": memory_context},
        )
        result = await self.chat_completion_json(
            system=(
                "You are a concise real-time meeting co-pilot. "
                "Return only valid JSON with keys: suggestions, talking_points, watch_outs."
            ),
            user=prompt,
            max_tokens=500,
        )
        # Normalize shape
        result.setdefault("suggestions", [])
        result.setdefault("talking_points", [])
        result.setdefault("watch_outs", [])
        return result

    async def build_knowledge_graph_data(self, transcript: str) -> dict[str, Any]:
        from mip.ai.prompts import render_prompt
        prompt = render_prompt("knowledge.extract_graph", {"transcript": transcript})
        return await self.chat_completion_json(
            system="Extract knowledge graph entities and relationships from meeting. Return JSON.",
            user=prompt,
        )


ai_orchestrator = AIOrchestrator()
