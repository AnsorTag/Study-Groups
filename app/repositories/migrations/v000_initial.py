"""Create the original Slice 1 tables, leaving existing installations intact."""
from sqlalchemy import Engine

from app.models import Base, Course, LoginSession, StudyGroup, User


def upgrade(engine: Engine) -> None:
    Base.metadata.create_all(engine, tables=[
        model.__table__ for model in (User, LoginSession, Course, StudyGroup)
    ], checkfirst=True)
