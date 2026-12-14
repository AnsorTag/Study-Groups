import os

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.models import Base, Course, LoginSession, StudyGroup, User
from app.repositories.migrations import v001_groups


def database_engine(database_url: str | None = None) -> Engine:
    url = make_url(database_url or os.getenv("DATABASE_URL", "sqlite:///study.db"))
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
    return create_engine(url)


def initialize(engine: Engine) -> None:
    Base.metadata.create_all(engine, tables=[
        model.__table__ for model in (User, LoginSession, Course, StudyGroup)
    ])
    v001_groups.upgrade(engine)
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
