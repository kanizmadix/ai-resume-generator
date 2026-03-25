"""
Skill matching: extract required skills from a job description, score the
candidate's coverage, identify gaps and skills to highlight.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import anthropic

from config import settings
from exceptions import ResumeGenerationError
from logger import get_logger, log_claude_call
from models import SkillMatchResult

logger = get_logger(__name__)


SKILL_MATCHER_SYSTEM_PROMPT = """You are an expert technical recruiter and skills analyst.
Given a job description and a list of candidate skills, you:
1. Extract the required and preferred skills from the job description.
2. Map the candidate's skills against required skills (case-insensitive, allow synonyms).
3. Compute a coverage score from 0 to 100 reflecting how well the candidate's skills cover the role's must-haves.
4. List skills the candidate is missing that matter for this role.
5. Suggest the top skills the candidate should highlight on their resume for this job.

You ALWAYS respond with strict, valid JSON, no prose before or after, matching this schema:
{
  "coverage_score": <int 0-100>,
  "matched_skills": [<string>, ...],
  "missing_skills": [<string>, ...],
  "skills_to_highlight": [<string>, ...],
  "required_skills": [<string>, ...],
  "summary": "<one short paragraph>"
}

Rules:
- Output JSON only. No markdown fences, no commentary.
- Skill names should be canonical (e.g., "PostgreSQL" not "postgres").
- Be honest about the coverage score; do not inflate."""


def _extract_json(text: str) -> dict:
    """Extract a JSON object from a possibly-fenced response."""
    text = text.strip()
    # Strip ``` fences if present
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    # Find the outermost { ... }
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ResumeGenerationError("Model did not return JSON")
    return json.loads(text[start : end + 1])


def match_skills(
    candidate_skills: str,
    job_description: str,
    client: anthropic.Anthropic | None = None,
) -> SkillMatchResult:
    """Call Claude with cached system prompt and parse the JSON result."""
    cli = client or anthropic.Anthropic()

    user_content = (
        "CANDIDATE SKILLS:\n"
        f"{candidate_skills}\n\n"
        "JOB DESCRIPTION:\n"
        f"{job_description}\n\n"
        "Return the JSON object now."
    )

    t0 = time.perf_counter()
    try:
        resp = cli.messages.create(
            model=settings.MODEL,
            max_tokens=2048,
            system=[
                {
                    "type": "text",
                    "text": SKILL_MATCHER_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )
    except anthropic.APIError as exc:
        raise ResumeGenerationError(f"Claude API error: {exc}") from exc

    duration_ms = (time.perf_counter() - t0) * 1000
    log_claude_call(logger, "skill_match", settings.MODEL, resp.usage, duration_ms)

    raw_text = resp.content[0].text if resp.content else ""
    data = _extract_json(raw_text)
    return SkillMatchResult(**data)
