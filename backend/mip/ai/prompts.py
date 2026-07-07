"""Versioned AI prompt library — all prompts defined here as templates."""
from __future__ import annotations

from typing import Any

from jinja2 import Environment, BaseLoader

_jinja_env = Environment(loader=BaseLoader(), autoescape=False)


PROMPT_LIBRARY: dict[str, str] = {
    # ---- Meeting classification ----
    "meeting.classify": """
You are an expert meeting analyst.

Classify the following meeting transcript into one of these categories:
sales, hr_interview, legal, project, educational, support_call, board, custom

Transcript:
{{ transcript }}

Reply with only the category name.
""",

    # ---- Summarization ----
    "meeting.summarize": """
Produce a concise, professional summary of this {{ type }} meeting.
Include: key discussion points, decisions made, action items, and outcomes.

Transcript:
{{ transcript }}
""",

    # ---- Entity extraction ----
    "meeting.extract_entities": """
Extract all named entities from this meeting transcript.

Return JSON with keys:
- people: list of person names mentioned
- organizations: list of org/company names
- products: list of products/services mentioned
- locations: list of locations mentioned
- dates: list of dates/deadlines mentioned
- topics: list of main topics discussed

Transcript:
{{ transcript }}
""",

    # ---- Task generation ----
    "meeting.generate_tasks": """
Extract all action items and follow-up tasks from this meeting transcript.

Return JSON with key "tasks", where each task has:
- description: clear action description
- assignee_name: person responsible (or null)
- due_date: ISO date string if mentioned (or null)
- priority: low | medium | high

Transcript:
{{ transcript }}
""",

    # ---- Sales intelligence ----
    "sales.generate_followup": """
Based on this sales meeting transcript, draft a follow-up action plan.

Return JSON with:
- followup_email_subject: string
- followup_email_body: string (plain text)
- next_steps: list of strings
- crm_notes: string (brief CRM entry)

Transcript:
{{ transcript }}
""",

    "sales.extract_intelligence": """
Analyze this sales meeting transcript and extract CRM-ready intelligence.

Return JSON with:
- pain_points: list of customer pain points mentioned
- budget: budget range or amount if mentioned (null if not)
- urgency: low | medium | high
- decision_makers: list of names/roles who make purchasing decisions
- competitors: list of competitors mentioned
- objections: list of objections raised
- sentiment: positive | neutral | negative
- close_probability: float between 0 and 1
- next_best_action: recommended next step as a string

Transcript:
{{ transcript }}
""",

    # ---- HR interview ----
    "hr.extract_interview": """
Analyze this HR interview transcript.

Return JSON with:
- candidate_name: string
- role: position being interviewed for
- skills_mentioned: list of skills the candidate mentioned
- red_flags: list of potential concerns observed
- recommendation: proceed | hold | reject
- sentiment: overall tone assessment
- next_steps: list of recommended actions

Transcript:
{{ transcript }}
""",

    "hr.generate_feedback": """
Write structured interview feedback for this candidate based on the following summary:

{{ transcript }}

Return JSON with: subject, feedback_text, recommendation, next_steps.
""",

    # ---- Project meeting ----
    "project.extract_decisions": """
Extract structured information from this project meeting.

Return JSON with:
- decisions: list of decisions made
- action_items: list of {owner, description, due_date}
- blockers: list of blockers or impediments
- risks: list of risks identified
- milestones_discussed: list of milestones mentioned

Transcript:
{{ transcript }}
""",

    "project.generate_standup": """
Generate a concise standup update based on this project meeting:
{{ transcript }}

Return JSON with: what_was_done, what_is_next, blockers.
""",

    # ---- Legal ----
    "legal.extract_clauses": """
Analyze this legal meeting transcript.

Return JSON with:
- parties: list of parties mentioned
- clauses_discussed: list of contract clauses or legal points discussed
- agreements: list of agreements reached
- open_issues: list of unresolved points
- next_review_date: ISO date string if mentioned (null otherwise)

Transcript:
{{ transcript }}
""",

    "legal.generate_summary": """
Write a formal legal meeting summary based on:
{{ transcript }}

Return JSON with: title, summary, open_items, next_review_date.
""",

    # ---- Education ----
    "education.extract_content": """
Analyze this educational session transcript.

Return JSON with:
- topics_covered: list of topics
- learning_objectives: list of objectives
- key_takeaways: list of key points
- assignments: list of {student, task, due_date}
- questions_raised: list of questions that came up

Transcript:
{{ transcript }}
""",

    "education.generate_notes": """
Generate study notes from this educational session:
{{ transcript }}

Return JSON with: title, summary, key_concepts, assignments.
""",

    # ---- Email templates ----
    "email.thank_you": """
Write a professional thank-you email after a meeting.

Meeting summary:
{{ summary }}

Recipient: {{ recipient }}
Sender: {{ sender }}

Return JSON with: subject, body_html, body_text.
""",

    "email.follow_up": """
Write a professional follow-up email after a meeting.
Include action items and next steps from the summary.

Meeting summary:
{{ summary }}

Recipient: {{ recipient }}
Sender: {{ sender }}

Return JSON with: subject, body_html, body_text.
""",

    "email.proposal": """
Write a professional proposal email based on this sales meeting summary:
{{ summary }}

Recipient: {{ recipient }}
Sender: {{ sender }}

Return JSON with: subject, body_html, body_text.
""",

    "email.reminder": """
Write a professional reminder email for follow-up on commitments made in this meeting:
{{ summary }}

Days since meeting: {{ days }}
Recipient: {{ recipient }}
Sender: {{ sender }}

Return JSON with: subject, body_html, body_text.
""",

    # ---- Real-time advisor ----
    "meeting.live_advice": """
You are a real-time meeting co-pilot. Based on the recent conversation and any
relevant prior context, give SHORT, actionable advice to the participant who is
running this meeting. Be specific and practical.

Relevant prior context (long-term memory):
{{ memory }}

Recent conversation (most recent last):
{{ window }}

Return JSON with:
- suggestions: array of objects, each {text, category, urgency}
  - category: one of "question", "objection_handling", "next_step", "risk", "rapport", "data_point"
  - urgency: "low" | "medium" | "high"
- talking_points: array of short strings the participant could say next
- watch_outs: array of short risk/warning strings (may be empty)

Keep each suggestion under 140 characters. Return at most 3 suggestions.
""",

    # ---- Board / support / custom ----
    "board.extract_minutes": """
Analyze this board meeting transcript.

Return JSON with:
- decisions: list of formal decisions
- votes: list of {topic, outcome}
- action_items: list of {owner, description, due_date}
- risks: list of risks discussed
- next_meeting_date: ISO date or null

Transcript:
{{ transcript }}
""",

    "support_call.extract_tickets": """
Analyze this support call transcript.

Return JSON with:
- issue_summary: string
- severity: low | medium | high | critical
- resolution_steps: list of strings
- follow_up_required: boolean
- customer_sentiment: positive | neutral | negative

Transcript:
{{ transcript }}
""",

    "custom.extract_notes": """
Analyze this meeting transcript and extract structured notes.

Return JSON with:
- key_points: list of strings
- decisions: list of strings
- action_items: list of {description, owner}
- open_questions: list of strings

Transcript:
{{ transcript }}
""",

    # ---- Knowledge graph ----
    "knowledge.extract_graph": """
Extract a knowledge graph from this meeting transcript.

Return JSON with:
- entities: list of {id, type, name, attributes} where type is Person|Organization|Topic|Decision|Task|Product|Problem
- relationships: list of {source_id, target_id, type} where type is attended|discussed|decided|owns|relates_to|follows_up

Transcript:
{{ transcript }}
""",
}


def render_prompt(key: str, context: dict[str, Any]) -> str:
    """Render a named prompt template with the given context."""
    template_str = PROMPT_LIBRARY.get(key)
    if not template_str:
        raise KeyError(f"Prompt key '{key}' not found in library")
    template = _jinja_env.from_string(template_str)
    return template.render(**context).strip()


def list_prompts() -> list[str]:
    return sorted(PROMPT_LIBRARY.keys())
