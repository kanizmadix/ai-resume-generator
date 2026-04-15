"""Tests for the ATS scorer with a mocked Anthropic client."""

from __future__ import annotations

import json

from ats_scorer import score_ats


SAMPLE_PAYLOAD = json.dumps(
    {
        "overall_score": 78,
        "keyword_match_pct": 72,
        "criteria": [
            {"name": "keyword_match", "score": 72, "notes": "Most must-haves present"},
            {"name": "format_compliance", "score": 90, "notes": "Clean headings"},
            {"name": "length", "score": 85, "notes": "1 page appropriate"},
            {"name": "contact_info", "score": 95, "notes": "Complete"},
            {"name": "action_verbs", "score": 80, "notes": "Strong verbs"},
            {"name": "quantification", "score": 60, "notes": "Add more numbers"},
        ],
        "fixes": [
            "Add quantified outcomes to 3 more bullets",
            "Mention Kafka explicitly in skills section",
        ],
    }
)


def test_score_ats_parses_json(fake_anthropic_factory, sample_resume_md, sample_jd):
    fake = fake_anthropic_factory(SAMPLE_PAYLOAD)
    result = score_ats(sample_resume_md, sample_jd, client=fake)
    assert result.overall_score == 78
    assert result.keyword_match_pct == 72
    assert len(result.criteria) == 6
    assert len(result.fixes) == 2


def test_score_ats_handles_fenced_json(fake_anthropic_factory, sample_resume_md, sample_jd):
    fenced = "```json\n" + SAMPLE_PAYLOAD + "\n```"
    fake = fake_anthropic_factory(fenced)
    result = score_ats(sample_resume_md, sample_jd, client=fake)
    assert result.overall_score == 78


def test_score_ats_uses_cache_control(fake_anthropic_factory, sample_resume_md, sample_jd):
    fake = fake_anthropic_factory(SAMPLE_PAYLOAD)
    score_ats(sample_resume_md, sample_jd, client=fake)
    call = fake.messages.calls[0]
    sys_blocks = call["system"]
    assert sys_blocks[0]["cache_control"] == {"type": "ephemeral"}
