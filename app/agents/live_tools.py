import json
import logging
import re

from urllib.parse import urlsplit

from langchain_core.messages import SystemMessage, HumanMessage

from app.services.llm import get_llm
from app.tools.mcp_client import get_mcp_tools


logger = logging.getLogger(__name__)

LIVE_TOOLS = (
    "get_weather",
    "get_flight_info",
    "search_hotels",
    "web_search",
)


def current_request(query):
    parts = re.split(
        r"\n+(?:Current request|Current query|Current user request):\s*",
        query,
    )
    return parts[-1].strip()


def requested_live_tool(query):
    request = current_request(query)

    named = [
        name for name in LIVE_TOOLS
        if re.search(
            rf"\b{re.escape(name)}\b",
            request,
            re.I,
        )
    ]

    if len(named) == 1:
        return named[0]

    if len(named) > 1:
        return None

    patterns = {
        "get_weather": (
            r"\b(?:weather|forecast|temperature)\s+"
            r"(?:in|for|at)\b"
            r"|\bcheck\b.{0,30}\bweather\b"
        ),
        "get_flight_info": (
            r"\bflight\s+[A-Z0-9]{2}\s?\d{1,4}\b"
            r"|\bflight status\b"
        ),
        "search_hotels": (
            r"\b(?:find|suggest|recommend|search for)\b"
            r".{0,40}\bhotels?\b"
        ),
        "web_search": (
            r"\b(?:search|browse)\s+(?:the\s+)?"
            r"(?:web|internet)\b"
            r"|\b(?:latest|recent)\b.{0,50}"
            r"\b(?:news|developments|research)\b"
        ),
    }

    matched = [
        name for name, pattern in patterns.items()
        if re.search(pattern, request, re.I)
    ]

    return matched[0] if len(matched) == 1 else None


def unpack_result(result):
    if hasattr(result, "content"):
        result = result.content

    if isinstance(result, dict):
        return result

    if isinstance(result, list):
        for block in result:
            if isinstance(block, dict):
                text = block.get("text")

                if text:
                    try:
                        value = json.loads(text)

                        if isinstance(value, dict):
                            return value

                    except ValueError:
                        continue

    if isinstance(result, str):
        try:
            value = json.loads(result)

            if isinstance(value, dict):
                return value

        except ValueError:
            pass

    return {
        "status": "unavailable",
        "reason": "Unexpected tool result format.",
    }


def safe_text(value):
    text = str(value if value is not None else "Not available")
    text = " ".join(text.split())

    return re.sub(
        r"([\\`*_\[\]!<>|#])",
        r"\\\1",
        text,
    )


def source_link(url):
    try:
        parsed = urlsplit(url)

        if (
            parsed.scheme in ("https", "http")
            and parsed.hostname
            and not parsed.username
            and not parsed.password
            and not re.search(r"[\s<>`]", url)
        ):
            return f"[View source](<{url}>)"

    except (ValueError, TypeError):
        pass

    return "Source link unavailable"


def format_live_result(tool_name, data):
    status = data.get("status")

    if status == "clarification_required":
        locations = data.get("locations", [])

        options = [
            ", ".join(
                safe_text(place.get(key))
                for key in ("city", "region", "country")
            )
            for place in locations
        ]

        if options:
            return (
                "Please confirm which location you mean:\n\n"
                + "\n".join(f"- {item}" for item in options)
            )

        return "Please provide the missing location or flight details."

    if status != "success":
        reason = data.get("reason") or status or "No results returned."

        return (
            f"**{safe_text(tool_name)} was executed, "
            f"but did not return usable data.**\n\n"
            f"{safe_text(reason)}"
        )

    if tool_name == "get_weather":
        location = data.get("location") or {}
        current = data.get("current") or {}
        units = data.get("current_units") or {}

        city = ", ".join(
            safe_text(location.get(key))
            for key in ("city", "region", "country")
        )

        lines = [
            f"## Weather in {city}",
            f"- Updated: {safe_text(current.get('time'))}",
            "",
        ]

        for label, field in [
            ("Temperature", "temperature_2m"),
            ("Feels like", "apparent_temperature"),
            ("Humidity", "relative_humidity_2m"),
            ("Wind speed", "wind_speed_10m"),
        ]:
            lines.append(
                f"- **{label}:** "
                f"{safe_text(current.get(field))} "
                f"{safe_text(units.get(field, ''))}"
            )

        forecast = data.get("forecast") or {}
        forecast_units = data.get("forecast_units") or {}

        lines += ["", "### Three-day forecast"]

        for date, high, low, rain in zip(
            forecast.get("time", []),
            forecast.get("temperature_2m_max", []),
            forecast.get("temperature_2m_min", []),
            forecast.get("precipitation_probability_max", []),
        ):
            unit = safe_text(
                forecast_units.get("temperature_2m_max", "")
            )

            lines.append(
                f"- **{safe_text(date)}:** "
                f"High {safe_text(high)} {unit}, "
                f"low {safe_text(low)} {unit}, "
                f"rain probability {safe_text(rain)}%"
            )

        lines += [
            "",
            "**Source:** Open-Meteo",
            source_link(data.get("source_url", "")),
        ]

        return "\n".join(lines)

    if tool_name == "get_flight_info":
        lines = ["## Flight information"]

        for flight in data.get("flights", []):
            lines.extend([
                "",
                f"### {safe_text(flight.get('flight_number'))}",
                f"- Airline: {safe_text(flight.get('airline'))}",
                f"- Status: {safe_text(flight.get('status'))}",
                f"- Departure: {safe_text(flight.get('departure_airport'))}",
                f"- Scheduled: {safe_text(flight.get('departure_scheduled'))}",
                f"- Arrival: {safe_text(flight.get('arrival_airport'))}",
                f"- Scheduled: {safe_text(flight.get('arrival_scheduled'))}",
                f"- Delay: {safe_text(flight.get('departure_delay_minutes'))} minutes",
            ])

        lines += [
            "",
            "**Source:** AviationStack",
            source_link(data.get("source_url", "")),
        ]

        return "\n".join(lines)

    lines = [
        "## Hotel discovery results"
        if tool_name == "search_hotels"
        else "## Live web research results"
    ]

    for index, source in enumerate(data.get("sources", []), 1):
        lines.extend([
            "",
            f"### {index}. {safe_text(source.get('title'))}",
            safe_text(source.get("snippet")),
            source_link(source.get("url", "")),
        ])

    if tool_name == "search_hotels":
        lines += [
            "",
            "Prices and availability must be verified with the hotel.",
        ]

    lines += ["", "**Search provider:** Tavily"]

    return "\n".join(lines)


