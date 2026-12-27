from app.api import guest
from app.core.dependencies import require_admin
from app.api import auth
from fastapi import Depends
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.responses import (
    JSONResponse,
    Response,
)

from prometheus_client import (
    generate_latest,
    CONTENT_TYPE_LATEST,
)

from app.core.config import settings
from app.core.database import init_db, close_db

from app.core.logging import (
    configure_logging,
    get_logger,
)

from app.core.metrics import (
    REQUEST_COUNT,
    REQUEST_DURATION,
)

from app.api import (
    health,
    chat,
    conversations,
    approvals,
)


configure_logging()

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    await init_db()

    logger.info("nexus_started")

    try:
        yield

    finally:

        await close_db()

        logger.info("nexus_stopped")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Enterprise Multi-Agent AI "
        "Orchestration Platform"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    debug=settings.debug,
)


@app.middleware("http")
async def request_metrics(
    request: Request,
    call_next,
):

    start = perf_counter()

    status = 500

    try:

        response = await call_next(request)

        status = response.status_code

        return response

    finally:

        duration = perf_counter() - start

        route = request.scope.get("route")

        endpoint = getattr(
            route,
            "path",
            "unmatched",
        )

        if settings.enable_metrics:

            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=endpoint,
                status=str(status),
            ).inc()

            REQUEST_DURATION.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(duration)


@app.exception_handler(Exception)
async def unexpected_error(
    request: Request,
    error: Exception,
):

    logger.error(
        "unexpected_error",
        error_type=type(error).__name__,
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error"
        },
    )


@app.get("/", tags=["System"])
async def root():

    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "description": (
            "Enterprise Multi-Agent AI "
            "Orchestration Platform"
        ),
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/metrics", tags=["Monitoring"], dependencies=[Depends(require_admin)])
async def metrics():

    if not settings.enable_metrics:

        return Response(status_code=404)

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


app.include_router(health.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(approvals.router, dependencies=[Depends(require_admin)])

app.include_router(auth.router)

app.include_router(guest.router)


from fastapi.exceptions import RequestValidationError
from app.core.http_security import HTTPSecurityMiddleware


app.add_middleware(HTTPSecurityMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_error(request, error):

    return JSONResponse(
        status_code=422,
        content={"detail": "Invalid request data"},
    )

from app.core.scrape_metrics import install_metrics
install_metrics(app)

# NEXUS GROQ RATE LIMIT HANDLER

from groq import RateLimitError
from fastapi.responses import JSONResponse


@app.exception_handler(RateLimitError)
async def groq_rate_limit_handler(request, exc):
    return JSONResponse(
        status_code=429,
        headers={"Retry-After": "60"},
        content={
            "status": "rate_limited",
            "reason": "AI service request limit reached. Please try again later."
        }
    )
