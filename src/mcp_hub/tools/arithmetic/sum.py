"""Registro da ferramenta inicial de demonstração aritmética."""

from mcp.server import MCPServer


def register_sum_two_values_tool(mcp: MCPServer) -> None:
    """Registra a ferramenta de soma existente com seu contrato público atual."""

    @mcp.tool(name="sum_two_integers", structured_output=True)
    def sum_two_integers(value_one: int, value_two: int) -> int:
        return value_one + value_two
