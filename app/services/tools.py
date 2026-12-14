"""Operations for a short-lived client outside the web application's lifespan."""
from sqlalchemy.orm import Session

from app.repositories.database import database_engine
from app.services import groups, students


def call(name: str, token: str | None, group_id: int | None = None) -> list[dict]:
    engine = database_engine()
    try:
        with Session(engine) as db:
            if name == "list_groups":
                return [{"id": g.id, "name": g.name, "course": g.course.name,
                         "description": g.description} for g in students.list_groups(db, token)]
            if name == "join_group":
                groups.join_group(db, token, group_id)
                return [{"joined": group_id}]
            if name == "list_sessions":
                return [{"topic": s.topic, "starts_at": s.starts_at.isoformat() + "Z",
                         "duration": s.duration, "location": s.location, "agenda": s.agenda}
                        for s in groups.list_sessions(db, token, group_id)]
            raise ValueError("Unknown operation")
    finally:
        engine.dispose()
