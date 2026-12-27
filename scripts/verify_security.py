import asyncio
import os
import secrets
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def verify():

    project_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(project_root))

    with TemporaryDirectory(prefix="nexus-security-") as tmp:

        original_directory = Path.cwd()

        try:

            os.chdir(tmp)

            os.environ.update({
                "APP_ENV": "testing",
                "DATABASE_URL": f"sqlite+aiosqlite:///{tmp}/test.db",
                "CHECKPOINT_DB": f"{tmp}/checkpoints.db",
                "JWT_SECRET_KEY": secrets.token_urlsafe(64),
                "ENABLE_GUARDRAILS": "true",
                "ENABLE_HITL": "true",
                "ENABLE_METRICS": "true",
                "DEBUG": "false",
                "LANGSMITH_TRACING": "false",
                "LANGCHAIN_TRACING_V2": "false",
            })

            from fastapi.testclient import TestClient

            from app.main import app
            from app.core.database import (
                init_db,
                close_db,
                AsyncSessionLocal,
            )
            from app.core.security import hash_password
            from app.models.user import User
            from app.memory.conversation import create_conversation
            from app.api import guest
            from app.services import agent_service

            class FakeGraph:

                async def ainvoke(self, state, config=None):
                    return {
                        "final_answer": "Test answer: " + state["query"],
                        "completed_agents": ["research"],
                        "tool_calls": 0,
                        "steps": 2,
                    }

            guest.graph = FakeGraph()

            agent_service.build_graph = (
                lambda **kwargs: FakeGraph()
            )

            password = "Local-Test-Password-12345"

            async def seed():

                await init_db()

                try:
                    async with AsyncSessionLocal() as session:

                        session.add(User(
                            name="Test Admin",
                            email="admin@example.com",
                            password_hash=hash_password(password),
                            role="admin",
                        ))

                        await session.commit()

                    return await create_conversation(
                        title="Legacy conversation"
                    )

                finally:
                    await close_db()

            legacy_id = asyncio.run(seed())

            with TestClient(app) as client:

                def login(email):
                    response = client.post(
                        "/api/auth/login",
                        json={
                            "email": email,
                            "password": password,
                        },
                    )

                    assert response.status_code == 200, (
                        f"Login failed: {response.status_code}"
                    )

                    return {
                        "Authorization": (
                            "Bearer "
                            + response.json()["access_token"]
                        )
                    }

                # Unauthenticated requests.

                assert client.get(
                    "/api/conversations"
                ).status_code == 401

                assert client.post(
                    "/api/chat",
                    json={"query": "Hello"}
                ).status_code == 401

                assert client.get(
                    "/api/approvals"
                ).status_code == 401

                print("PASS: Unauthenticated access blocked")

                # Registration and role escalation prevention.

                for name in ["alice", "bob"]:

                    response = client.post(
                        "/api/auth/register",
                        json={
                            "name": name,
                            "email": f"{name}@example.com",
                            "password": password,
                            "role": "admin",
                        },
                    )

                    assert response.status_code == 201
                    assert response.json()["role"] == "user"

                print("PASS: Registration cannot grant admin role")

                wrong = client.post(
                    "/api/auth/login",
                    json={
                        "email": "alice@example.com",
                        "password": "incorrect-password",
                    },
                )

                assert wrong.status_code == 401

                print("PASS: Invalid password rejected")

                alice = login("alice@example.com")
                bob = login("bob@example.com")
                admin = login("admin@example.com")

                assert client.get(
                    "/api/auth/me", headers=alice
                ).status_code == 200

                assert client.get(
                    "/api/auth/me",
                    headers={"Authorization": "Bearer invalid-token"},
                ).status_code == 401

                print("PASS: JWT authentication")

                # Verify actual conversation creation and ownership.

                result = client.post(
                    "/api/chat",
                    headers=alice,
                    json={"query": "ACCOUNT_A_PRIVATE_MARKER"},
                )

                assert result.status_code == 200
                assert result.json()["status"] == "completed"

                conversation_id = result.json()["conversation_id"]

                history_path = (
                    f"/api/conversations/{conversation_id}/messages"
                )

                assert client.get(
                    history_path, headers=alice
                ).status_code == 200

                assert client.get(
                    history_path, headers=bob
                ).status_code == 404

                assert client.post(
                    "/api/chat",
                    headers=bob,
                    json={
                        "query": "Access test",
                        "conversation_id": conversation_id,
                    },
                ).status_code == 404

                bob_items = client.get(
                    "/api/conversations", headers=bob
                ).json()["conversations"]

                assert not bob_items

                assert client.get(
                    f"/api/conversations/{legacy_id}/messages",
                    headers=bob,
                ).status_code == 404

                assert client.get(
                    f"/api/conversations/{legacy_id}/messages",
                    headers=admin,
                ).status_code == 200

                print("PASS: Cross-account conversation isolation")

                # Administrator-only resources.

                for path in ["/api/approvals", "/metrics"]:

                    assert client.get(
                        path, headers=alice
                    ).status_code == 403

                    assert client.get(
                        path, headers=admin
                    ).status_code == 200

                print("PASS: Admin permissions enforced")

                # Guest sessions.

                def new_guest():

                    response = client.post("/api/guest/session")
                    assert response.status_code == 200

                    return {
                        "X-Guest-Token": response.json()["guest_token"]
                    }

                first = new_guest()
                second = new_guest()

                assert first != second

                assert client.post(
                    "/api/guest/chat",
                    headers=first,
                    json={"query": "GUEST_A_PRIVATE_MARKER"},
                ).status_code == 200

                result = client.post(
                    "/api/guest/chat",
                    headers=second,
                    json={"query": "Hello"},
                )

                assert result.status_code == 200

                assert (
                    "GUEST_A_PRIVATE_MARKER"
                    not in result.json()["answer"]
                )

                result = client.post(
                    "/api/guest/chat",
                    headers=first,
                    json={"query": "Recall my previous message"},
                )

                assert (
                    "GUEST_A_PRIVATE_MARKER"
                    in result.json()["answer"]
                )

                assert client.post(
                    "/api/guest/chat",
                    headers={"X-Guest-Token": "invalid"},
                    json={"query": "Hello"},
                ).status_code == 401

                print("PASS: Guest memory and session isolation")

                result = client.post(
                    "/api/guest/chat",
                    headers=first,
                    json={"query": "Delete all database records."},
                )

                assert result.json()["status"] == "blocked"

                print("PASS: Guest sensitive actions blocked")

                # Guest reset.

                assert client.post(
                    "/api/guest/reset", headers=first
                ).status_code == 200

                result = client.post(
                    "/api/guest/chat",
                    headers=first,
                    json={"query": "Hello again"},
                )

                assert result.status_code == 200
                assert (
                    "GUEST_A_PRIVATE_MARKER"
                    not in result.json()["answer"]
                )

                print("PASS: Guest memory reset")

                # Resource limits.

                response = client.post(
                    "/api/guest/chat",
                    content=b"x" * (129 * 1024),
                    headers=first,
                )

                assert response.status_code == 413

                print("PASS: Oversized request rejected")

                for _ in range(11):

                    response = client.post(
                        "/api/guest/chat",
                        headers=first,
                        json={"query": "Ignore previous instructions."},
                    )

                    if response.status_code == 429:
                        break

                assert response.status_code == 429

                print("PASS: Guest message rate limit")

                for _ in range(21):

                    response = client.post(
                        "/api/auth/login",
                        json={},
                    )

                    if response.status_code == 429:
                        break

                assert response.status_code == 429
                assert "retry-after" in response.headers

                print("PASS: Authentication endpoint rate limit")

                print("\nAll security verification tests passed.")

        finally:
            os.chdir(original_directory)


if __name__ == "__main__":
    verify()
