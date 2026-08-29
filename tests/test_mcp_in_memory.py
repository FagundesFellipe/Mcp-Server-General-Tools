"""Testes de protocolo que não abrem uma porta de rede."""

import asyncio

from mcp.client import Client

from mcp_hub.config import Settings
from mcp_hub.server import create_mcp_server


def test_in_memory_client_initializes_and_discovers_tools() -> None:
    """O cliente MCP em memória conclui a inicialização e lista o catálogo."""

    async def exercise_protocol() -> list[str]:
        async with Client(create_mcp_server(Settings()), mode="legacy") as client:
            tools = await client.list_tools()
            return [tool.name for tool in tools.tools]

    assert asyncio.run(exercise_protocol()) == ["sum_two_integers"]


def test_in_memory_client_calls_tool_without_network() -> None:
    """Uma chamada de ferramenta usa o protocolo MCP sem vincular uma porta HTTP."""

    async def call_sum() -> int:
        async with Client(create_mcp_server(Settings()), mode="legacy") as client:
            result = await client.call_tool(
                "sum_two_integers", {"value_one": 2, "value_two": 3}
            )
            return result.structured_content["result"]

    assert asyncio.run(call_sum()) == 5
