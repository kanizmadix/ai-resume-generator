"""Tests for SQLite storage CRUD using a per-test temp DB."""

from __future__ import annotations

import storage


def test_save_and_get_resume(temp_db_path):
    rid = storage.save_resume(
        name="Jane",
        job_title="Eng",
        content="# Resume",
        template="modern",
        input_tokens=10,
        output_tokens=20,
        db_path=temp_db_path,
    )
    assert rid > 0
    rec = storage.get_record("resume", rid, db_path=temp_db_path)
    assert rec is not None
    assert rec["name"] == "Jane"
    assert rec["template"] == "modern"


def test_save_cover_letter_and_history(temp_db_path):
    storage.save_resume(name="A", job_title="Dev", content="r", db_path=temp_db_path)
    storage.save_cover_letter(name="A", job_title="Dev", content="cl", db_path=temp_db_path)
    items = storage.list_history(limit=10, db_path=temp_db_path)
    types = {it["type"] for it in items}
    assert "resume" in types
    assert "cover_letter" in types


def test_delete_record(temp_db_path):
    rid = storage.save_resume(name="Z", job_title="T", content="x", db_path=temp_db_path)
    assert storage.delete_record("resume", rid, db_path=temp_db_path) is True
    assert storage.get_record("resume", rid, db_path=temp_db_path) is None
    assert storage.delete_record("resume", 9999, db_path=temp_db_path) is False


def test_search_by_keyword(temp_db_path):
    storage.save_resume(name="Q", job_title="Backend", content="loves Python and Kafka", db_path=temp_db_path)
    storage.save_resume(name="W", job_title="Frontend", content="loves React", db_path=temp_db_path)
    hits = storage.search_by_keyword("Python", db_path=temp_db_path)
    assert any("Python" in (h["snippet"] or "") for h in hits)


def test_skill_match_persisted(temp_db_path):
    sid = storage.save_skill_match("py", "jd", {"coverage_score": 80}, db_path=temp_db_path)
    rec = storage.get_record("skill_match", sid, db_path=temp_db_path)
    assert rec is not None
    assert rec["result"]["coverage_score"] == 80


def test_db_health(temp_db_path):
    storage.init_db(temp_db_path)
    assert storage.db_health(temp_db_path) is True
