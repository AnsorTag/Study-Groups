import os
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.integrations.google import GoogleClient
from app.integrations.model_client import configured_client
from app.repositories.database import initialize, database_engine, production
from app.routes.web import group_error, invalid_form, router, unauthorized
from app.services.groups import GroupError
from app.services.students import AuthenticationRequired


def create_app(database_url: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = database_engine(database_url)
        try:
            initialize(engine)
            app.state.engine = engine
            yield
        finally:
            engine.dispose()

    prod = production()
    base = (os.getenv("PUBLIC_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or
            "http://localhost:8000").rstrip("/")
    origin = urlsplit(base)
    if prod and (not origin.hostname or base != f"https://{origin.hostname}"):
        raise RuntimeError("Set PUBLIC_BASE_URL to the public HTTPS origin.")
    app = FastAPI(title="Study Groups", lifespan=lifespan,
                  openapi_url=None if prod else "/openapi.json")
    app.state.production = prod
    app.state.google = GoogleClient(base)
    if prod:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=[origin.hostname, "127.0.0.1"])

    @app.middleware("http")
    async def protect(request: Request, call_next):
        if request.method == "POST" and (request.headers.get("sec-fetch-site") == "cross-site"
                or (prod and request.headers.get("origin") != base)):
            return PlainTextResponse("Submit this form from Study Groups.", status_code=403)
        response = await call_next(request)
        response.headers["Referrer-Policy"] = "strict-origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'self'; base-uri 'none'; frame-ancestors 'none'"
        response.headers["X-Frame-Options"] = "DENY"
        if not request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"
        if prod:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    app.state.model_client = configured_client()
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
    app.add_exception_handler(RequestValidationError, invalid_form)
    app.add_exception_handler(GroupError, group_error)
    app.add_exception_handler(AuthenticationRequired, unauthorized)
    app.include_router(router)
    return app


app = create_app()
