from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import GoogleIdentity, OAuthFlow, User


def start(db: Session, flow: OAuthFlow, now: int) -> None:
    db.execute(delete(OAuthFlow).where(OAuthFlow.expires_at <= now))
    db.add(flow)
    db.commit()


def consume(db: Session, state: str, now: int) -> OAuthFlow | None:
    flow = db.scalar(delete(OAuthFlow).where(
        OAuthFlow.state == state, OAuthFlow.expires_at > now
    ).returning(OAuthFlow))
    if flow is not None:
        db.expunge(flow)
    db.commit()
    return flow


def linked_user(db: Session, subject: str) -> User | None:
    return db.scalar(select(User).join(GoogleIdentity).where(GoogleIdentity.subject == subject))


def bind(db: Session, user: User, subject: str) -> bool:
    try:
        db.add(user)
        db.flush()
        db.add(GoogleIdentity(user_id=user.id, subject=subject))
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        return False
