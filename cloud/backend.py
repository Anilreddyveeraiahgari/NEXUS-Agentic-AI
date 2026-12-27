import os
import sqlite3

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from fastapi import Request
from fastapi.responses import JSONResponse

from app.main import app

DATABASE = Path(os.environ["NEXUS_CLOUD_DB"])
BUDGET = DATABASE.parent / "public_budget.db"


def reserve_message():
    day = datetime.now(timezone.utc).date().isoformat()

    with closing(sqlite3.connect(BUDGET, timeout=2)) as db:
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS usage (
                    day TEXT PRIMARY KEY,
                    used INTEGER NOT NULL
                )
            """)

            result = db.execute("""
                INSERT INTO usage VALUES (?, 1)
                ON CONFLICT(day) DO UPDATE SET used = used + 1
                WHERE used < 25
            """, (day,))

            return result.rowcount == 1


@app.middleware("http")
async def cloud_controls(request: Request, call_next):

    if request.url.path == "/health/ready":

        try:
            with closing(sqlite3.connect(
                DATABASE.as_uri() + "?mode=ro", uri=True
            )) as db:
                db.execute("SELECT 1")

            database_ready = True

        except sqlite3.Error:
            database_ready = False

        checks = {
            "database": database_ready,
            "groq_configured": bool(os.getenv("GROQ_API_KEY")),
            "model": bool(os.getenv("GROQ_MODEL"))
        }

        ready = all(checks.values())

        return JSONResponse(
            status_code=200 if ready else 503,
            content={
                "status": "ready" if ready else "not_ready",
                "checks": checks
            }
        )

    if request.method == "POST" and request.url.path in {
        "/api/chat", "/api/guest/chat"
    }:
        try:
            allowed = reserve_message()
        except sqlite3.Error:
            return JSONResponse(
                status_code=503,
                content={"detail": "Demo temporarily unavailable."}
            )

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Public daily demo limit reached."}
            )

    return await call_next(request)
