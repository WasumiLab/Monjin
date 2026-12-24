import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core import migrations
from app.core.config import settings
from app.exceptions import MonjinError
from app.routers import anki, profile, vocab

log = logging.getLogger("uvicorn.error")

LOCAL_HOSTS = ["127.0.0.1", "localhost"]
ALLOWED_ORIGINS = {f"http://{host}:{settings.frontend_port}" for host in LOCAL_HOSTS}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    if not migrations.is_current():
        raise RuntimeError("The database is missing or outdated. Start Monjin with scripts/dev.sh.")
    yield


# No /docs or /redoc: those pages load scripts from other hosts.
app = FastAPI(title="Monjin", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware("http")
async def only_our_pages(request: Request, call_next: RequestResponseEndpoint) -> Response:
    """There is no login, and any website open in the browser can send requests to this port.
    Browsers say where a request comes from: Origin on every request that can change something,
    Sec-Fetch-Site also on plain ones such as an image. Programs like curl send neither."""
    origin = request.headers.get("origin")
    foreign = request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}
    if foreign or (origin is not None and origin not in ALLOWED_ORIGINS):
        return JSONResponse({"detail": "Requests from this page are not allowed."}, status_code=403)
    return await call_next(request)


# Against DNS rebinding: a foreign name that resolves to 127.0.0.1 is refused.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)


@app.exception_handler(MonjinError)
async def monjin_error(_: Request, exc: MonjinError) -> JSONResponse:
    return JSONResponse({"detail": str(exc)}, status_code=exc.status_code)


@app.exception_handler(OperationalError)
async def database_error(request: Request, exc: OperationalError) -> JSONResponse:
    log.error("The database failed", exc_info=exc)
    # PostgreSQL gives its own refusals a code. Without one there was no answer, 57P is a shutdown.
    code = getattr(exc.orig, "sqlstate", None)
    if code is not None and not code.startswith("57P"):
        return await unexpected_error(request, exc)
    return JSONResponse(
        {"detail": "Monjin's database doesn't answer. Is Docker still running?"}, status_code=503
    )


@app.exception_handler(Exception)
async def unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    # Starlette still logs the traceback. The page only needs to know that this is not a lost connection.
    return JSONResponse(
        {"detail": "Something went wrong in Monjin. The details are in the terminal where it runs."},
        status_code=500,
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


for module in (anki, vocab, profile):
    app.include_router(module.router, prefix="/api")
