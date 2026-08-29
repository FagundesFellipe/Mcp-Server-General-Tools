"""Configuração carregada de variáveis de ambiente e arquivos locais opcionais. env."""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

TransportType = Literal["stdio", "streamable-http"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
Environment = Literal["local", "test", "production"]


class Settings(BaseSettings):
    """Configuração de tempo de execução validada para o hub MCP."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Environment = Field(
        default="local",
        validation_alias=AliasChoices("MCP_ENVIRONMENT", "ENVIRONMENT"),
    )
    transport_type: TransportType = Field(
        default="streamable-http",
        validation_alias=AliasChoices("MCP_TRANSPORT_TYPE", "TRANSPORT_TYPE"),
    )
    server_url: AnyHttpUrl = Field(
        default="http://127.0.0.1:8055/mcp", validate_default=True
    )
    bind_host: str = Field(
        default="0.0.0.0",
        min_length=1,
        validation_alias=AliasChoices("MCP_BIND_HOST", "MCP_SERVER_BIND_HOST"),
    )
    port: int = Field(
        default=8055,
        ge=1,
        le=65535,
        validation_alias=AliasChoices("MCP_PORT", "MCP_SERVER_PORT"),
    )
    log_level: LogLevel = Field(
        default="INFO",
        validation_alias=AliasChoices("MCP_LOG_LEVEL", "LOG_LEVEL"),
    )


@lru_cache
def get_settings() -> Settings:
    """Crie e cache a configuração validada em todo o processo."""
    return Settings()
