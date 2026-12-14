from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles

from app.integrations.model_client import configured_client
from app.repositories.database import initialize, database_engine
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

    app = FastAPI(title="Study Groups", lifespan=lifespan)
    app.state.model_client = configured_client()
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
    app.add_exception_handler(RequestValidationError, invalid_form)
    app.add_exception_handler(GroupError, group_error)
    app.add_exception_handler(AuthenticationRequired, unauthorized)
    app.include_router(router)
    return app


app = create_app()
