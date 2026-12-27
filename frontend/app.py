from auth_ui import render_auth_controls
from guest_ui import render_guest_workspace
import streamlit as st
from landing_ui import render_request_input
import httpx
import api_client as api


st.set_page_config(
    page_title="NEXUS Agentic AI",
    page_icon="🤖",
    layout="wide",
)

st.markdown("""
<style>
[data-testid="stSidebar"] {
    background-color: #111827;
}
[data-testid="stMetric"] {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 18px;
}
[data-testid="stMetricValue"] {
    color: #14B8A6;
}
[data-testid="stChatMessage"] {
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)


current_user = render_auth_controls()

pass
pass


if current_user is None:
    render_guest_workspace()
    st.stop()

is_admin = current_user["role"] == "admin"


if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

demo_mode = (
    api.get_setting(
        "NEXUS_PUBLIC_DEMO", "false"
    ).lower() == "true"
)


def new_chat():
    st.session_state.conversation_id = None
    st.session_state.messages = []


def render_message(message):
    with st.chat_message(message["role"]):
        st.text(message["content"])

        metadata = message.get("metadata")

        if metadata:
            with st.expander("Agent execution details"):
                a, b, c = st.columns(3)

                a.metric(
                    "Agents",
                    len(metadata.get("agents", [])),
                )
                b.metric(
                    "MCP calls",
                    metadata.get("tool_calls", 0),
                )
                c.metric(
                    "Steps",
                    metadata.get("steps", 0),
                )

                st.write(
                    "Agents used:",
                    ", ".join(
                        metadata.get("agents", [])
                    ) or "None",
                )
                st.caption(
                    f"Run ID: {metadata.get('run_id')}"
                )


with st.sidebar:

    st.title("NEXUS AI")
    st.caption("Multi-Agent Orchestration")

    st.button(
        "＋ New conversation",
        on_click=new_chat,
        use_container_width=True,
    )

    st.divider()

    pages = ["AI Chat", "System Overview"]

    if is_admin and not demo_mode:
        pages.insert(1, "Human Approvals")

    page = st.radio("Workspace", pages)

    st.divider()

    if not demo_mode:

        st.subheader("Conversations")

        try:
            for item in api.conversations()[:30]:

                if st.button(
                    item["title"],
                    key=item["id"],
                    use_container_width=True,
                ):
                    messages = api.history(item["id"])
                    st.session_state.conversation_id = item["id"]
                    st.session_state.messages = messages
                    st.rerun()

        except httpx.HTTPError:
            st.warning("History unavailable")

    st.divider()
    st.subheader("System Health")

    try:
        health = api.health()

        if health.get("status") == "ready":
            st.success("System operational")
        else:
            st.warning("System not ready")

        for name, ready in health.get("checks", {}).items():
            st.caption(
                f"{'🟢' if ready else '🔴'} {name.title()}"
            )

    except httpx.HTTPError:
        st.error("Backend unavailable")

    st.divider()
    st.caption("Providers: Ollama / Groq")
    st.caption("LangGraph + MCP")
    st.caption("NEXUS v0.1.0")


pass

pass


if page == "AI Chat":

    a, b, c = st.columns(3)

    a.metric("Specialized Agents", 3)
    b.metric("MCP Tools", 8)
    c.metric("LLM Providers", 2)

    st.divider()

    if not st.session_state.messages:
        st.subheader("How can NEXUS help you?")
        st.write(
            "Research, calculations, statistical analysis "
            "and intelligent task planning."
        )

    for message in st.session_state.messages:
        render_message(message)

    prompt = render_request_input(st.session_state.get("messages", []), key_prefix="nexus_account", max_chars=8000)

    if prompt:

        user_message = {
            "role": "user",
            "content": prompt,
        }

        st.session_state.messages.append(user_message)
        render_message(user_message)

        with st.spinner("NEXUS agents are working..."):

            try:
                result = api.chat(
                    prompt,
                    st.session_state.conversation_id,
                )

                status = result.get("status")

                if status == "completed":

                    st.session_state.conversation_id = (
                        result["conversation_id"]
                    )

                    message = {
                        "role": "assistant",
                        "content": result["answer"],
                        "metadata": result,
                    }

                elif status == "blocked":

                    message = {
                        "role": "assistant",
                        "content": (
                            "Request blocked: "
                            + result.get("reason", "")
                        ),
                    }

                elif status == "approval_required":

                    message = {
                        "role": "assistant",
                        "content": (
                            "Human approval required.\n\n"
                            f"Reason: {result.get('reason')}\n"
                            f"Approval ID: {result.get('approval_id')}"
                        ),
                    }

                else:

                    message = {
                        "role": "assistant",
                        "content": "Unexpected backend response.",
                    }

                st.session_state.messages.append(message)
                render_message(message)

            except httpx.TimeoutException:
                st.error(
                    "Request timed out. Check the backend "
                    "before retrying."
                )

            except httpx.HTTPError:
                st.error(
                    "Request failed. Check the backend and LLM provider."
                )


elif page == "Human Approvals":

    st.header("Human-in-the-Loop")

    st.info(
        "Approval decisions are recorded. "
        "They do not execute external actions."
    )

    try:
        items = api.approvals()

        a, b, c = st.columns(3)

        a.metric(
            "Pending",
            sum(x["status"] == "pending" for x in items),
        )
        b.metric(
            "Approved",
            sum(x["status"] == "approved" for x in items),
        )
        c.metric(
            "Rejected",
            sum(x["status"] == "rejected" for x in items),
        )

        for item in items:

            with st.expander(
                f"{item['status'].upper()} — {item['query'][:70]}"
            ):
                st.text(item["query"])
                st.write("Reason:", item["reason"])
                st.caption(item["id"])

                if item["status"] == "pending":

                    left, right = st.columns(2)

                    if left.button(
                        "Approve",
                        key=f"approve_{item['id']}",
                    ):
                        api.decide_approval(item["id"], True)
                        st.rerun()

                    if right.button(
                        "Reject",
                        key=f"reject_{item['id']}",
                    ):
                        api.decide_approval(item["id"], False)
                        st.rerun()

    except httpx.HTTPError:
        st.error("Approval service unavailable")


elif page == "System Overview":

    st.header("System Architecture")

    st.code("""
Streamlit Frontend
        |
FastAPI Backend
        |
Guardrails / Human Approval
        |
LangGraph Supervisor
        |
Research / Analysis / Task Agents
        |
MCP Tools + Groq / Ollama
        |
Synthesis + Output Guardrails
        |
SQLite Persistent Memory
""", language="text")

    st.subheader("Technology Stack")

    st.table([
        {"Component": "Frontend", "Technology": "Streamlit"},
        {"Component": "Backend", "Technology": "FastAPI"},
        {"Component": "Orchestration", "Technology": "LangGraph"},
        {"Component": "Tools", "Technology": "MCP"},
        {"Component": "LLM", "Technology": "Groq / Ollama"},
        {"Component": "Database", "Technology": "SQLite"},
        {"Component": "Metrics", "Technology": "Prometheus"},
        {"Component": "Logging", "Technology": "Structlog"},
    ])

    st.subheader("Available MCP Tools")
    st.code("calculate\ncurrent_datetime\nanalyze_numbers\nweb_search\nget_weather\nget_flight_info\nsearch_hotels\nplan_trip")


st.divider()
pass
