"""Add Google identities and single-use OAuth challenges without rewriting users."""
from sqlalchemy import Engine

from app.models import GoogleIdentity, OAuthFlow


def upgrade(engine: Engine) -> None:
    with engine.begin() as connection:
        GoogleIdentity.__table__.create(connection, checkfirst=True)
        OAuthFlow.__table__.create(connection, checkfirst=True)
