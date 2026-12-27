import asyncio

from app.tools.mcp_client import get_mcp_tools


async def main():
    tools = await get_mcp_tools()

    print("NEXUS MCP Integration Test")
    print("\nAvailable tools:")

    tool_map = {
        tool.name: tool for tool in tools
    }

    for tool in tools:
        print(f"- {tool.name}")

    print("\nCalculator:")
    result = await tool_map["calculate"].ainvoke({
        "a": 125,
        "b": 25,
        "operation": "multiply",
    })
    print(result)

    print("\nCurrent UTC date and time:")
    result = await tool_map[
        "current_datetime"
    ].ainvoke({})
    print(result)

    print("\nStatistical analysis:")
    result = await tool_map[
        "analyze_numbers"
    ].ainvoke({
        "numbers": [10, 20, 30, 40, 50]
    })
    print(result)

    print("\nMCP integration test completed.")


if __name__ == "__main__":
    asyncio.run(main())
