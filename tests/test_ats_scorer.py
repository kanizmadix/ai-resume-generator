"""Tests for the ATS scorer with a mocked Anthropic client."""

from __future__ import annotations

import json

import pytest

from ats_scorer import score_ats
from exceptions import ATSScoreError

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
    assert result.overall_score == 76
    assert result.keyword_match_pct == 72
    assert len(result.criteria) == 6
    assert len(result.fixes) == 2


def test_score_ats_handles_fenced_json(fake_anthropic_factory, sample_resume_md, sample_jd):
    fenced = "```json\n" + SAMPLE_PAYLOAD + "\n```"
    fake = fake_anthropic_factory(fenced)
    result = score_ats(sample_resume_md, sample_jd, client=fake)
    assert result.overall_score == 76


def test_score_ats_uses_cache_control(fake_anthropic_factory, sample_resume_md, sample_jd):
    fake = fake_anthropic_factory(SAMPLE_PAYLOAD)
    score_ats(sample_resume_md, sample_jd, client=fake)
    call = fake.messages.calls[0]
    sys_blocks = call["system"]
    assert sys_blocks[0]["cache_control"] == {"type": "ephemeral"}


@pytest.mark.parametrize("invalid", ["missing", "duplicate", "unknown"])
def test_incomplete_criteria_rejected(fake_anthropic_factory, invalid):
    data = json.loads(SAMPLE_PAYLOAD)
    rows = data["criteria"]
    if invalid == "missing":
        rows.pop()
    elif invalid == "duplicate":
        rows.append(rows[0])
    else:
        rows[0]["name"] = "extra"
    with pytest.raises(ATSScoreError):
        score_ats("resume", "job", client=fake_anthropic_factory(json.dumps(data)))


@pytest.mark.parametrize("totals", [{}, {"overall_score": 99, "keyword_match_pct": 1}])
def test_totals_derived_from_criteria(fake_anthropic_factory, totals):
    rows = json.loads(SAMPLE_PAYLOAD)["criteria"][::-1]
    data = {"criteria": rows, **totals}
    result = score_ats("resume", "job", client=fake_anthropic_factory(json.dumps(data)))
    assert (result.overall_score, result.keyword_match_pct) == (76, 72)
