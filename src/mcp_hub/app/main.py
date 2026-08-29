"""Ponto de entrada executável para o hub MCP."""

import structlog

from mcp_hub.config import get_settings
from mcp_hub.server import create_mcp_server

logger = structlog.get_logger()
settings = get_settings()
mcp = create_mcp_server(settings)


def run_server() -> None:
    """Execute o hub MCP usando o transporte configurado."""
    logger.info("mcp_server_started", transport=settings.transport_type)

    if settings.transport_type == "streamable-http":
        mcp.run(
            transport=settings.transport_type,
            host=settings.bind_host,
            port=settings.port,
        )
        return

    mcp.run(transport="stdio")


if __name__ == "__main__":
    run_server()
