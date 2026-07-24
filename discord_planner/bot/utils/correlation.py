from __future__ import annotations

from contextvars import ContextVar
from uuid import uuid4


correlation_id_var: ContextVar[str] = ContextVar(
    "correlation_id",
    default="-",
)


def new_correlation_id() -> str:
    value = uuid4().hex[:12]
    correlation_id_var.set(value)
    return value


def get_correlation_id() -> str:
    return correlation_id_var.get()
