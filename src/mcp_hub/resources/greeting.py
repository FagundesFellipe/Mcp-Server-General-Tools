"""Um recurso simples retido da implementação inicial do servidor."""

from mcp.server import MCPServer


def register_greeting_resource(mcp: MCPServer) -> None:
    """Registra o recurso de saudação existente."""

    @mcp.resource("greeting://{name}")
    def greeting(name: str) -> str:
        return f"Hello {name}"
