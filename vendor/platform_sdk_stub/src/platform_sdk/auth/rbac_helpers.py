"""Minimal RBAC dependency factory."""

from typing import Any, Optional


def create_dynamic_permission_dependency(
    auth_config: Any,
    auth_engine: Any,
    database: Optional[Any] = None,
):
    """
    Returns a FastAPI dependency that no-ops (sufficient when USE_AUTH_DATABASE=false
    and /agent/run does not attach RBAC Depends).
    """

    async def _noop_rbac() -> None:
        return None

    return _noop_rbac


__all__ = ["create_dynamic_permission_dependency"]
