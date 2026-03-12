import asyncio

from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():

    async with streamablehttp_client("http://localhost:8000/mcp") as (read, write, _):

        async with ClientSession(read, write) as session:

            await session.initialize()

            tools = await session.list_tools()

            print("Available tools:", tools)

            result = await session.call_tool(
                "add",
                {"a": 10, "b": 20}
            )

            print("Addition result:", result)

            print("Checking Weather: ")

            weather_result = await session.call_tool(
                "weather",
                {"city": "delhi"}
            )

            print("Weather result:", weather_result)


asyncio.run(main())
