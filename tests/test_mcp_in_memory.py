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

    assert asyncio.run(exercise_protocol()) == ["consultar_fatura_por_id"]


def test_in_memory_client_calls_tool_without_network() -> None:
    """Uma chamada de ferramenta usa o protocolo MCP sem vincular uma porta HTTP."""

    async def call_invoice() -> str:
        async with Client(create_mcp_server(Settings()), mode="legacy") as client:
            result = await client.call_tool(
                "consultar_fatura_por_id", {"fatura_id": "FAT-2026-0001"}
            )
            assert result.structured_content is not None
            return result.structured_content["fatura_id"]

    assert asyncio.run(call_invoice()) == "FAT-2026-0001"
