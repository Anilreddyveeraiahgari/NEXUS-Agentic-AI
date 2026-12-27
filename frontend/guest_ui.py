import httpx
import streamlit as st
from landing_ui import render_request_input

import api_client as api


def guest_request(path, payload=None):

    token = st.session_state.get("guest_token")

    with httpx.Client(
        base_url=api.API_URL,
        timeout=httpx.Timeout(240.0, connect=10.0),
    ) as client:

        if not token:
            response = client.post("/api/guest/session")
            response.raise_for_status()

            token = response.json()["guest_token"]
            st.session_state.guest_token = token

        response = client.post(
            path,
            json=payload,
            headers={"X-Guest-Token": token},
        )

        response.raise_for_status()

        return response.json()


def render_guest_workspace():

    if "guest_messages" not in st.session_state:
        st.session_state.guest_messages = []

    with st.sidebar:

        st.title("NEXUS AI")
        st.caption("Multi-Agent Orchestration")

        if st.button("＋ New chat", use_container_width=True):

            try:
                if st.session_state.get("guest_token"):
                    guest_request("/api/guest/reset")

                st.session_state.guest_messages = []
                st.rerun()

            except httpx.HTTPStatusError as error:
                if error.response.status_code == 401:
                    st.session_state.pop("guest_token", None)
                    st.session_state.guest_messages = []
                    st.rerun()

                st.error("Unable to reset conversation.")

            except httpx.HTTPError:
                st.error("Backend unavailable.")

        page = st.radio(
            "Workspace",
            ["AI Chat", "Architecture", "System Status"],
        )

        st.divider()

        st.caption("10 messages/hour without an account")
        st.caption("Sign in is optional.")

    if page == "AI Chat":

        pass

        pass

        a, b, c = st.columns(3)

        a.metric("AI Agents", 3)
        b.metric("MCP Tools", 3)
        c.metric("AI Model", "Qwen3:4B")

        st.divider()

        if not st.session_state.guest_messages:
            pass

            pass

        for message in st.session_state.guest_messages:

            with st.chat_message(message["role"]):

                st.text(message["content"])

                if "metadata" in message:
                    result = message["metadata"]

                    with st.expander("Agent execution details"):
                        st.write("Agents:", result.get("agents", []))
                        st.write("MCP calls:", result.get("tool_calls", 0))
                        st.write("Steps:", result.get("steps", 0))

        prompt = render_request_input(st.session_state.get("guest_messages", []), key_prefix="nexus_public", max_chars=2000)

        if prompt:

            with st.spinner("NEXUS agents are working..."):

                try:
                    result = guest_request(
                        "/api/guest/chat",
                        {"query": prompt},
                    )

                    if result["status"] == "completed":
                        answer = result["answer"]
                    else:
                        answer = result.get(
                            "reason",
                            "Request blocked.",
                        )

                    st.session_state.guest_messages.extend([
                        {
                            "role": "user",
                            "content": prompt,
                        },
                        {
                            "role": "assistant",
                            "content": answer,
                            "metadata": result,
                        },
                    ])

                    st.session_state.guest_messages = (
                        st.session_state.guest_messages[-20:]
                    )

                    st.rerun()

                except httpx.HTTPStatusError as error:

                    if error.response.status_code == 401:

                        st.session_state.pop("guest_token", None)
                        st.session_state.guest_messages = []

                        st.warning(
                            "Guest session expired. "
                            "Submit a new message to start again."
                        )

                    elif error.response.status_code == 429:

                        st.warning(
                            "NEXUS is busy or your message "
                            "limit has been reached."
                        )

                    else:
                        st.error("Unable to complete the request.")

                except httpx.HTTPError:

                    st.error("AI service temporarily unavailable.")

        st.caption(
            "Chats without an account are temporary. "
            "Please do not submit confidential information."
        )

    elif page == "Architecture":

        st.title("System Architecture")

        st.code(
            "Streamlit\n"
            "  ↓\n"
            "FastAPI + Guardrails\n"
            "  ↓\n"
            "LangGraph Supervisor\n"
            "  ↓\n"
            "Research / Analysis / Task Agents\n"
            "  ↓\n"
            "MCP + Ollama Qwen3:4b\n"
            "  ↓\n"
            "Synthesis + Final Response",
            language="text",
        )

    elif page == "System Status":

        st.title("System Status")

        try:
            result = api.health()

            if result.get("status") == "ready":
                st.success("NEXUS is operational.")
            else:
                st.warning("NEXUS is temporarily unavailable.")

        except httpx.HTTPError:
            st.warning("NEXUS is temporarily unavailable.")

    st.divider()
    pass
