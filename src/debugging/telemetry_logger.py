"""
Structured Telemetry & Tracing Logger
--------------------------------------
Provides JSON-formatted telemetry logging with Trace ID, Span ID, step states,
latency counters, and schema failure capturing for agent workflows.
"""

import logging
import uuid
import time
import json
from typing import Dict, Any, Optional
import structlog

# Configure structlog for JSON formatting
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.processors.JSONRenderer()
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger("agent_telemetry")


class AgentTelemetryContext:
    def __init__(self, trace_id: Optional[str] = None):
        self.trace_id = trace_id or f"trace-{uuid.uuid4().hex[:12]}"
        self.step_history: list = []

    def start_span(self, step_name: str, span_id: Optional[str] = None) -> "AgentSpan":
        return AgentSpan(self, step_name, span_id or f"span-{uuid.uuid4().hex[:8]}")


class AgentSpan:
    def __init__(self, context: AgentTelemetryContext, step_name: str, span_id: str):
        self.context = context
        self.step_name = step_name
        self.span_id = span_id
        self.start_time = 0.0

    def __enter__(self):
        self.start_time = time.time()
        logger.info(
            "agent_step_start",
            trace_id=self.context.trace_id,
            span_id=self.span_id,
            step_name=self.step_name,
            status="STARTED"
        )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration_ms = round((time.time() - self.start_time) * 1000, 2)
        if exc_type:
            logger.error(
                "agent_step_failed",
                trace_id=self.context.trace_id,
                span_id=self.span_id,
                step_name=self.step_name,
                duration_ms=duration_ms,
                error_type=exc_type.__name__,
                error_message=str(exc_val),
                status="FAILED"
            )
        else:
            logger.info(
                "agent_step_success",
                trace_id=self.context.trace_id,
                span_id=self.span_id,
                step_name=self.step_name,
                duration_ms=duration_ms,
                status="SUCCESS"
            )

    def log_event(self, event_type: str, details: Dict[str, Any]):
        duration_ms = round((time.time() - self.start_time) * 1000, 2)
        logger.info(
            event_type,
            trace_id=self.context.trace_id,
            span_id=self.span_id,
            step_name=self.step_name,
            duration_ms=duration_ms,
            **details
        )
