"""Workflow Engine — classifies meetings and dispatches typed workflows."""
from __future__ import annotations

from enum import StrEnum
from typing import Any, Optional
from uuid import UUID

import structlog

from mip.core.events import DomainEvent, EventType, workflow_triggered_event
from mip.core.event_bus import event_bus

log = structlog.get_logger(__name__)


class MeetingType(StrEnum):
    SALES = "sales"
    HR_INTERVIEW = "hr_interview"
    LEGAL = "legal"
    PROJECT = "project"
    EDUCATIONAL = "educational"
    SUPPORT_CALL = "support_call"
    BOARD = "board"
    CUSTOM = "custom"
    UNKNOWN = "unknown"


WORKFLOW_REGISTRY: dict[str, "WorkflowDefinition"] = {}


class WorkflowDefinition:
    meeting_type: str
    extraction_schema: dict[str, Any]
    prompt_template_keys: list[str]
    automation_rules: list[dict[str, Any]]
    integration_hooks: list[str]
    output_schema: dict[str, Any]

    def __init__(
        self,
        meeting_type: str,
        extraction_schema: dict,
        prompt_template_keys: list[str],
        automation_rules: list[dict],
        integration_hooks: list[str],
        output_schema: dict,
    ) -> None:
        self.meeting_type = meeting_type
        self.extraction_schema = extraction_schema
        self.prompt_template_keys = prompt_template_keys
        self.automation_rules = automation_rules
        self.integration_hooks = integration_hooks
        self.output_schema = output_schema
        WORKFLOW_REGISTRY[meeting_type] = self


def register_defaults() -> None:
    WorkflowDefinition(
        meeting_type=MeetingType.SALES,
        extraction_schema={
            "pain_points": "list[str]",
            "budget": "str | null",
            "urgency": "low|medium|high",
            "decision_makers": "list[str]",
            "competitors": "list[str]",
            "objections": "list[str]",
            "sentiment": "positive|neutral|negative",
            "close_probability": "float 0-1",
            "next_best_action": "str",
        },
        prompt_template_keys=["sales.extract_intelligence", "sales.generate_followup"],
        automation_rules=[
            {"trigger": "close_probability > 0.7", "action": "notify_crm"},
            {"trigger": "always", "action": "create_followup_email"},
        ],
        integration_hooks=["crm", "email"],
        output_schema={"type": "SalesIntelligence"},
    )

    WorkflowDefinition(
        meeting_type=MeetingType.HR_INTERVIEW,
        extraction_schema={
            "candidate_name": "str",
            "role": "str",
            "skills_mentioned": "list[str]",
            "red_flags": "list[str]",
            "recommendation": "proceed|hold|reject",
            "sentiment": "str",
            "next_steps": "list[str]",
        },
        prompt_template_keys=["hr.extract_interview", "hr.generate_feedback"],
        automation_rules=[
            {"trigger": "recommendation == proceed", "action": "schedule_next_round"},
        ],
        integration_hooks=["email", "calendar"],
        output_schema={"type": "HRInterviewSummary"},
    )

    WorkflowDefinition(
        meeting_type=MeetingType.PROJECT,
        extraction_schema={
            "decisions": "list[str]",
            "action_items": "list[{owner, description, due_date}]",
            "blockers": "list[str]",
            "risks": "list[str]",
            "milestones_discussed": "list[str]",
        },
        prompt_template_keys=["project.extract_decisions", "project.generate_standup"],
        automation_rules=[
            {"trigger": "always", "action": "create_tasks"},
        ],
        integration_hooks=["slack", "email"],
        output_schema={"type": "ProjectMeetingOutput"},
    )

    WorkflowDefinition(
        meeting_type=MeetingType.LEGAL,
        extraction_schema={
            "parties": "list[str]",
            "clauses_discussed": "list[str]",
            "agreements": "list[str]",
            "open_issues": "list[str]",
            "next_review_date": "date | null",
        },
        prompt_template_keys=["legal.extract_clauses", "legal.generate_summary"],
        automation_rules=[
            {"trigger": "always", "action": "create_review_reminder"},
        ],
        integration_hooks=["email"],
        output_schema={"type": "LegalMeetingSummary"},
    )

    WorkflowDefinition(
        meeting_type=MeetingType.EDUCATIONAL,
        extraction_schema={
            "topics_covered": "list[str]",
            "learning_objectives": "list[str]",
            "key_takeaways": "list[str]",
            "assignments": "list[{student, task, due_date}]",
            "questions_raised": "list[str]",
        },
        prompt_template_keys=["education.extract_content", "education.generate_notes"],
        automation_rules=[
            {"trigger": "assignments not empty", "action": "create_tasks"},
        ],
        integration_hooks=["email"],
        output_schema={"type": "EducationSessionOutput"},
    )

    WorkflowDefinition(
        meeting_type=MeetingType.BOARD,
        extraction_schema={
            "decisions": "list[str]",
            "votes": "list[{topic, outcome}]",
            "action_items": "list[{owner, description, due_date}]",
            "risks": "list[str]",
        },
        prompt_template_keys=["board.extract_minutes"],
        automation_rules=[{"trigger": "always", "action": "create_tasks"}],
        integration_hooks=["email"],
        output_schema={"type": "BoardMeetingOutput"},
    )

    WorkflowDefinition(
        meeting_type=MeetingType.SUPPORT_CALL,
        extraction_schema={
            "issue_summary": "str",
            "severity": "low|medium|high|critical",
            "resolution_steps": "list[str]",
            "follow_up_required": "bool",
        },
        prompt_template_keys=["support_call.extract_tickets"],
        automation_rules=[{"trigger": "follow_up_required", "action": "create_followup_email"}],
        integration_hooks=["email", "slack"],
        output_schema={"type": "SupportCallOutput"},
    )

    WorkflowDefinition(
        meeting_type=MeetingType.CUSTOM,
        extraction_schema={
            "key_points": "list[str]",
            "decisions": "list[str]",
            "action_items": "list[{description, owner}]",
        },
        prompt_template_keys=["custom.extract_notes"],
        automation_rules=[{"trigger": "always", "action": "create_tasks"}],
        integration_hooks=["email"],
        output_schema={"type": "CustomMeetingOutput"},
    )


