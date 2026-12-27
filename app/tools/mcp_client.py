import sys
import os
from dotenv import dotenv_values
from pathlib import Path

from langchain_mcp_adapters.client import (
    MultiServerMCPClient,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def create_mcp_client() -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            "utility": {
                "command": sys.executable,
                "args": [
                    str(
                        PROJECT_ROOT
                        / "mcp_servers"
                        / "utility_server.py"
                    )
                ],
                "transport": "stdio",
                "env": {
                    name: os.environ.get(
                        name,
                        dotenv_values(PROJECT_ROOT / ".env").get(name) or default,
                    )
                    for name, default in (
                        ("NEXUS_WEB_SEARCH_ENABLED", "false"),
                        ("NEXUS_WEATHER_ENABLED", "false"),
                        ("AVIATIONSTACK_API_KEY", ""),
                        ("TAVILY_API_KEY", ""),
                    )
                },
            }
        }
    )


async def get_mcp_tools():
    client = create_mcp_client()
    return await client.get_tools()
