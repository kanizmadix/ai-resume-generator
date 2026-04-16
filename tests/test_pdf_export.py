"""Tests for the markdown -> PDF exporter."""

from __future__ import annotations

import os

from pdf_export import render_resume_pdf


def test_render_resume_pdf_creates_nonempty_file(tmp_path, sample_resume_md):
    out = tmp_path / "resume.pdf"
    render_resume_pdf(sample_resume_md, str(out))
    assert out.exists()
    size = os.path.getsize(out)
    assert size > 1000, f"PDF too small: {size} bytes"
    with open(out, "rb") as fh:
        head = fh.read(5)
    assert head == b"%PDF-"


def test_render_handles_numbered_lists(tmp_path):
    md = "# Title\n\n## Section\n\n1. First\n2. Second\n3. Third\n"
    out = tmp_path / "n.pdf"
    render_resume_pdf(md, str(out))
    assert os.path.getsize(out) > 500
