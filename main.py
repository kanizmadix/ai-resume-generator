"""
Resume + Cover Letter Generator — FastAPI Backend
Uses Anthropic claude-sonnet-4-6 with prompt caching on system prompts.
"""

import os
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import anthropic

from prompts import (
    RESUME_SYSTEM_PROMPT,
    COVER_LETTER_SYSTEM_PROMPT,
    get_resume_messages,
    get_cover_letter_messages,
)

app = FastAPI(title="Resume & Cover Letter Generator", version="1.0.0")
templates = Jinja2Templates(directory="templates")

# Initialize Anthropic client — picks up ANTHROPIC_API_KEY automatically
client = anthropic.Anthropic()

MODEL = "claude-sonnet-4-6"


class GenerateRequest(BaseModel):
    name: str
    email: str
    phone: str
    experience: str
    skills: str
    job_title: str
    job_description: str


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/generate-resume")
async def generate_resume(payload: GenerateRequest):
    """
    Generate a tailored resume using Claude with prompt caching on the system prompt.
    The long system prompt is cached with cache_control for efficiency on repeated calls.
    """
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

        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            # Prompt caching: cache the long system prompt with cache_control
            system=[
                {
                    "type": "text",
                    "text": RESUME_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=messages,
        )

        resume_text = response.content[0].text

        # Log cache usage for observability
        usage = response.usage
        cache_info = {
            "cache_creation_tokens": getattr(usage, "cache_creation_input_tokens", 0),
            "cache_read_tokens": getattr(usage, "cache_read_input_tokens", 0),
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
        }

        return JSONResponse({
            "success": True,
            "content": resume_text,
            "cache_info": cache_info,
        })

    except anthropic.AuthenticationError:
        raise HTTPException(status_code=401, detail="Invalid Anthropic API key. Please set ANTHROPIC_API_KEY environment variable.")
    except anthropic.RateLimitError:
        raise HTTPException(status_code=429, detail="Rate limit reached. Please wait a moment and try again.")
    except anthropic.APIStatusError as e:
        raise HTTPException(status_code=e.status_code, detail=f"API error: {e.message}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


@app.post("/generate-cover-letter")
async def generate_cover_letter(payload: GenerateRequest):
    """
    Generate a tailored cover letter using Claude with prompt caching on the system prompt.
    The long system prompt is cached with cache_control for efficiency on repeated calls.
    """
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

        response = client.messages.create(
            model=MODEL,
            max_tokens=2048,
            # Prompt caching: cache the long system prompt with cache_control
            system=[
                {
                    "type": "text",
                    "text": COVER_LETTER_SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=messages,
        )

        cover_letter_text = response.content[0].text

        # Log cache usage for observability
        usage = response.usage
        cache_info = {
            "cache_creation_tokens": getattr(usage, "cache_creation_input_tokens", 0),
            "cache_read_tokens": getattr(usage, "cache_read_input_tokens", 0),
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
        }

        return JSONResponse({
            "success": True,
            "content": cover_letter_text,
            "cache_info": cache_info,
        })

    except anthropic.AuthenticationError:
        raise HTTPException(status_code=401, detail="Invalid Anthropic API key. Please set ANTHROPIC_API_KEY environment variable.")
    except anthropic.RateLimitError:
        raise HTTPException(status_code=429, detail="Rate limit reached. Please wait a moment and try again.")
    except anthropic.APIStatusError as e:
        raise HTTPException(status_code=e.status_code, detail=f"API error: {e.message}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
