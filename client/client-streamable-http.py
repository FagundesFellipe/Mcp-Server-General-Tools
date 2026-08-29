import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from mcp_hub.config import get_settings


async def main() -> None:
    server_url = str(get_settings().server_url)

    async with streamable_http_client(server_url) as (read_stream, write_stream):

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            available_tools = await session.list_tools()

            print("Tools disponíveis:")
            for tool in available_tools.tools:
                print(f"- {tool.name}: {tool.description}")

            result = await session.call_tool(
                "sum_two_integers",
                arguments={
                    "value_one": 2,
                    "value_two": 3,
                },
            )

            print(f"Resultado: {result.content[0].text}")


if __name__ == "__main__":
    asyncio.run(main())
