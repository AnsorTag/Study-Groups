from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.integrations.model_client import Agenda, GeminiClient, suggest
from app.models import Membership, StudyGroup, StudySession
from app.repositories import groups
from app.schemas import AgendaRequest, GroupDetails, SessionDetails
from app.services.students import require_user


class GroupError(Exception):
    pass


class UnknownGroup(GroupError):
    pass


class Forbidden(GroupError):
    pass


class AlreadyJoined(GroupError):
    pass


def create_group(db: Session, token: str | None, details: GroupDetails) -> StudyGroup:
    return groups.create(db, details, require_user(db, token))


def lookup(db: Session, group_id: int) -> StudyGroup:
    if not 1 <= group_id <= 2147483647:
        raise UnknownGroup("Group not found.")
    item = groups.group(db, group_id)
    if item is None:
        raise UnknownGroup("Group not found.")
    return item


def group_details(db: Session, token: str | None, group_id: int) -> tuple[StudyGroup, Membership | None]:
    user_id = require_user(db, token)
    return lookup(db, group_id), groups.membership(db, group_id, user_id)


def require_owner(db: Session, token: str | None, group_id: int) -> StudyGroup:
    item, member = group_details(db, token, group_id)
    if not member or not member.is_owner:
        raise Forbidden("Only the group owner can do that.")
    return item


def join_group(db: Session, token: str | None, group_id: int) -> None:
    user_id = require_user(db, token)
    lookup(db, group_id)
    if not groups.join(db, group_id, user_id):
        raise AlreadyJoined("You already belong to this group.")


def edit_group(db: Session, token: str | None, group_id: int, details: GroupDetails) -> None:
    groups.update(db, require_owner(db, token, group_id), details)


def schedule(db: Session, token: str | None, group_id: int, details: SessionDetails) -> None:
    require_owner(db, token, group_id)
    groups.schedule(db, StudySession(group_id=group_id, **details.model_dump()))


def list_sessions(db: Session, token: str | None, group_id: int) -> list[StudySession]:
    _, member = group_details(db, token, group_id)
    if not member:
        raise Forbidden("Join this group to view its sessions.")
    return groups.sessions(db, group_id)


def generate_agenda(db: Session, token: str | None, group_id: int, details: AgendaRequest,
                    client: GeminiClient) -> tuple[Agenda, bool]:
    item = require_owner(db, token, group_id)
    return suggest(client, item.course.name, details.topic, details.duration)


def upcoming(db: Session, token: str | None) -> list[StudySession]:
    return groups.upcoming(db, require_user(db, token), datetime.now(UTC).replace(tzinfo=None))
