import os

from sqlalchemy import Engine, create_engine, event, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Base, Course, LoginSession, StudyGroup, User
from app.repositories.migrations import v001_groups, v002_google


def production() -> bool:
    return os.getenv("APP_ENV") == "production" or os.getenv("RENDER") == "true"


def database_engine(database_url: str | None = None) -> Engine:
    url = make_url(database_url or os.getenv("DATABASE_URL", "sqlite:///study.db"))
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
    if production() and (url.drivername != "postgresql+psycopg" or
                         url.query.get("sslmode") not in {"require", "verify-ca", "verify-full"}):
        raise RuntimeError("Production requires a PostgreSQL DATABASE_URL with TLS.")
    options = {}
    if url.drivername == "postgresql+psycopg":
        options = dict(pool_size=3, max_overflow=2, pool_timeout=5,
                       connect_args={"connect_timeout": 8, "prepare_threshold": None})
    engine = create_engine(url, pool_pre_ping=True, hide_parameters=True, **options)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")
    return engine


def healthy(db: Session) -> bool:
    try:
        db.execute(select(User.id).limit(1))
        return True
    except SQLAlchemyError:
        return False


def initialize(engine: Engine) -> None:
    if engine.dialect.name == "postgresql":
        # Serialize startup across overlapping Render deployments.
        with engine.begin() as lock:
            lock.execute(text("SELECT pg_advisory_xact_lock(78437291)"))
            _initialize(engine)
    else:
        _initialize(engine)


def _initialize(engine: Engine) -> None:
    Base.metadata.create_all(engine, tables=[
        model.__table__ for model in (User, LoginSession, Course, StudyGroup)
    ])
    v001_groups.upgrade(engine)
    v002_google.upgrade(engine)
    with Session(engine) as db:
        if db.scalar(select(StudyGroup.id).limit(1)) is not None:
            return
        db.add_all([
            StudyGroup(name="Query Club", course=Course(name="Databases"),
                       description="Practice joins and design a schema together."),
            StudyGroup(name="Proof Workshop", course=Course(name="Discrete Mathematics"),
                       description="Work through induction problems in pairs."),
        ])
        db.commit()
