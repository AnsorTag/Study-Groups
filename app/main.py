import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app.repositories.database import initialize
from app.routes.web import invalid_form, router


def create_app(database_url: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        url = make_url(database_url or os.getenv("DATABASE_URL", "sqlite:///study.db"))
        if url.drivername in {"postgres", "postgresql"}:
            url = url.set(drivername="postgresql+psycopg")
        engine = create_engine(url)
        try:
            initialize(engine)
            app.state.engine = engine
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Study Groups", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
    app.add_exception_handler(RequestValidationError, invalid_form)
    app.include_router(router)
    return app


app = create_app()
