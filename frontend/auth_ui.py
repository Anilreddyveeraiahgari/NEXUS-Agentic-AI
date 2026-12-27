import httpx
import streamlit as st

import api_client as api


def logout():
    st.session_state.clear()


def login_page():
    st.title("Welcome to NEXUS")
    st.caption("Sign in to save your conversations.")

    if st.button("← Back to AI Chat"):
        st.session_state.auth_view = False
        st.rerun()

    left, center, right = st.columns([1, 2, 1])

    with center:
        login_tab, register_tab = st.tabs([
            "Log in",
            "Create account",
        ])

        with login_tab:
            with st.form("login_form", clear_on_submit=True):
                email = st.text_input("Email")

                password = st.text_input(
                    "Password",
                    type="password",
                )

                submitted = st.form_submit_button(
                    "Log in",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                try:
                    result = api.request(
                        "POST",
                        "/api/auth/login",
                        json={
                            "email": email,
                            "password": password,
                        },
                    )

                    st.session_state.clear()

                    st.session_state.access_token = (
                        result["access_token"]
                    )

                    st.session_state.user = result["user"]
                    st.session_state.auth_view = False

                    st.rerun()

                except httpx.HTTPStatusError:
                    st.error("Invalid login credentials.")

                except httpx.HTTPError:
                    st.error("Authentication service unavailable.")

        with register_tab:
            with st.form("register_form", clear_on_submit=True):
                name = st.text_input("Full name")

                email = st.text_input("Email address")

                password = st.text_input(
                    "Create password",
                    type="password",
                )

                confirm = st.text_input(
                    "Confirm password",
                    type="password",
                )

                submitted = st.form_submit_button(
                    "Create account",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                if password != confirm:
                    st.error("Passwords do not match.")

                elif not 12 <= len(password) <= 128:
                    st.error("Use a password of 12-128 characters.")

                else:
                    try:
                        api.request(
                            "POST",
                            "/api/auth/register",
                            json={
                                "name": name,
                                "email": email,
                                "password": password,
                            },
                        )

                        st.success(
                            "Account created. You can now log in."
                        )

                    except httpx.HTTPError:
                        st.error("Unable to create account.")


def get_user():
    if not st.session_state.get("access_token"):
        return None

    try:
        user = api.request("GET", "/api/auth/me")
        st.session_state.user = user
        return user

    except httpx.HTTPStatusError as error:
        if error.response.status_code == 401:
            logout()
            st.rerun()

        st.error("Unable to verify your account.")
        st.stop()

    except httpx.HTTPError:
        st.error("Authentication backend unavailable.")
        st.stop()


def render_auth_controls():
    user = get_user()

    if st.session_state.get("auth_view", False):
        login_page()
        st.stop()

    with st.sidebar:
        st.divider()

        if user:
            st.write(user["name"])
            st.caption("Role: " + user["role"])

            st.button(
                "Sign out",
                on_click=logout,
                use_container_width=True,
            )

        else:
            pass

            if st.button(
                "Log in / Sign up",
                use_container_width=True,
            ):
                st.session_state.auth_view = True
                st.rerun()

            st.caption(
                "Sign in to save your conversations."
            )

    return user
