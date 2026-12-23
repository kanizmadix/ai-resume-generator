"""
ATS scoring: evaluate a markdown resume against a target job description.
"""

from __future__ import annotations

import time

import anthropic
from pydantic import ValidationError

from config import settings
from exceptions import ATSScoreError, ResumeGenerationError
from logger import get_logger, log_claude_call
from models import ATSScoreResult
from skill_matcher import _extract_json

logger = get_logger(__name__)


WEIGHTS = {
    "keyword_match": 35,
    "quantification": 20,
    "action_verbs": 15,
    "format_compliance": 15,
    "contact_info": 8,
    "length": 7,
}


ATS_SYSTEM_PROMPT = """You are an ATS (Applicant Tracking System) compliance expert.
You score resumes against jobs using these criteria, each 0-100:
  - keyword_match: % of must-have JD keywords present in the resume
  - format_compliance: clean headings, no tables/images, parseable structure
  - length: appropriate length for seniority (1 page <7yrs, 2 pages otherwise)
  - contact_info: complete and properly placed
  - action_verbs: bullets begin with strong active verbs
  - quantification: % of bullets that include metrics

Return STRICT JSON ONLY (no fences, no prose), matching:
{
  "criteria": [
    {"name": "keyword_match",     "score": <int>, "notes": "<short>"},
    {"name": "format_compliance", "score": <int>, "notes": "<short>"},
    {"name": "length",            "score": <int>, "notes": "<short>"},
    {"name": "contact_info",      "score": <int>, "notes": "<short>"},
    {"name": "action_verbs",      "score": <int>, "notes": "<short>"},
    {"name": "quantification",    "score": <int>, "notes": "<short>"}
  ],
  "fixes": [<concrete actionable fix>, ...]   // 3-7 items, each specific
}

Include each criterion exactly once. The server calculates the total.
Do not recommend claiming a skill based on the job description alone.

Output JSON only."""


def score_ats(
    resume_markdown: str,
    job_description: str,
    client: anthropic.Anthropic | None = None,
) -> ATSScoreResult:
    cli = client or anthropic.Anthropic()
    user_content = (
        "RESUME (markdown):\n"
        f"{resume_markdown}\n\n"
        "JOB DESCRIPTION:\n"
        f"{job_description}\n\n"
        "Return the JSON now."
    )

    t0 = time.perf_counter()
    try:
        resp = cli.messages.create(
            model=settings.MODEL,
            max_tokens=2048,
            system=[
                {
                    "type": "text",
                    "text": ATS_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )
    except anthropic.APIError as exc:
        raise ATSScoreError(f"Claude API error: {exc}") from exc

    duration_ms = (time.perf_counter() - t0) * 1000
    log_claude_call(logger, "ats_score", settings.MODEL, resp.usage, duration_ms)

    raw_text = resp.content[0].text if resp.content else ""
    try:
        data = _extract_json(raw_text)
        # Discard any supplied totals, including responses from the old prompt.
        result = ATSScoreResult(**{**data, "overall_score": 0, "keyword_match_pct": 0})
    except (ResumeGenerationError, ValidationError, ValueError) as exc:
        raise ATSScoreError("Invalid scoring response") from exc

    scores = {row.name: row.score for row in result.criteria}
    if len(result.criteria) != len(scores) or scores.keys() != WEIGHTS.keys():
        raise ATSScoreError("Expected exactly one score for each of the six criteria")
    # Keep the public integer score, rounding half points up.
    weighted = sum(scores[name] * weight for name, weight in WEIGHTS.items())
    result.overall_score = (weighted + 50) // 100
    result.keyword_match_pct = scores["keyword_match"]
    return result
