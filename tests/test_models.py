"""Tests for Pydantic v2 model validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from models import (
    ATSCriterion,
    ATSScoreResult,
    GenerateRequest,
    InterviewPrepResult,
    JobAnalysisResult,
    SkillMatchResult,
    TemplateInfo,
)


def test_generate_request_valid():
    req = GenerateRequest(
        name="Jane",
        email="jane@example.com",
        phone="555",
        experience="10y",
        skills="Python",
        job_title="Eng",
        job_description="JD",
    )
    assert req.template is None


def test_generate_request_missing_required():
    with pytest.raises(ValidationError):
        GenerateRequest(name="", email="a", phone="", experience="", skills="", job_title="", job_description="")


def test_skill_match_score_bounds():
    res = SkillMatchResult(coverage_score=75, matched_skills=["Python"])
    assert res.coverage_score == 75
    with pytest.raises(ValidationError):
        SkillMatchResult(coverage_score=120)


def test_ats_criterion_bounds():
    c = ATSCriterion(name="keyword_match", score=80, notes="ok")
    assert c.score == 80
    with pytest.raises(ValidationError):
        ATSCriterion(name="x", score=-1)


def test_ats_score_result_defaults():
    r = ATSScoreResult(overall_score=72)
    assert r.criteria == []
    assert r.fixes == []
    assert r.keyword_match_pct == 0


def test_interview_prep_result_defaults():
    r = InterviewPrepResult()
    assert r.likely_questions == []
    assert r.questions_to_ask == []


def test_job_analysis_result_defaults():
    r = JobAnalysisResult()
    assert r.must_have_skills == []
    assert r.seniority == ""


def test_template_info():
    t = TemplateInfo(name="modern", label="Modern", description="x")
    assert t.name == "modern"
