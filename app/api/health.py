import httpx

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine


router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get("/live")
async def liveness():

    return {"status": "alive"}


@router.get("/ready")
async def readiness():

    checks = {
        "database": False,
        "ollama": False,
        "model": False,
    }

    try:

        async with engine.connect() as connection:

            await connection.execute(
                text("SELECT 1")
            )

        checks["database"] = True

    except Exception:
        pass

    try:

        async with httpx.AsyncClient(
            timeout=5
        ) as client:

            response = await client.get(
                f"{settings.ollama_base_url.rstrip('/')}/api/tags"
            )

            response.raise_for_status()

            checks["ollama"] = True

            models = response.json().get(
                "models", []
            )

            checks["model"] = any(
                item.get("name") == settings.ollama_model
                or item.get("model") == settings.ollama_model
                for item in models
            )

    except Exception:
        pass

    ready = all(checks.values())

    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": "ready" if ready else "not_ready",
            "checks": checks,
        },
    )
