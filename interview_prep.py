"""
Interview preparation: 10 likely questions + 5 questions to ask the interviewer.
"""

from __future__ import annotations

import time

import anthropic

from config import settings
from exceptions import ResumeGenerationError
from logger import get_logger, log_claude_call
from models import InterviewPrepResult
from skill_matcher import _extract_json

logger = get_logger(__name__)


INTERVIEW_PREP_SYSTEM_PROMPT = """You are an experienced interview coach.
Given a resume and a target job description, you generate a tailored prep pack.

Return STRICT JSON ONLY (no fences, no prose) matching:
{
  "likely_questions": [
    {"question": "<string>", "category": "behavioral|technical|situational", "answer_hint": "<string>"},
    ... 10 items total ...
  ],
  "questions_to_ask": [<string>, ... 5 items ...]
}

Rules:
- Mix categories: at least 3 behavioral, 3 technical, 2 situational, plus 2 wildcard.
- "answer_hint" is a one-sentence STAR-method or framework hint, NOT a full answer.
- "questions_to_ask" should reflect signals from the JD (team structure, tech stack, growth, etc.).
- Output JSON only."""


def generate_interview_prep(
    resume: str,
    job_description: str,
    client: anthropic.Anthropic | None = None,
) -> InterviewPrepResult:
    cli = client or anthropic.Anthropic()
    user_content = (
        "RESUME:\n"
        f"{resume}\n\n"
        "JOB DESCRIPTION:\n"
        f"{job_description}\n\n"
        "Return the JSON now."
    )

    t0 = time.perf_counter()
    try:
        resp = cli.messages.create(
            model=settings.MODEL,
            max_tokens=3000,
            system=[
                {
                    "type": "text",
                    "text": INTERVIEW_PREP_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )
    except anthropic.APIError as exc:
        raise ResumeGenerationError(f"Claude API error: {exc}") from exc

    duration_ms = (time.perf_counter() - t0) * 1000
    log_claude_call(logger, "interview_prep", settings.MODEL, resp.usage, duration_ms)

    raw_text = resp.content[0].text if resp.content else ""
    data = _extract_json(raw_text)
    return InterviewPrepResult(**data)
