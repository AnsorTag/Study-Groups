import hashlib
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from app.models import LoginSession, StudyGroup
from app.repositories import students
from app.schemas import Credentials

hasher = PasswordHasher()
SESSION_SECONDS = 86400


class DuplicateEmail(Exception):
    pass


class AuthenticationRequired(Exception):
    pass


def register(db: Session, credentials: Credentials) -> None:
    password = credentials.password.get_secret_value()
    if not password.strip():
        raise ValueError("Enter a password.")
    if not students.add_user(db, credentials.email.casefold(), hasher.hash(password)):
        raise DuplicateEmail


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(db: Session, credentials: Credentials) -> str:
    user = students.by_email(db, credentials.email.casefold())
    if user is None:
        raise AuthenticationRequired
    try:
        hasher.verify(user.password_hash, credentials.password.get_secret_value())
    except VerifyMismatchError:
        raise AuthenticationRequired from None
    return issue_session(db, user.id)


def issue_session(db: Session, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    students.save_session(db, LoginSession(
        digest=digest(token), user_id=user_id, expires_at=int(time.time()) + SESSION_SECONDS
    ))
    return token


def sign_out(db: Session, token: str) -> None:
    students.revoke(db, digest(token))


def require_user(db: Session, token: str | None) -> int:
    user = students.session_user(db, digest(token), int(time.time())) if token else None
    if user is None:
        raise AuthenticationRequired
    return user.id


def list_groups(db: Session, token: str | None) -> list[StudyGroup]:
    return students.groups(db, require_user(db, token))


def account_info(db: Session, token: str | None) -> tuple[str, bool]:
    return students.account_info(db, require_user(db, token))
