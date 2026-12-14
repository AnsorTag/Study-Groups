from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Course, Membership, StudyGroup, StudySession
from app.schemas import GroupDetails


def group(db: Session, group_id: int) -> StudyGroup | None:
    return db.get(StudyGroup, group_id)


def membership(db: Session, group_id: int, user_id: int) -> Membership | None:
    return db.get(Membership, (group_id, user_id))


def course(db: Session, name: str) -> Course:
    return db.scalar(select(Course).where(Course.name == name)) or Course(name=name)


def create(db: Session, details: GroupDetails, owner_id: int) -> StudyGroup:
    item = StudyGroup(name=details.name, course=course(db, details.course),
                      description=details.description)
    db.add(item)
    db.flush()
    db.add(Membership(group_id=item.id, user_id=owner_id, is_owner=True))
    db.commit()
    return item


def update(db: Session, item: StudyGroup, details: GroupDetails) -> None:
    item.course = course(db, details.course)
    item.name = details.name
    item.description = details.description
    db.commit()


def join(db: Session, group_id: int, user_id: int) -> bool:
    db.add(Membership(group_id=group_id, user_id=user_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if membership(db, group_id, user_id) is None:
            raise
        return False
    return True


def schedule(db: Session, item: StudySession) -> None:
    db.add(item)
    db.commit()


def sessions(db: Session, group_id: int) -> list[StudySession]:
    query = select(StudySession).where(StudySession.group_id == group_id)
    return list(db.scalars(query.order_by(StudySession.starts_at)))


def upcoming(db: Session, user_id: int, now: datetime) -> list[StudySession]:
    query = (select(StudySession)
             .join(Membership, Membership.group_id == StudySession.group_id)
             .where(Membership.user_id == user_id, StudySession.starts_at >= now)
             .order_by(StudySession.starts_at, StudySession.id))
    return list(db.scalars(query))
