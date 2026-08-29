"""Composition root for the MCP server."""

from mcp.server import MCPServer
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from mcp_hub.config import Settings
from mcp_hub.resources.greeting import register_greeting_resource
from mcp_hub.tools.arithmetic import register_sum_two_values_tool


def create_mcp_server(settings: Settings) -> MCPServer:
    """Construir o servidor MCP e registrar suas capacidades públicas."""
    mcp = MCPServer(
        name="General_Tools_MCP",
        version="1.0.0",
        description=(
            "MCP Server stateless HTTP para registro de tools que são usadas "
            "frequentemente em meus agentes. LangChain"
        ),
        log_level=settings.log_level,
    )

    @mcp.custom_route("/health", methods=["GET"], include_in_schema=False)
    async def health_check(request: Request) -> Response:
        return JSONResponse({"status": "ok"})

    register_sum_two_values_tool(mcp)
    register_greeting_resource(mcp)
    return mcp
