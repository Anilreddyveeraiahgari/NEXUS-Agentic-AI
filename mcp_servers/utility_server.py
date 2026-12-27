import math
import statistics
from datetime import datetime, timezone
from typing import Literal

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("nexus-utility-server")


@mcp.tool()
def calculate(
    a: float,
    b: float,
    operation: Literal[
        "add",
        "subtract",
        "multiply",
        "divide",
    ],
) -> float:
    """Perform a basic arithmetic calculation."""

    if not math.isfinite(a) or not math.isfinite(b):
        raise ValueError("Inputs must be finite numbers")

    if operation == "add":
        result = a + b
    elif operation == "subtract":
        result = a - b
    elif operation == "multiply":
        result = a * b
    elif operation == "divide":
        if b == 0:
            raise ValueError("Cannot divide by zero")
        result = a / b
    else:
        raise ValueError("Unsupported operation")

    if not math.isfinite(result):
        raise ValueError("Result is outside supported range")

    return result


@mcp.tool()
def current_datetime() -> str:
    """Return the current date and time in UTC."""
    return datetime.now(timezone.utc).isoformat()


@mcp.tool()
def analyze_numbers(numbers: list[float]) -> dict:
    """Calculate descriptive statistics for numeric data."""

    if not numbers:
        raise ValueError("Provide at least one number")

    if len(numbers) > 10000:
        raise ValueError("Maximum 10000 numbers allowed")

    if not all(math.isfinite(n) for n in numbers):
        raise ValueError("All numbers must be finite")

    return {
        "count": len(numbers),
        "sum": sum(numbers),
        "mean": statistics.mean(numbers),
        "median": statistics.median(numbers),
        "minimum": min(numbers),
        "maximum": max(numbers),
        "standard_deviation": statistics.pstdev(numbers),
    }



if __package__:
    from .web_search_tool import web_search
else:
    from web_search_tool import web_search

mcp.tool()(web_search)



if __package__:
    from .weather_tool import get_weather
else:
    from weather_tool import get_weather

mcp.tool()(get_weather)



if __package__:
    from .travel_tools import get_flight_info, search_hotels
else:
    from travel_tools import get_flight_info, search_hotels

mcp.tool()(get_flight_info)
mcp.tool()(search_hotels)



if __package__:
    from .travel_tools import plan_trip
else:
    from travel_tools import plan_trip

mcp.tool()(plan_trip)


if __name__ == "__main__":
    mcp.run(transport="stdio")
