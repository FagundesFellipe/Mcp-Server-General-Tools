"""Ponto de entrada executável para o hub MCP."""

import structlog
import uvicorn

from mcp_hub.config import get_settings
from mcp_hub.observability import configurar_logs_json
from mcp_hub.server import create_asgi_app, create_mcp_server

logger = structlog.get_logger()
settings = get_settings()
mcp = create_mcp_server(settings)
app = create_asgi_app(settings)


def run_server() -> None:
    """Execute o hub MCP usando o transporte configurado."""
    caminho_log = configurar_logs_json(settings.log_directory, settings.log_level)
    logger.info(
        "mcp_server_started",
        transport=settings.transport_type,
        log_file=str(caminho_log),
    )

    if settings.transport_type == "streamable-http":
        uvicorn.run(app, host=settings.bind_host, port=settings.port)
        return

    mcp.run(transport="stdio")


if __name__ == "__main__":
    run_server()
