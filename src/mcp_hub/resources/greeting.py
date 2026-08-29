"""Um recurso simples retido da implementação inicial do servidor."""

from mcp.server import MCPServer


def register_greeting_resource(mcp: MCPServer) -> None:
    """Register the existing greeting resource."""

    @mcp.resource("greeting://{name}")
    def greeting(name: str) -> str:
        return f"Hello {name}"
