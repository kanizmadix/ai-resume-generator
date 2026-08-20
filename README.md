# AI Resume + Cover Letter Generator

Generate a tailored, ATS-optimised resume and personalised cover letter from your details + a job description — powered by **Claude claude-sonnet-4-6** with prompt caching.

## Features
- ATS-optimised resume with strong action verbs and quantified achievements
- Personalised cover letter (3–4 paragraphs, no generic openers)
- Prompt caching on system prompts — ~90% cheaper on repeated calls
- Dark-themed two-tab UI (Resume + Cover Letter)
- Cache token stats displayed after every generation

## Project Structure
```
ai-resume-generator/
├── main.py              # FastAPI app — /generate-resume, /generate-cover-letter
├── prompts.py           # System prompts + message builders
├── requirements.txt     # fastapi, uvicorn, anthropic, python-multipart
└── templates/
    └── index.html       # Dark two-tab UI
```

## Setup & Run
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn main:app --reload --port 8000
# Open http://localhost:8000
```

## API
| Method | Endpoint | Body |
|--------|----------|------|
| GET | `/` | — |
| POST | `/generate-resume` | `{name, email, phone, experience, skills, job_title, job_description}` |
| POST | `/generate-cover-letter` | same as above |

## Tech Stack
- **Backend:** FastAPI + Python 3.11+
- **AI:** Anthropic Claude claude-sonnet-4-6 with prompt caching
- **Frontend:** Vanilla HTML/CSS/JS (dark theme, zero build step)

## Live Project Guide

Explore the architecture, implemented features, API surface, stack and verified local setup steps at **https://kanizmadix.github.io/ai-resume-generator/**.

The hosted page is a static project overview. To use the generator, clone this repository and run the FastAPI application with your own `ANTHROPIC_API_KEY`; no private key is embedded in the hosted page.