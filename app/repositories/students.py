from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, with_expression

from app.models import GoogleIdentity, LoginSession, Membership, StudyGroup, User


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
    query = select(StudyGroup).outerjoin(
        Membership, (Membership.group_id == StudyGroup.id) & (Membership.user_id == user_id)
    ).options(
        joinedload(StudyGroup.course),
        with_expression(StudyGroup.viewer_is_member, Membership.user_id.is_not(None)),
        with_expression(StudyGroup.viewer_is_owner, Membership.is_owner.is_(True)),
    ).order_by(StudyGroup.name)
    return list(db.scalars(query))


def account_info(db: Session, user_id: int) -> tuple[str, bool]:
    row = db.execute(select(User.email, GoogleIdentity.user_id.is_not(None))
                     .outerjoin(GoogleIdentity).where(User.id == user_id)).one()
    return row[0], row[1]
