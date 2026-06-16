"""
Minimal local stub for cams-otel-lib (logging + no-op OTEL helpers).
Replace with the real package from your CAMS artifact registry for production.
"""

from __future__ import annotations

import asyncio
import functools
import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

_logger = logging.getLogger("cams_otel_lib")


class Logger:
    """Subset of CAMS Logger API used by this agent template."""

    @staticmethod
    def debug(msg: str, *args: Any, **kwargs: Any) -> None:
        _logger.debug(msg, *args, **kwargs)

    @staticmethod
    def info(msg: str, *args: Any, **kwargs: Any) -> None:
        _logger.info(msg, *args, **kwargs)

    @staticmethod
    def warning(msg: str, *args: Any, **kwargs: Any) -> None:
        _logger.warning(msg, *args, **kwargs)

    @staticmethod
    def error(msg: str, *args: Any, **kwargs: Any) -> None:
        _logger.error(msg, *args, **kwargs)


def otel_trace(fn: F) -> F:
    """No-op tracing decorator."""

    @functools.wraps(fn)
    def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        return fn(*args, **kwargs)

    @functools.wraps(fn)
    async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
        return await fn(*args, **kwargs)

    if asyncio.iscoroutinefunction(fn):
        return async_wrapper  # type: ignore[return-value]
    return sync_wrapper  # type: ignore[return-value]


@dataclass
class RequestContext:
    request_id: str
    tenant_name: str
    scope_name: str
    userid: str
    app_name: str
    agent_id: str
    session_id: str
    service_name: str


class Otel_Client:
    """Minimal stand-in for OTEL client used by middleware."""

    @staticmethod
    def initialize_otel_client(
        service_name: str = "",
        environment: str = "",
        agent_id: str = "",
        **kwargs: Any,
    ) -> "Otel_Client":
        return Otel_Client()


def set_request_context(ctx: RequestContext) -> Optional[object]:
    return object()


def reset_request_context(token: Optional[object]) -> None:
    return None


def set_observability_client(client: Otel_Client) -> Optional[object]:
    return object()


def reset_observability_client(token: Optional[object]) -> None:
    return None


__all__ = [
    "Logger",
    "Otel_Client",
    "otel_trace",
    "RequestContext",
    "set_request_context",
    "reset_request_context",
    "set_observability_client",
    "reset_observability_client",
]
