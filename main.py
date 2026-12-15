"""
Resume + Cover Letter Generator — FastAPI Backend (enterprise edition).

Original endpoints (/generate-resume, /generate-cover-letter) remain compatible.
New endpoints add skill matching, job analysis, ATS scoring, interview prep,
cover letter variants, PDF export, history, templates, and health.
"""

from __future__ import annotations

import io
import os
import time
from datetime import UTC, datetime
from urllib.parse import quote

import anthropic
from fastapi import FastAPI, HTTPException, Path, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.templating import Jinja2Templates

from ats_scorer import score_ats
from config import settings
from cover_letter_variants import generate_variants
from exceptions import (
    register_exception_handlers,
)
from interview_prep import generate_interview_prep
from job_analyzer import analyze_job
from logger import get_logger, log_claude_call, log_request
from models import (
    ATSScoreRequest,
    ATSScoreResult,
    CoverLetterVariantsRequest,
    CoverLetterVariantsResult,
    GenerateRequest,
    HealthStatus,
    InterviewPrepRequest,
    InterviewPrepResult,
    JobAnalysisRequest,
    JobAnalysisResult,
    SkillMatchRequest,
    SkillMatchResult,
    TemplateInfo,
)
from pdf_export import render_resume_pdf
from prompts import (
    COVER_LETTER_SYSTEM_PROMPT,
    RESUME_SYSTEM_PROMPT,
    get_cover_letter_messages,
    get_resume_messages,
)
from rate_limiter import RateLimitMiddleware
from skill_matcher import match_skills
from storage import (
    db_health,
    delete_record,
    get_record,
    init_db,
    list_history,
    save_cover_letter,
    save_interview_prep,
    save_job_analysis,
    save_resume,
    save_skill_match,
)
from templates_library import get_template, list_templates

logger = get_logger("resume_generator")

app = FastAPI(
    title="Resume & Cover Letter Generator",
    version=settings.APP_VERSION,
    description="AI-powered resume, cover letter, ATS scoring, interview prep and more.",
)

templates = Jinja2Templates(directory="templates")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limit
app.add_middleware(RateLimitMiddleware)

# Exception handlers
register_exception_handlers(app)


