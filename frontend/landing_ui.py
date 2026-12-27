import streamlit as st

from report_ui import (
    sync_report_scope,
    render_report_workspace,
)


STYLE = """
<style>
.stApp {
    background:
        radial-gradient(
            ellipse at 10% 20%,
            rgba(14,116,144,0.15),
            transparent 45%
        ),
        #081421;
}

[data-testid="stSidebar"] {
    background: #101E30;
}

.block-container {
    max-width: 1100px;
    padding-top: 2rem;
}

.nexus-hero {
    text-align: center;
    padding: 15px 10px 25px;
}

.nexus-hero h1 {
    font-size: clamp(34px, 5vw, 58px);
    font-weight: 800;
    color: #7DD3FC;
}

.nexus-hero p {
    color: #CBD5E1;
    font-size: 17px;
}

[data-testid="stForm"] {
    background: #142437;
    border: 1px solid #294963;
    border-radius: 20px;
    padding: 24px;
}

.stTextArea textarea {
    background: #081421;
    color: #F8FAFC;
    border-radius: 12px;
}

[data-testid="stFormSubmitButton"] button[kind="secondary"] {
    background: #0F766E;
    color: white;
    border-color: #0D9488;
}

[data-testid="stMetric"] {
    display: none;
}
</style>
"""


def get_user(key_prefix):
    if key_prefix == "nexus_public":
        return None

    import api_client as api

    try:
        data = api.request("GET", "/api/auth/me")

        if isinstance(data, dict):
            user = data.get("user", data)

            if user.get("id") or user.get("email"):
                return user

    except Exception:
        pass

    return None


def set_example(key, prompt):
    st.session_state[key] = prompt


def render_request_input(messages, key_prefix, max_chars=2000):
    st.markdown(STYLE, unsafe_allow_html=True)

    anonymous = key_prefix == "nexus_public"

    user = get_user(key_prefix)

    scope_user = (
        user if anonymous or user
        else {"account_unavailable": True}
    )

    sync_report_scope(scope_user)

    report_allowed = anonymous or bool(user)

    if st.session_state.get("nexus_report_open") and report_allowed:

        if st.sidebar.button(
            "Back to AI Chat",
            use_container_width=True,
            key=f"{key_prefix}_back",
        ):
            st.session_state["nexus_report_open"] = False
            st.rerun()

        if anonymous:
            from guest_ui import guest_request

            render_report_workspace(
                lambda prompt: guest_request(
                    "/api/guest/chat",
                    {"query": prompt},
                )
            )

        else:
            import api_client as api

            render_report_workspace(
                lambda prompt: api.chat(
                    prompt,
                    conversation_id=None,
                )
            )

        st.stop()

    if st.sidebar.button(
        "Generate Report",
        use_container_width=True,
        disabled=not report_allowed,
        key=f"{key_prefix}_report_sidebar",
    ):
        st.session_state["nexus_report_open"] = True
        st.rerun()

    if messages:
        return st.chat_input(
            "Ask a follow-up question...",
            max_chars=max_chars,
            key=f"{key_prefix}_followup",
        )

    st.markdown(
        """
        <div class="nexus-hero">
            <h1>NEXUS Agentic AI</h1>
            <p>
                Research, analyze, plan and create
                with intelligent multi-agent workflows.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    input_key = f"{key_prefix}_request"

    with st.form(
        f"{key_prefix}_form",
        clear_on_submit=True,
    ):

        pass

        prompt = st.text_area(
            "Your request",
            placeholder=(
                "Enter your question or describe your task..."
            ),
            label_visibility="collapsed",
            height=140,
            max_chars=max_chars,
            key=input_key,
        )

        chat, report = st.columns(2)

        submitted = chat.form_submit_button(
            "Send to NEXUS",
            type="primary",
            use_container_width=True,
        )

        report_requested = report.form_submit_button(
            "Generate Report",
            use_container_width=True,
            disabled=not report_allowed,
        )

    if report_requested:
        st.session_state["nexus_report_open"] = True
        st.session_state["nexus_report_task"] = prompt.strip()
        st.rerun()

    examples = [
        (
            "Web Research",
            "Search the web for recent Agentic AI developments.",
        ),
        (
            "Analyze Data",
            "Analyze the numbers 12, 18, 24 and 30.",
        ),
        (
            "Create Task Plan",
            "Create a four-week AI project development plan.",
        ),
    ]

    for column, (label, example) in zip(
        st.columns(3),
        examples,
    ):
        column.button(
            label,
            key=f"{key_prefix}_{label}",
            on_click=set_example,
            args=(input_key, example),
            use_container_width=True,
        )

    if submitted and prompt.strip():
        return prompt.strip()

    return None

# NEXUS PUBLIC PRIVACY NOTICE

import os as _public_os
import streamlit as _public_st

_original_request_input = render_request_input


def render_request_input(*args, **kwargs):
    if _public_os.getenv("NEXUS_PUBLIC_DEMO", "").lower() == "true":
        _public_st.caption(
            "Public demo: requests may be sent to external AI and data "
            "providers. Do not submit confidential information."
        )

    return _original_request_input(*args, **kwargs)
