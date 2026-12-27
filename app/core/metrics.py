from prometheus_client import Counter, Histogram


REQUEST_COUNT = Counter(
    "nexus_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_DURATION = Histogram(
    "nexus_http_request_duration_seconds",
    "HTTP request execution duration",
    ["method", "endpoint"],
)

CHAT_COUNT = Counter(
    "nexus_chat_requests_total",
    "Total chat requests",
    ["status"],
)

TOOL_CALL_COUNT = Counter(
    "nexus_tool_calls_total",
    "MCP tool invocation attempts",
)
