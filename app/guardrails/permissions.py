ALLOWED_TOOLS = frozenset({
    "calculate",
    "current_datetime",
    "analyze_numbers",
})


def is_tool_allowed(name: str) -> bool:
    return name in ALLOWED_TOOLS