# ─────────────────────────────────────────────────────────────────────────────
# Startup: ensure DB
# ─────────────────────────────────────────────────────────────────────────────
@app.on_event("startup")
def _on_startup() -> None:
    init_db()
    logger.info(
        "app started",
        extra={
            "event": "startup",
            "version": settings.APP_VERSION,
            "model": settings.MODEL,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Request logging middleware
# ─────────────────────────────────────────────────────────────────────────────
@app.middleware("http")
async def access_log_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - t0) * 1000
    client_ip = request.client.host if request.client else None
    log_request(
        logger,
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        client_ip=client_ip,
    )
    return response


# ─────────────────────────────────────────────────────────────────────────────
# Anthropic client (lazily so missing API key doesn't crash boot)
# ─────────────────────────────────────────────────────────────────────────────
_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        if settings.ANTHROPIC_API_KEY:
            os.environ.setdefault("ANTHROPIC_API_KEY", settings.ANTHROPIC_API_KEY)
        _client = anthropic.Anthropic()
    return _client


def _cache_info(usage) -> dict:
    return {
        "cache_creation_tokens": getattr(usage, "cache_creation_input_tokens", 0) or 0,
        "cache_read_tokens": getattr(usage, "cache_read_input_tokens", 0) or 0,
        "input_tokens": getattr(usage, "input_tokens", 0) or 0,
        "output_tokens": getattr(usage, "output_tokens", 0) or 0,
    }


def _handle_anthropic_error(exc: Exception) -> HTTPException:
    if isinstance(exc, anthropic.AuthenticationError):
        return HTTPException(status_code=401, detail="Invalid Anthropic API key.")
    if isinstance(exc, anthropic.RateLimitError):
        return HTTPException(status_code=429, detail="Rate limit reached. Try again shortly.")
    if isinstance(exc, anthropic.APIStatusError):
        return HTTPException(status_code=exc.status_code, detail=f"API error: {exc.message}")
    return HTTPException(status_code=500, detail=f"Unexpected error: {exc}")


# ─────────────────────────────────────────────────────────────────────────────
# UI
# ─────────────────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


# ─────────────────────────────────────────────────────────────────────────────
# Resume + cover letter (existing, extended with templates + persistence)
# ─────────────────────────────────────────────────────────────────────────────
@app.post("/generate-resume")
async def generate_resume(payload: GenerateRequest):
    try:
        messages = get_resume_messages(
            name=payload.name,
            email=payload.email,
            phone=payload.phone,
            experience=payload.experience,
            skills=payload.skills,
            job_title=payload.job_title,
            job_description=payload.job_description,
        )

        # Stack template-style fragment as a separately cached system block when present
        system_blocks = [
            {
                "type": "text",
                "text": RESUME_SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ]
        template_text = get_template(payload.template) if payload.template else ""
        if template_text:
            system_blocks.append(
                {
                    "type": "text",
                    "text": template_text,
                    "cache_control": {"type": "ephemeral"},
                }
            )

        t0 = time.perf_counter()
        response = _get_client().messages.create(
            model=settings.MODEL,
            max_tokens=settings.MAX_TOKENS,
            system=system_blocks,
            messages=messages,
        )
        duration_ms = (time.perf_counter() - t0) * 1000
        log_claude_call(logger, "generate_resume", settings.MODEL, response.usage, duration_ms)

        resume_text = response.content[0].text
        cache_info = _cache_info(response.usage)

        record_id = save_resume(
            name=payload.name,
            job_title=payload.job_title,
            content=resume_text,
            template=payload.template,
            input_tokens=cache_info["input_tokens"],
            output_tokens=cache_info["output_tokens"],
        )

        return JSONResponse(
            {
                "success": True,
                "content": resume_text,
                "cache_info": cache_info,
                "record_id": record_id,
            }
        )

    except HTTPException:
        raise
    except anthropic.APIError as exc:
        raise _handle_anthropic_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {exc}") from exc


@app.post("/generate-cover-letter")
async def generate_cover_letter(payload: GenerateRequest):
    try:
        messages = get_cover_letter_messages(
            name=payload.name,
            email=payload.email,
            phone=payload.phone,
            experience=payload.experience,
            skills=payload.skills,
            job_title=payload.job_title,
            job_description=payload.job_description,
        )

        t0 = time.perf_counter()
        response = _get_client().messages.create(
            model=settings.MODEL,
            max_tokens=2048,
            system=[
                {
                    "type": "text",
                    "text": COVER_LETTER_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=messages,
        )
        duration_ms = (time.perf_counter() - t0) * 1000
        log_claude_call(logger, "generate_cover_letter", settings.MODEL, response.usage, duration_ms)

        cover_letter_text = response.content[0].text
        cache_info = _cache_info(response.usage)

        record_id = save_cover_letter(
            name=payload.name,
            job_title=payload.job_title,
            content=cover_letter_text,
            input_tokens=cache_info["input_tokens"],
            output_tokens=cache_info["output_tokens"],
        )

        return JSONResponse(
            {
                "success": True,
                "content": cover_letter_text,
                "cache_info": cache_info,
                "record_id": record_id,
            }
        )

    except HTTPException:
        raise
    except anthropic.APIError as exc:
        raise _handle_anthropic_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {exc}") from exc


# ─────────────────────────────────────────────────────────────────────────────
# Skill match
# ─────────────────────────────────────────────────────────────────────────────
@app.post("/skill-match", response_model=SkillMatchResult)
async def skill_match_endpoint(payload: SkillMatchRequest):
    result = match_skills(payload.candidate_skills, payload.job_description, client=_get_client())
    save_skill_match(payload.candidate_skills, payload.job_description, result.model_dump())
    return result


# ─────────────────────────────────────────────────────────────────────────────
# Job analysis
# ─────────────────────────────────────────────────────────────────────────────
@app.post("/job-analysis", response_model=JobAnalysisResult)
async def job_analysis_endpoint(payload: JobAnalysisRequest):
    result = analyze_job(payload.job_description, client=_get_client())
    save_job_analysis(payload.job_description, result.model_dump())
    return result


# ─────────────────────────────────────────────────────────────────────────────
# ATS score
# ─────────────────────────────────────────────────────────────────────────────
@app.post("/ats-score", response_model=ATSScoreResult)
async def ats_score_endpoint(payload: ATSScoreRequest):
    return score_ats(payload.resume_markdown, payload.job_description, client=_get_client())


# ─────────────────────────────────────────────────────────────────────────────
# Interview prep
# ─────────────────────────────────────────────────────────────────────────────
@app.post("/interview-prep", response_model=InterviewPrepResult)
async def interview_prep_endpoint(payload: InterviewPrepRequest):
    result = generate_interview_prep(payload.resume, payload.job_description, client=_get_client())
    save_interview_prep(job_title=None, result=result.model_dump())
    return result


# ─────────────────────────────────────────────────────────────────────────────
# Cover letter variants
# ─────────────────────────────────────────────────────────────────────────────
@app.post("/cover-letter/variants", response_model=CoverLetterVariantsResult)
async def cover_letter_variants_endpoint(payload: CoverLetterVariantsRequest):
    base_inputs = {
        "name": payload.name,
        "email": payload.email,
        "phone": payload.phone,
        "experience": payload.experience,
        "skills": payload.skills,
        "job_title": payload.job_title,
        "job_description": payload.job_description,
    }
    return generate_variants(
        base_inputs=base_inputs, num_variants=payload.num_variants, client=_get_client()
    )


# ─────────────────────────────────────────────────────────────────────────────
# PDF export
# ─────────────────────────────────────────────────────────────────────────────
class _PDFRequest(GenerateRequest):
    """Reuses GenerateRequest shape; markdown supplied via the `experience` field is NOT used here.

    Instead, we accept either:
      - resume_markdown directly via JSON body
      - or a stored record id via query param
    """


@app.post("/export-pdf")
async def export_pdf_endpoint(request: Request):
    body = await request.json()
    markdown = body.get("resume_markdown") or body.get("content")
    record_id = body.get("record_id")

    if not markdown and record_id:
        rec = get_record("resume", int(record_id))
        if not rec:
            raise HTTPException(status_code=404, detail="Resume record not found")
        markdown = rec.get("content")

    if not markdown:
        raise HTTPException(status_code=400, detail="Provide 'resume_markdown' or 'record_id'.")

    filename_hint = body.get("filename") or "resume.pdf"
    if not filename_hint.lower().endswith(".pdf"):
        filename_hint += ".pdf"

    with io.BytesIO() as output:
        render_resume_pdf(markdown, output)
        filename = quote(filename_hint, safe="")
        return Response(
            output.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
        )


# ─────────────────────────────────────────────────────────────────────────────
# History
# ─────────────────────────────────────────────────────────────────────────────
@app.get("/history")
async def history_list(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return {"items": list_history(limit=limit, offset=offset)}


@app.get("/history/{record_type}/{record_id}")
async def history_get(record_type: str, record_id: int = Path(..., ge=1)):
    rec = get_record(record_type, record_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Not found")
    return rec


@app.delete("/history/{record_type}/{record_id}")
async def history_delete(record_type: str, record_id: int = Path(..., ge=1)):
    ok = delete_record(record_type, record_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"success": True, "deleted": {"type": record_type, "id": record_id}}


# ─────────────────────────────────────────────────────────────────────────────
# Templates
# ─────────────────────────────────────────────────────────────────────────────
@app.get("/templates", response_model=list[TemplateInfo])
async def templates_list():
    return list_templates()


# ─────────────────────────────────────────────────────────────────────────────
# Health
# ─────────────────────────────────────────────────────────────────────────────
@app.get("/health", response_model=HealthStatus)
async def health():
    return HealthStatus(
        status="ok",
        version=settings.APP_VERSION,
        db_ok=db_health(),
        claude_configured=bool(settings.ANTHROPIC_API_KEY or os.environ.get("ANTHROPIC_API_KEY")),
        timestamp=datetime.now(UTC),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
