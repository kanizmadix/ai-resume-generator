"""
Cover letter variants: produce N styled versions (formal / conversational / enthusiastic).
"""

from __future__ import annotations

import time
from typing import Dict, List

import anthropic

from config import settings
from exceptions import ResumeGenerationError
from logger import get_logger, log_claude_call
from models import CoverLetterVariant, CoverLetterVariantsResult
from prompts import COVER_LETTER_SYSTEM_PROMPT

logger = get_logger(__name__)


STYLE_INSTRUCTIONS: Dict[str, str] = {
    "formal": (
        "Write in a formal, polished register. Address the hiring manager respectfully. "
        "Avoid contractions. Emphasize credentials, scope of impact, and disciplined execution."
    ),
    "conversational": (
        "Write in a warm, conversational tone as if speaking with a colleague. Use contractions "
        "and natural rhythm. Lead with a story-driven hook before connecting to the role."
    ),
    "enthusiastic": (
        "Write with high energy and genuine excitement. Open with a bold statement of why this "
        "role + company combination is electric. Keep it confident, never gushing."
    ),
    "concise": (
        "Tight, no-nonsense voice. Three short paragraphs maximum. Every sentence advances the case."
    ),
    "narrative": (
        "Lead with a vivid 2-3 sentence story from the candidate's career, then bridge it to the role."
    ),
}


_STYLE_ORDER = ["formal", "conversational", "enthusiastic", "concise", "narrative"]


def _build_user_content(
    name: str,
    email: str,
    phone: str,
    experience: str,
    skills: str,
    job_title: str,
    job_description: str,
    style: str,
) -> str:
    return f"""Please write a cover letter in the {style.upper()} style.

STYLE INSTRUCTION: {STYLE_INSTRUCTIONS[style]}

CANDIDATE INFORMATION:
Name: {name}
Email: {email}
Phone: {phone}

WORK EXPERIENCE:
{experience}

SKILLS:
{skills}

TARGET JOB:
Job Title: {job_title}

Job Description:
{job_description}

Write the complete cover letter in 3-4 paragraphs. Output the letter only — no preamble."""


def generate_variants(
    base_inputs: Dict[str, str],
    num_variants: int = 3,
    client: anthropic.Anthropic | None = None,
) -> CoverLetterVariantsResult:
    """Produce N cover letter variants with different styles."""
    cli = client or anthropic.Anthropic()
    num_variants = max(1, min(num_variants, len(_STYLE_ORDER)))
    styles = _STYLE_ORDER[:num_variants]

    variants: List[CoverLetterVariant] = []
    for style in styles:
        user_content = _build_user_content(style=style, **base_inputs)
        t0 = time.perf_counter()
        try:
            resp = cli.messages.create(
                model=settings.MODEL,
                max_tokens=2048,
                system=[
                    {
                        "type": "text",
                        "text": COVER_LETTER_SYSTEM_PROMPT,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": user_content}],
            )
        except anthropic.APIError as exc:
            raise ResumeGenerationError(f"Claude API error: {exc}") from exc

        duration_ms = (time.perf_counter() - t0) * 1000
        log_claude_call(
            logger,
            "cover_letter_variant",
            settings.MODEL,
            resp.usage,
            duration_ms,
            style=style,
        )

        text = resp.content[0].text if resp.content else ""
        variants.append(CoverLetterVariant(style=style, content=text))

    return CoverLetterVariantsResult(variants=variants)
