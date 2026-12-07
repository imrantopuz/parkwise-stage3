"""Settings of the MCP server. It is a separate service with its own environment variables."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_TOKEN_LENGTH = 16


class McpServerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore",
                                      env_parse_none_str="")

    # Shared secret the API sends as "Authorization: Bearer <token>". Required: the server refuses to start without
    # a token of at least 16 characters.
    mcp_token: SecretStr | None = None
    mcp_ledger_path: Path = Path("state/reservations.txt")
    # Host headers accepted (protection against DNS rebinding); "name:*" allows any port.
    mcp_allowed_hosts: list[str] = Field(default=["localhost:*", "127.0.0.1:*", "mcp:*"])
    mcp_max_request_bytes: int = 64 * 1024
    mcp_max_failed_auth: int = 10  # per client address and minute; more -> 429
    log_level: str = "INFO"

    @field_validator("mcp_allowed_hosts", mode="before")
    @classmethod
    def _split(cls, v):
        return [h.strip() for h in v.split(",") if h.strip()] if isinstance(v, str) else v

    def require_token(self) -> str:
        token = self.mcp_token.get_secret_value() if self.mcp_token else ""
        if len(token) < MIN_TOKEN_LENGTH:
            raise RuntimeError(f"MCP_TOKEN must be set to a secret of at least {MIN_TOKEN_LENGTH} characters")
        return token


@lru_cache
def get_server_settings() -> McpServerSettings:
    return McpServerSettings()
