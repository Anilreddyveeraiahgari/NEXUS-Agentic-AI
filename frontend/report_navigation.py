import streamlit as st

from report_ui import (
    sync_report_scope,
    render_report_workspace,
)


def render_report_navigation(user):

    sync_report_scope(user)

    if st.session_state.get("nexus_report_open"):

        if st.sidebar.button(
            "Back to AI Chat",
            key="nexus_report_back",
            use_container_width=True,
        ):
            st.session_state["nexus_report_open"] = False
            st.rerun()

        if user:
            import api_client as api

            render_report_workspace(
                lambda prompt: api.chat(
                    prompt,
                    conversation_id=None,
                )
            )

        else:
            from guest_ui import guest_request

            render_report_workspace(
                lambda prompt: guest_request(
                    "/api/guest/chat",
                    {"query": prompt},
                )
            )

        st.stop()

    if st.sidebar.button(
        "Generate Report",
        key="nexus_report_navigation",
        use_container_width=True,
    ):
        st.session_state["nexus_report_open"] = True
        st.rerun()
