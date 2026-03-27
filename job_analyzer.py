"""
Job description analyzer: seniority, responsibilities, must/nice-to-have skills,
red flags, salary band heuristic, and cultural signals.
"""

from __future__ import annotations

import time

import anthropic

from config import settings
from exceptions import ResumeGenerationError
from logger import get_logger, log_claude_call
from models import JobAnalysisResult
from skill_matcher import _extract_json

logger = get_logger(__name__)


JOB_ANALYZER_SYSTEM_PROMPT = """You are a senior recruiter and compensation analyst.
Given a job description, extract a structured analysis.

Return strict JSON ONLY (no fences, no commentary) matching:
{
  "seniority": "<intern|junior|mid|senior|staff|principal|director|vp|c-level|unknown>",
  "key_responsibilities": [<short string>, ...],
  "must_have_skills": [<string>, ...],
  "nice_to_have_skills": [<string>, ...],
  "red_flags": [<string>, ...],   // e.g. unicorn expectations, scope creep, vague comp
  "salary_band_estimate": "<string, e.g. 'USD 140k-180k base, US-remote'>",
  "cultural_signals": [<string>, ...]
}

Rules:
- Be specific and concrete. Avoid generic filler.
- "red_flags" should call out unrealistic combinations of skills/years, missing scope,
  excessive on-call, or other concerning patterns.
- "salary_band_estimate" is a heuristic. If the JD lists salary, use it; otherwise estimate
  from location + level + skills, and prepend "estimate:".
- Output JSON only."""


def analyze_job(
    job_description: str,
    client: anthropic.Anthropic | None = None,
) -> JobAnalysisResult:
    cli = client or anthropic.Anthropic()
    user_content = (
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
                    "text": JOB_ANALYZER_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )
    except anthropic.APIError as exc:
        raise ResumeGenerationError(f"Claude API error: {exc}") from exc

    duration_ms = (time.perf_counter() - t0) * 1000
    log_claude_call(logger, "job_analysis", settings.MODEL, resp.usage, duration_ms)

    raw_text = resp.content[0].text if resp.content else ""
    data = _extract_json(raw_text)
    return JobAnalysisResult(**data)
