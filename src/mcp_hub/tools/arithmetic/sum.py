"""Registration of the initial arithmetic demonstration tool."""

from mcp.server import MCPServer


def register_sum_two_values_tool(mcp: MCPServer) -> None:
    """Register the existing sum tool with its current public contract."""

    @mcp.tool(name="sum_two_integers", structured_output=True)
    def sum_two_integers(value_one: int, value_two: int) -> int:
        return value_one + value_two
