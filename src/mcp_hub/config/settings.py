"""Configuração carregada de variáveis de ambiente e de arquivos .env opcionais."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, AnyHttpUrl, Field, model_validator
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
        default="http://127.0.0.1:8055/mcp",
        validate_default=True,
        validation_alias=AliasChoices("MCP_SERVER_URL"),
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
    log_directory: Path = Field(
        default=Path("logs"),
        validation_alias=AliasChoices("MCP_LOG_DIRECTORY"),
    )
    allowed_hosts_value: str = Field(
        default="",
        validation_alias=AliasChoices("MCP_ALLOWED_HOSTS"),
    )
    allowed_origins_value: str = Field(
        default="",
        validation_alias=AliasChoices("MCP_ALLOWED_ORIGINS"),
    )

    @model_validator(mode="after")
    def require_production_hosts(self) -> "Settings":
        """Rejeita a inicialização em produção sem uma allowlist explícita de Host."""
        if self.environment == "production" and not self.allowed_hosts:
            raise ValueError(
                "MCP_ALLOWED_HOSTS must define the public Host headers in production."
            )
        return self

    @property
    def allowed_hosts(self) -> list[str]:
        """Retorna a allowlist configurada para o cabeçalho Host."""
        return _parse_csv(self.allowed_hosts_value)

    @property
    def allowed_origins(self) -> list[str]:
        """Retorna as origens de navegador autorizadas a chamar o endpoint MCP."""
        return _parse_csv(self.allowed_origins_value)


def _parse_csv(value: str) -> list[str]:
    """Interpreta uma configuração separada por vírgulas, descartando valores vazios."""
    return [item.strip() for item in value.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    """Crie e cache a configuração validada em todo o processo."""
    return Settings()
