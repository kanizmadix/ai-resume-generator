"""
Structured JSON logging for the resume generator.

- JSONFormatter emits one JSON object per log record.
- get_logger(name) returns a configured logger.
- log_request / log_claude_call are helpers used across endpoints.
"""

from __future__ import annotations

import json
import logging
import sys
import time
from typing import Any, Dict, Optional

from config import settings


# Rough USD pricing per 1M tokens for cost estimation. These are heuristics
# only; pricing varies by model and tier. Update as needed.
PRICING_PER_MTOK = {
    "input": 3.00,
    "output": 15.00,
    "cache_write": 3.75,
    "cache_read": 0.30,
}


class JSONFormatter(logging.Formatter):
    """Format log records as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Attach any extra structured fields
        for key, value in record.__dict__.items():
            if key in (
                "args", "asctime", "created", "exc_info", "exc_text", "filename",
                "funcName", "levelname", "levelno", "lineno", "module", "msecs",
                "message", "msg", "name", "pathname", "process", "processName",
                "relativeCreated", "stack_info", "thread", "threadName",
                "taskName",
            ):
                continue
            try:
                json.dumps(value)
                payload[key] = value
            except (TypeError, ValueError):
                payload[key] = repr(value)

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False)


_configured = False


def _configure_root() -> None:
    global _configured
    if _configured:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, settings.LOG_LEVEL, logging.INFO))
    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger by name."""
    _configure_root()
    return logging.getLogger(name)


def estimate_cost_usd(
    input_tokens: int = 0,
    output_tokens: int = 0,
    cache_creation_tokens: int = 0,
    cache_read_tokens: int = 0,
) -> float:
    """Estimate USD cost given token counts. Heuristic only."""
    cost = (
        input_tokens * PRICING_PER_MTOK["input"]
        + output_tokens * PRICING_PER_MTOK["output"]
        + cache_creation_tokens * PRICING_PER_MTOK["cache_write"]
        + cache_read_tokens * PRICING_PER_MTOK["cache_read"]
    ) / 1_000_000
    return round(cost, 6)


def log_request(
    logger: logging.Logger,
    method: str,
    path: str,
    status: int,
    duration_ms: float,
    client_ip: Optional[str] = None,
    **extra: Any,
) -> None:
    """Emit a structured access-log record."""
    logger.info(
        f"{method} {path} -> {status}",
        extra={
            "event": "http_request",
            "method": method,
            "path": path,
            "status": status,
            "duration_ms": round(duration_ms, 2),
            "client_ip": client_ip,
            **extra,
        },
    )


def log_claude_call(
    logger: logging.Logger,
    endpoint: str,
    model: str,
    usage: Any,
    duration_ms: float,
    **extra: Any,
) -> None:
    """Emit a structured Claude API usage record."""
    input_tokens = getattr(usage, "input_tokens", 0) or 0
    output_tokens = getattr(usage, "output_tokens", 0) or 0
    cache_creation = getattr(usage, "cache_creation_input_tokens", 0) or 0
    cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0

    cost = estimate_cost_usd(input_tokens, output_tokens, cache_creation, cache_read)

    logger.info(
        f"claude call {endpoint} model={model}",
        extra={
            "event": "claude_call",
            "endpoint": endpoint,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cache_creation_tokens": cache_creation,
            "cache_read_tokens": cache_read,
            "duration_ms": round(duration_ms, 2),
            "estimated_cost_usd": cost,
            **extra,
        },
    )