async def execute_live_request(tool_name, query):
    calls = 0

    try:
        tools = await get_mcp_tools()

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        tool = tool_map.get(tool_name)

        if tool is None:
            return "The requested MCP tool is not registered.", 0

        model = get_llm().bind_tools(
            [tool],
            tool_choice=tool_name,
        )

        response = await model.ainvoke([
            SystemMessage(content=(
                "Generate arguments for the selected tool. "
                "Use only the current user request. "
                "Never invent private information. "
                "Do not answer from memory."
            )),
            HumanMessage(content=current_request(query)),
        ])

        tool_calls = response.tool_calls or []

        if (
            len(tool_calls) != 1
            or tool_calls[0].get("name") != tool_name
            or not isinstance(tool_calls[0].get("args"), dict)
        ):
            return (
                "Could not determine the tool arguments. "
                "Please specify your request more clearly.",
                0,
            )

        args = dict(tool_calls[0]["args"])

        if tool_name == "get_weather":
            args = preserve_weather_args(
                args,
                current_request(query),
            )

        calls = 1

        result = await tool.ainvoke(args)

        return format_live_result(
            tool_name,
            unpack_result(result),
        ), calls

    except Exception as error:
        logger.warning(
            "Live tool execution failed: %s",
            type(error).__name__,
        )

        return (
            "The live lookup failed. "
            "Check the provider connection, API key and quota.",
            calls,
        )




def preserve_weather_args(args, request):
    city = str(args.get("city", "")).strip()

    if city and "," not in city:

        pattern = (
            r"\b"
            + re.escape(city)
            + r"\s*,\s*([^,.;!?]+?)"
            + r"(?=\s+(?:with|in|using|for|and|today|tomorrow|now|please)\b|[,.;!?]|$)"
        )

        match = re.search(pattern, request, re.I)

        if match:
            qualifier = match.group(1).strip()

            if re.fullmatch(r"[\w .'-]{1,60}", qualifier):
                args["city"] = f"{city}, {qualifier}"

    if re.search(r"\bfahrenheit\b", request, re.I):
        args["unit"] = "fahrenheit"

    return args


# Combined travel planning routing

_original_single_tool_selector = requested_live_tool
_original_single_tool_formatter = format_live_result


def requested_live_tool(query):
    request = current_request(query)

    if re.search(r"\bplan_trip\b", request, re.I):
        return "plan_trip"

    existing = _original_single_tool_selector(query)

    if existing and re.search(
        rf"\b{re.escape(existing)}\b",
        request,
        re.I,
    ):
        return existing

    if re.search(
        r"\b(?:plan|create|prepare|build)\b"
        r".{0,75}\b(?:trip|itinerary|travel plan)\b",
        request,
        re.I,
    ):
        return "plan_trip"

    return existing


def format_live_result(tool_name, data):
    if tool_name != "plan_trip":
        return _original_single_tool_formatter(
            tool_name,
            data,
        )

    if not data.get("destination"):
        return (
            "Travel planning could not be completed. "
            + safe_text(data.get("reason", "Missing data"))
        )

    lines = [
        "## Travel Planning Brief",
        f"**Destination:** {safe_text(data['destination'])}",
        f"**Duration:** {safe_text(data.get('days'))} days",
    ]

    for title, key, tool in [
        ("Weather", "weather", "get_weather"),
        ("Hotels", "hotels", "search_hotels"),
        ("Flights", "flights", "get_flight_info"),
    ]:
        result = data.get(key) or {}

        if result.get("status") == "not_requested":
            continue

        lines.extend([
            "",
            f"## {title}",
            _original_single_tool_formatter(tool, result),
        ])

    lines.extend([
        "",
        "**Travel limitations:**",
        safe_text(data.get("notice", "")),
    ])

    return "\n".join(lines)
