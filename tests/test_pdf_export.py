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


def test_pdf_route_returns_attachment_without_a_tempfile(monkeypatch):
    from fastapi.testclient import TestClient

    import main

    def render(markdown, output):
        assert markdown == "# Sample résumé"
        output.write(b"%PDF-1.4")

    monkeypatch.setattr(main, "render_resume_pdf", render)
    response = TestClient(main.app).post(
        "/export-pdf", json={"resume_markdown": "# Sample résumé", "filename": "Résumé"}
    )
    assert response.status_code == 200
    assert response.content == b"%PDF-1.4"
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == "attachment; filename*=UTF-8''R%C3%A9sum%C3%A9.pdf"
