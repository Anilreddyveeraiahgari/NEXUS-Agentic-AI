import os
import httpx
import streamlit as st


def get_setting(name, default=""):
    value = os.getenv(name)
    if value is not None:
        return value
    try:
        return str(st.secrets.get(name, default))
    except FileNotFoundError:
        return default


API_URL = get_setting(
    "NEXUS_API_URL",
    "http://127.0.0.1:8002",
).rstrip("/")

API_TOKEN = get_setting("NEXUS_API_TOKEN")


def request(method, path, **kwargs):
    headers = {}

    token = st.session_state.get("access_token")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    with httpx.Client(
        base_url=API_URL,
        headers=headers,
        timeout=httpx.Timeout(600.0, connect=10.0),
    ) as client:
        response = client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json()


def health():
    return request("GET", "/health/ready")


def chat(query, conversation_id=None):
    return request(
        "POST",
        "/api/chat",
        json={
            "query": query,
            "conversation_id": conversation_id,
        },
    )


def conversations():
    return request(
        "GET", "/api/conversations"
    )["conversations"]


def history(conversation_id):
    return request(
        "GET",
        f"/api/conversations/{conversation_id}/messages",
        params={"limit": 100},
    )["messages"]


def approvals():
    return request(
        "GET", "/api/approvals"
    )["approvals"]


def decide_approval(approval_id, approved):
    return request(
        "POST",
        f"/api/approvals/{approval_id}/decision",
        json={"approved": approved},
    )
