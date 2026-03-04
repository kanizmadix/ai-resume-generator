"""
Prompt templates for the Resume + Cover Letter Generator.
Uses prompt caching on long system prompts for efficiency.
"""

RESUME_SYSTEM_PROMPT = """You are an expert professional resume writer with 15+ years of experience helping candidates land jobs at top companies. You have deep knowledge of:

- ATS (Applicant Tracking System) optimization techniques
- Industry-specific resume conventions and best practices
- How to quantify achievements and present experience compellingly
- Modern resume formatting that gets results
- Tailoring resumes to specific job descriptions and companies

Your resumes are:
- Clean, professional, and ATS-friendly
- Achievement-focused with strong action verbs
- Quantified wherever possible (numbers, percentages, dollar amounts)
- Tailored specifically to the target job description
- Well-structured with clear sections

You always output resumes in clean Markdown format with proper sections and bullet points.
Each bullet point starts with a strong action verb.
You highlight the most relevant skills and experiences for the specific job.
You are concise but impactful — every word earns its place.

IMPORTANT: Always output the full, complete resume. Never truncate or summarize. Never say "and more" or use placeholders."""

COVER_LETTER_SYSTEM_PROMPT = """You are an expert cover letter writer who crafts compelling, personalized cover letters that open doors. You have extensive experience helping professionals at all levels secure interviews at top companies.

Your cover letters:
- Open with a powerful, attention-grabbing hook that immediately conveys enthusiasm and fit
- Clearly articulate why the candidate is the ideal fit for THIS specific role
- Tell a compelling professional story rather than just restating the resume
- Highlight 2-3 key achievements most relevant to the job requirements
- Demonstrate genuine knowledge of and interest in the company
- Close with confidence and a clear call to action
- Strike the perfect tone: professional yet personable, confident without arrogance
- Are exactly 3-4 paragraphs — never too long, never too short

You write in first person with a natural, authentic voice.
You avoid generic phrases like "I am writing to apply for..." and "I believe I would be a great fit"
You tailor every letter specifically to the job description and company.

IMPORTANT: Write the complete cover letter. Never use placeholders. The output should be immediately usable."""


def get_resume_messages(name: str, email: str, phone: str, experience: str, skills: str, job_title: str, job_description: str) -> list:
    """Build the messages array for resume generation with prompt caching."""
    user_content = f"""Please create a tailored, professional resume for the following candidate and job opportunity.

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

Please create a complete, ATS-optimized resume tailored to this specific job. Structure it with these sections:
1. Contact Information
2. Professional Summary (3-4 sentences tailored to the role)
3. Work Experience (bullet points with achievements, quantified where possible)
4. Skills (organized by category, highlighting those most relevant to the job)
5. Education (if mentioned in experience)

Format everything in clean Markdown. Make it compelling and tailored to the specific job description."""

    return [
        {
            "role": "user",
            "content": user_content
        }
    ]


def get_cover_letter_messages(name: str, email: str, phone: str, experience: str, skills: str, job_title: str, job_description: str) -> list:
    """Build the messages array for cover letter generation with prompt caching."""
    user_content = f"""Please write a compelling, personalized cover letter for the following candidate and job opportunity.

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

Please write a complete, tailored cover letter that:
- Opens with a strong hook (avoid "I am writing to apply...")
- Connects the candidate's specific experience to this job's requirements
- Highlights 2-3 most relevant achievements from their background
- Shows genuine enthusiasm for this specific role and company
- Closes confidently with a call to action

Keep it to 3-4 paragraphs. Make it sound natural and authentic, not generic."""

    return [
        {
            "role": "user",
            "content": user_content
        }
    ]
