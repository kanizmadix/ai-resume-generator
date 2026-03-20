"""
Resume style template library.

Each template is a system prompt that biases tone, structure, and emphasis.
Used in addition to the core RESUME_SYSTEM_PROMPT.
"""

from __future__ import annotations

from typing import Dict, List

from models import TemplateInfo


TEMPLATE_MODERN = """STYLE: MODERN
- Use a crisp, contemporary tone with active voice and direct claims.
- Lead each role with a one-line impact summary, then 3-5 metric-rich bullets.
- Group skills under tight categories (Languages, Frameworks, Cloud, Tools).
- Prefer present-tense for current role and past-tense elsewhere.
- Keep total length around one page for under 7 years of experience."""

TEMPLATE_CLASSIC = """STYLE: CLASSIC
- Use a traditional, conservative resume layout suitable for finance, law, or academia.
- Section order: Contact, Summary, Professional Experience, Education, Skills, Certifications.
- Full sentences are acceptable in the summary; bullets stay concise.
- Avoid emojis or unconventional formatting. Use formal language throughout.
- Prefer longer-form descriptions of role scope and responsibility."""

TEMPLATE_TECHNICAL = """STYLE: TECHNICAL
- Optimize for engineering / data / ML roles.
- Add a Technical Skills matrix near the top: Languages, Frameworks, Infra, Data, ML.
- Each work bullet should reference concrete technologies AND quantified outcomes.
- Include a Selected Projects section (3 items max) with stack + impact.
- Mention open-source contributions, papers, or patents when applicable."""

TEMPLATE_EXECUTIVE = """STYLE: EXECUTIVE
- Optimize for VP/Director/C-level candidates.
- Open with a 4-5 line Executive Summary highlighting scope, P&L, team size, transformation outcomes.
- Each role bullet should anchor on business impact (revenue, margin, headcount, market share).
- Include a Board / Advisory section if relevant.
- De-emphasize tactical work; emphasize strategy, leadership, and outcomes."""


_TEMPLATES: Dict[str, str] = {
    "modern": TEMPLATE_MODERN,
    "classic": TEMPLATE_CLASSIC,
    "technical": TEMPLATE_TECHNICAL,
    "executive": TEMPLATE_EXECUTIVE,
}


_TEMPLATE_META: List[TemplateInfo] = [
    TemplateInfo(
        name="modern",
        label="Modern",
        description="Crisp, metric-driven, one-page friendly. Great for tech and product roles.",
    ),
    TemplateInfo(
        name="classic",
        label="Classic",
        description="Conservative and formal. Best for finance, law, academia, government.",
    ),
    TemplateInfo(
        name="technical",
        label="Technical",
        description="Engineering-focused with skill matrix and selected projects.",
    ),
    TemplateInfo(
        name="executive",
        label="Executive",
        description="VP / C-level focus. Strategy, P&L, transformation outcomes.",
    ),
]


def get_template(name: str) -> str:
    """Return the additional system-prompt fragment for a template name."""
    if not name:
        return ""
    return _TEMPLATES.get(name.lower().strip(), "")


def list_templates() -> List[TemplateInfo]:
    """Return template metadata for the UI."""
    return list(_TEMPLATE_META)
