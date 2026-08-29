"""Testes de configuração da proteção de transporte exclusiva de produção."""

import pytest

from mcp_hub.config.settings import Settings
from mcp_hub.server.factory import _transport_security


def test_local_transport_does_not_require_host_or_origin_allowlists() -> None:
    """Clientes MCP locais fora do navegador mantêm o transporte sem restrições."""
    security = _transport_security(Settings())

    assert security.enable_dns_rebinding_protection is False
    assert security.allowed_hosts == []
    assert security.allowed_origins == []


def test_production_requires_explicit_host_allowlist() -> None:
    """Produção não pode iniciar com a proteção de DNS-rebinding não configurada."""
    with pytest.raises(ValueError, match="MCP_ALLOWED_HOSTS"):
        Settings(ENVIRONMENT="production")


def test_production_uses_explicit_hosts_without_browser_origins() -> None:
    """Um cliente de produção fora do navegador não precisa de lista de origens CORS."""
    settings = Settings(
        ENVIRONMENT="production",
        MCP_ALLOWED_HOSTS="mcp.example.com",
    )

    security = _transport_security(settings)

    assert security.enable_dns_rebinding_protection is True
    assert security.allowed_hosts == ["mcp.example.com"]
    assert security.allowed_origins == []
