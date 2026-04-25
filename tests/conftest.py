"""
Shared pytest fixtures.
"""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

# Ensure project root is on sys.path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture()
def temp_db_path(tmp_path) -> Iterator[str]:
    """A fresh sqlite file path per test."""
    db = tmp_path / "test.db"
    yield str(db)


@pytest.fixture()
def sample_resume_md() -> str:
    return (
        "# Jane Doe\n\n"
        "## Summary\n\n"
        "Senior engineer with 8+ years building distributed systems.\n\n"
        "## Experience\n\n"
        "### Acme Corp — Staff Engineer\n"
        "- Led migration from monolith to microservices, reducing p99 latency by **40%**.\n"
        "- Mentored 6 engineers; shipped *payment platform* processing $50M/yr.\n\n"
        "## Skills\n\n"
        "- Python, Go, PostgreSQL, Kubernetes\n"
        "- System Design, Leadership\n"
    )


@pytest.fixture()
def sample_jd() -> str:
    return (
        "We are hiring a Senior Backend Engineer with 5+ years of Python, "
        "experience designing microservices, deep PostgreSQL/Redis knowledge, "
        "and a track record of mentoring. Bonus: Kubernetes, Kafka."
    )


class _FakeUsage:
    def __init__(
        self,
        input_tokens: int = 100,
        output_tokens: int = 200,
        cache_creation_input_tokens: int = 0,
        cache_read_input_tokens: int = 0,
    ):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.cache_creation_input_tokens = cache_creation_input_tokens
        self.cache_read_input_tokens = cache_read_input_tokens


class _FakeContent:
    def __init__(self, text: str):
        self.text = text


class _FakeResponse:
    def __init__(self, text: str):
        self.content = [_FakeContent(text)]
        self.usage = _FakeUsage()


class _FakeMessages:
    def __init__(self, payload_text: str):
        self._payload = payload_text
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return _FakeResponse(self._payload)


class FakeAnthropic:
    """Drop-in fake Anthropic client returning a fixed payload string."""

    def __init__(self, payload_text: str):
        self.messages = _FakeMessages(payload_text)


@pytest.fixture()
def fake_anthropic_factory():
    def _factory(payload: str) -> FakeAnthropic:
        return FakeAnthropic(payload)

    return _factory
