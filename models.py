"""
Pydantic v2 models for requests, responses and stored records.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ─────────────────────────────────────────────────────────────────────────────
# Core resume / cover-letter request
# ─────────────────────────────────────────────────────────────────────────────
class GenerateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: str = Field(..., min_length=3, max_length=200)
    phone: str = Field(default="", max_length=80)
    experience: str = Field(..., min_length=1)
    skills: str = Field(..., min_length=1)
    job_title: str = Field(..., min_length=1, max_length=300)
    job_description: str = Field(..., min_length=1)
    template: Optional[str] = Field(
        default=None,
        description="Optional template name (modern, classic, technical, executive).",
    )


class CacheInfo(BaseModel):
    cache_creation_tokens: int = 0
    cache_read_tokens: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


class GenerateResponse(BaseModel):
    success: bool = True
    content: str
    cache_info: CacheInfo
    record_id: Optional[int] = None


# ─────────────────────────────────────────────────────────────────────────────
# Records persisted to SQLite
# ─────────────────────────────────────────────────────────────────────────────
class _BaseRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    created_at: Optional[datetime] = None


class ResumeRecord(_BaseRecord):
    name: str
    job_title: str
    template: Optional[str] = None
    content: str
    input_tokens: int = 0
    output_tokens: int = 0


class CoverLetterRecord(_BaseRecord):
    name: str
    job_title: str
    variant: Optional[str] = None
    content: str
    input_tokens: int = 0
    output_tokens: int = 0


# ─────────────────────────────────────────────────────────────────────────────
# Skill matching
# ─────────────────────────────────────────────────────────────────────────────
class SkillMatchRequest(BaseModel):
    candidate_skills: str = Field(..., min_length=1)
    job_description: str = Field(..., min_length=1)


class SkillMatchResult(BaseModel):
    coverage_score: int = Field(..., ge=0, le=100)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    skills_to_highlight: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    summary: str = ""


# ─────────────────────────────────────────────────────────────────────────────
# Interview preparation
# ─────────────────────────────────────────────────────────────────────────────
class InterviewPrepRequest(BaseModel):
    resume: str = Field(..., min_length=1)
    job_description: str = Field(..., min_length=1)


class InterviewQuestion(BaseModel):
    question: str
    category: str  # behavioral / technical / situational
    answer_hint: str


class InterviewPrepResult(BaseModel):
    likely_questions: List[InterviewQuestion] = Field(default_factory=list)
    questions_to_ask: List[str] = Field(default_factory=list)


# ─────────────────────────────────────────────────────────────────────────────
# Job analysis
# ─────────────────────────────────────────────────────────────────────────────
class JobAnalysisRequest(BaseModel):
    job_description: str = Field(..., min_length=1)


class JobAnalysisResult(BaseModel):
    seniority: str = ""
    key_responsibilities: List[str] = Field(default_factory=list)
    must_have_skills: List[str] = Field(default_factory=list)
    nice_to_have_skills: List[str] = Field(default_factory=list)
    red_flags: List[str] = Field(default_factory=list)
    salary_band_estimate: str = ""
    cultural_signals: List[str] = Field(default_factory=list)


# ─────────────────────────────────────────────────────────────────────────────
# ATS scoring
# ─────────────────────────────────────────────────────────────────────────────
class ATSScoreRequest(BaseModel):
    resume_markdown: str = Field(..., min_length=1)
    job_description: str = Field(..., min_length=1)


class ATSCriterion(BaseModel):
    name: str
    score: int = Field(..., ge=0, le=100)
    notes: str = ""


class ATSScoreResult(BaseModel):
    overall_score: int = Field(..., ge=0, le=100)
    criteria: List[ATSCriterion] = Field(default_factory=list)
    keyword_match_pct: int = Field(default=0, ge=0, le=100)
    fixes: List[str] = Field(default_factory=list)


# ─────────────────────────────────────────────────────────────────────────────
# Cover letter variants
# ─────────────────────────────────────────────────────────────────────────────
class CoverLetterVariantsRequest(GenerateRequest):
    num_variants: int = Field(default=3, ge=1, le=5)


class CoverLetterVariant(BaseModel):
    style: str  # formal / conversational / enthusiastic
    content: str


class CoverLetterVariantsResult(BaseModel):
    variants: List[CoverLetterVariant] = Field(default_factory=list)


# ─────────────────────────────────────────────────────────────────────────────
# History / templates
# ─────────────────────────────────────────────────────────────────────────────
class HistoryItem(BaseModel):
    id: int
    type: str  # resume / cover_letter / skill_match / interview_prep / job_analysis
    name: Optional[str] = None
    job_title: Optional[str] = None
    snippet: str = ""
    created_at: datetime


class TemplateInfo(BaseModel):
    name: str
    label: str
    description: str


class HealthStatus(BaseModel):
    status: str = "ok"
    version: str
    db_ok: bool
    claude_configured: bool
    timestamp: datetime