register_defaults()


def extract_decisions_from_workflow(workflow_output: dict[str, Any], meeting_type: str) -> list[str]:
    """Pull decision strings from workflow output regardless of meeting type."""
    type_keys = {
        MeetingType.PROJECT: "project.extract_decisions",
        MeetingType.BOARD: "board.extract_minutes",
        MeetingType.LEGAL: "legal.extract_clauses",
        MeetingType.CUSTOM: "custom.extract_notes",
    }
    key = type_keys.get(meeting_type)
    if key and key in workflow_output:
        data = workflow_output[key]
        if isinstance(data, dict):
            for field in ("decisions", "agreements", "key_points"):
                vals = data.get(field)
                if isinstance(vals, list):
                    return [str(v) for v in vals]
    for val in workflow_output.values():
        if isinstance(val, dict):
            for field in ("decisions", "agreements"):
                vals = val.get(field)
                if isinstance(vals, list):
                    return [str(v) for v in vals]
    return []


async def _run_automation_rules(
    definition: WorkflowDefinition,
    results: dict[str, Any],
    meeting_id: UUID,
    organization_id: UUID,
    db,
) -> None:
    """Execute declarative automation rules after workflow extraction."""
    from mip.models.meeting import Task, Email

    for rule in definition.automation_rules:
        action = rule.get("action")
        trigger = rule.get("trigger", "always")

        if trigger != "always":
            if "close_probability" in trigger and ">" in trigger:
                intel = results.get("sales.extract_intelligence", {})
                prob = float(intel.get("close_probability", 0))
                if prob <= 0.7:
                    continue
            elif trigger == "follow_up_required":
                data = next(iter(results.values()), {})
                if not (isinstance(data, dict) and data.get("follow_up_required")):
                    continue

        if action == "create_tasks":
            for key, data in results.items():
                if not isinstance(data, dict):
                    continue
                items = data.get("action_items") or data.get("assignments") or []
                for item in items:
                    if isinstance(item, dict):
                        desc = item.get("description") or item.get("task") or str(item)
                        task = Task(
                            meeting_id=meeting_id,
                            organization_id=organization_id,
                            description=desc,
                            assignee_name=item.get("owner") or item.get("student"),
                            priority="medium",
                            status="pending",
                        )
                        db.add(task)

        elif action == "create_followup_email":
            log.info("automation.create_followup_email", meeting_id=str(meeting_id))

        elif action == "notify_crm":
            from mip.workers.tasks import sync_crm
            sync_crm.delay(str(meeting_id))


class WorkflowEngine:
    async def classify_meeting(self, transcript_text: str, ai_orchestrator) -> str:
        """Use AI to classify meeting type."""
        from mip.ai.prompts import render_prompt
        prompt = render_prompt(
            "meeting.classify",
            {"transcript": transcript_text[:3000]},
        )
        result = await ai_orchestrator.chat_completion(
            system="You classify meeting types. Reply with only one of: "
                   "sales, hr_interview, legal, project, educational, support_call, board, custom",
            user=prompt,
            max_tokens=20,
        )
        detected = result.strip().lower()
        return detected if detected in [t.value for t in MeetingType] else MeetingType.UNKNOWN

    async def execute(
        self,
        meeting_id: UUID,
        meeting_type: str,
        transcript_text: str,
        ai_orchestrator,
        db,
        organization_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Run workflow for meeting type, return structured output."""
        definition = WORKFLOW_REGISTRY.get(meeting_type)
        if not definition:
            log.warning("workflow.unknown_type", meeting_type=meeting_type)
            return {}

        from mip.ai.prompts import render_prompt
        results: dict[str, Any] = {}

        for key in definition.prompt_template_keys:
            prompt = render_prompt(key, {"transcript": transcript_text, "schema": definition.extraction_schema})
            output = await ai_orchestrator.chat_completion_json(
                system=f"You are a meeting analyst. Extract data following the JSON schema.",
                user=prompt,
            )
            results[key] = output

        await _run_automation_rules(
            definition, results, meeting_id, organization_id or meeting_id, db
        )

        await event_bus.publish(workflow_triggered_event(meeting_id, meeting_type))
        log.info("workflow.executed", meeting_id=str(meeting_id), type=meeting_type)
        return results


workflow_engine = WorkflowEngine()
