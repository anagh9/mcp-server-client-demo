import asyncio
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    async with streamablehttp_client("http://localhost:8000/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Available tools:", [t.name for t in tools.tools])

            result = await session.call_tool("add", {"a": 10, "b": 20})
            print("Addition result:", result.structuredContent['result'])

            result = await session.call_tool("weather", {"city": "Delhi"})
            print("Weather:", result.content[0].text)

asyncio.run(main())
