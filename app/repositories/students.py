from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, with_expression

from app.models import LoginSession, Membership, StudyGroup, User


def by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def add_user(db: Session, email: str, password_hash: str) -> bool:
    db.add(User(email=email, password_hash=password_hash))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if by_email(db, email) is None:
            raise
        return False
    return True


def save_session(db: Session, login: LoginSession) -> None:
    db.add(login)
    db.commit()


def session_user(db: Session, digest: str, now: int) -> User | None:
    return db.scalar(select(User).join(LoginSession).where(
        LoginSession.digest == digest, LoginSession.expires_at > now
    ))


def revoke(db: Session, digest: str) -> None:
    db.execute(delete(LoginSession).where(LoginSession.digest == digest))
    db.commit()


def groups(db: Session, user_id: int) -> list[StudyGroup]:
    owned = select(Membership).where(
        Membership.group_id == StudyGroup.id,
        Membership.user_id == user_id,
        Membership.is_owner.is_(True),
    ).exists()
    query = select(StudyGroup).options(
        joinedload(StudyGroup.course), with_expression(StudyGroup.viewer_is_owner, owned)
    ).order_by(StudyGroup.name)
    return list(db.scalars(query))
