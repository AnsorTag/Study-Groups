import secrets
import time

from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from app.integrations.google import GoogleClient, ProviderError
from app.models import OAuthFlow, User
from app.repositories import google, students
from app.services.students import AuthenticationRequired, digest, hasher, issue_session

FLOW_SECONDS = 600


class LinkRequired(Exception):
    pass


def start(db: Session, client: GoogleClient, token: str | None = None,
          password: str | None = None) -> tuple[str, str]:
    if not client.enabled:
        raise ProviderError
    now = int(time.time())
    link = None
    if password is not None:
        link = digest(token or "")
        user = students.session_user(db, link, now)
        if user is None:
            raise AuthenticationRequired
        try:
            hasher.verify(user.password_hash, password)
        except VerifyMismatchError:
            raise AuthenticationRequired from None
    verifier = secrets.token_urlsafe(48)
    state = digest("state:" + verifier)
    google.start(db, OAuthFlow(state=state, expires_at=now + FLOW_SECONDS, link_session=link), now)
    return client.authorize(state, verifier), verifier


def finish(db: Session, client: GoogleClient, state: str, verifier: str,
           code: str, token: str | None) -> str:
    if not client.enabled or not verifier or state != digest("state:" + verifier):
        raise AuthenticationRequired
    flow = google.consume(db, state, int(time.time()))
    if flow is None or not code:
        raise AuthenticationRequired
    identity = client.exchange(code, verifier)
    if not identity.email_verified:
        raise AuthenticationRequired
    email = identity.email.casefold()
    user = google.linked_user(db, identity.sub)
    if flow.link_session:
        if digest(token or "") != flow.link_session:
            raise AuthenticationRequired
        local = students.session_user(db, flow.link_session, int(time.time()))
        if local is None or local.email != email:
            raise AuthenticationRequired
        if user and user.id != local.id:
            raise AuthenticationRequired
        if not user and not google.bind(db, local, identity.sub):
            raise LinkRequired
        students.revoke(db, flow.link_session)
        user = local
    elif user is None:
        if students.by_email(db, email):
            raise LinkRequired
        # A Google-only account has no user-known local password.
        user = User(email=email, password_hash=hasher.hash(secrets.token_urlsafe(48)))
        if not google.bind(db, user, identity.sub):
            raise LinkRequired
    return issue_session(db, user.id)
