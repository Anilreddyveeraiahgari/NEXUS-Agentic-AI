import os
import sys
import time
import atexit
import runpy
import secrets
import subprocess

from pathlib import Path

import httpx
import streamlit as st
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "data" / "cloud_demo"
PORT = 8004
API_URL = f"http://127.0.0.1:{PORT}"

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "frontend"))

os.environ["NEXUS_API_URL"] = API_URL
os.environ["NEXUS_PUBLIC_DEMO"] = "true"


@st.cache_resource(show_spinner=False)
def start_backend():

    local_test = os.getenv("NEXUS_CLOUD_LOCAL_TEST") == "1"

    if local_test:
        config = dotenv_values(ROOT / ".env")
    else:
        config = dict(st.secrets)

    groq_key = config.get("GROQ_API_KEY")

    if not groq_key:
        raise RuntimeError("Groq API key is required.")

    jwt_secret = (
        secrets.token_urlsafe(48)
        if local_test
        else str(config.get("JWT_SECRET_KEY", ""))
    )

    if len(jwt_secret) < 32:
        raise RuntimeError("JWT secret is required.")

    RUNTIME.mkdir(parents=True, exist_ok=True)
    (ROOT / "logs").mkdir(exist_ok=True)

    database = RUNTIME / "nexus.db"

    env = os.environ.copy()

    env.update({
        "NEXUS_LLM_PROVIDER": "groq",
        "GROQ_API_KEY": str(groq_key),
        "GROQ_MODEL": str(config.get(
            "GROQ_MODEL", "openai/gpt-oss-20b"
        )),
        "TAVILY_API_KEY": str(config.get("TAVILY_API_KEY") or ""),
        "AVIATIONSTACK_API_KEY": str(config.get(
            "AVIATIONSTACK_API_KEY"
        ) or ""),
        "NEXUS_WEB_SEARCH_ENABLED": (
            "true" if config.get("TAVILY_API_KEY") else "false"
        ),
        "NEXUS_WEATHER_ENABLED": "true",
        "JWT_SECRET_KEY": jwt_secret,
        "DATABASE_URL": f"sqlite+aiosqlite:///{database}",
        "CHECKPOINT_DB": str(RUNTIME / "checkpoints.db"),
        "NEXUS_CLOUD_DB": str(database)
    })

    process = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            "cloud.backend:app",
            "--host", "127.0.0.1",
            "--port", str(PORT),
            "--workers", "1",
            "--no-access-log"
        ],
        cwd=ROOT,
        env=env
    )

    atexit.register(process.terminate)

    with httpx.Client(timeout=2, trust_env=False) as client:
        for _ in range(60):

            if process.poll() is not None:
                raise RuntimeError("Backend exited during startup.")

            try:
                if client.get(API_URL + "/health/ready").status_code == 200:
                    return process

            except httpx.HTTPError:
                pass

            time.sleep(1)

    process.terminate()
    raise RuntimeError("Backend startup timed out.")


try:
    backend = start_backend()

    if backend.poll() is not None:
        raise RuntimeError("Backend is unavailable.")

except Exception as error:
    print("Cloud startup:", type(error).__name__, file=sys.stderr)
    st.error("NEXUS is temporarily unavailable. Please try again later.")
    st.stop()

runpy.run_path(
    str(ROOT / "frontend" / "app.py"),
    run_name="__main__"
)
