"""Testes de integração locais do transporte Streamable HTTP."""

import asyncio

import anyio
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from mcp_hub.config import Settings
from mcp_hub.server import create_asgi_app


def test_streamable_http_initializes_and_lists_tools() -> None:
    """Um cliente HTTP local real alcança o endpoint MCP em /mcp."""

    async def exercise_transport() -> list[str]:
        app = create_asgi_app(Settings())
        config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error")
        socket = config.bind_socket()
        port = socket.getsockname()[1]
        server = uvicorn.Server(config)

        async with anyio.create_task_group() as task_group:
            task_group.start_soon(server.serve, [socket])
            while not server.started:
                await anyio.sleep(0.01)

            try:
                async with streamable_http_client(f"http://127.0.0.1:{port}/mcp") as (
                    read_stream,
                    write_stream,
                ):
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        tools = await session.list_tools()
                        return [tool.name for tool in tools.tools]
            finally:
                server.should_exit = True

    assert asyncio.run(exercise_transport()) == ["consultar_fatura_por_id"]
