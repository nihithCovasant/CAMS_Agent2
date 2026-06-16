"""Minimal auth types for local development."""

from enum import Enum
from typing import Any, Optional

from dataclasses import dataclass


class OAuthMode(str, Enum):
    STANDALONE = "standalone"


class JWTAlgorithm(str, Enum):
    HS256 = "HS256"


@dataclass
class OAuthConfig:
    mode: OAuthMode
    jwt_algorithm: JWTAlgorithm
    jwt_signing_key: Optional[str]
    jwt_issuer: str
    jwt_audience: str


class AuthDatabase:
    """RBAC DB — stub no-ops when URL is missing or for local dev."""

    def __init__(self, connection_url: Optional[str], config: OAuthConfig):
        self._url = connection_url
        self._config = config

    async def initialize(self) -> None:
        if not self._url:
            return
        # Stub: real package would connect to PostgreSQL
        return


class AuthorizationEngine:
    def __init__(self, auth_db: AuthDatabase):
        self._db = auth_db


__all__ = [
    "OAuthConfig",
    "OAuthMode",
    "JWTAlgorithm",
    "AuthDatabase",
    "AuthorizationEngine",
]
