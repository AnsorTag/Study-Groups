"""Add membership and session tables to a Slice 1 database."""
from sqlalchemy import Engine

from app.models import Membership, StudySession


def upgrade(engine: Engine) -> None:
    with engine.begin() as connection:
        Membership.__table__.create(connection, checkfirst=True)
        StudySession.__table__.create(connection, checkfirst=True)
