"""Prompt library tests."""
import pytest
from mip.ai.prompts import render_prompt, list_prompts, PROMPT_LIBRARY


def test_all_prompts_render():
    """Verify every prompt in the library renders without error."""
    dummy_ctx = {
        "transcript": "This is a test transcript.",
        "type": "sales",
        "schema": {},
        "summary": "A summary.",
        "recipient": "Alice",
        "sender": "Bob",
        "days": 7,
    }
    for key in list_prompts():
        rendered = render_prompt(key, dummy_ctx)
        assert isinstance(rendered, str)
        assert len(rendered) > 0


def test_missing_key_raises():
    with pytest.raises(KeyError):
        render_prompt("nonexistent.prompt", {})


def test_sales_intelligence_prompt_contains_fields():
    rendered = render_prompt("sales.extract_intelligence", {"transcript": "budget $10k"})
    assert "pain_points" in rendered
    assert "close_probability" in rendered


def test_email_followup_prompt_interpolates_recipient():
    rendered = render_prompt("email.follow_up", {
        "summary": "We discussed pricing.",
        "recipient": "Natalia",
        "sender": "MIP",
    })
    assert "Natalia" in rendered


def test_list_prompts_is_sorted():
    keys = list_prompts()
    assert keys == sorted(keys)
