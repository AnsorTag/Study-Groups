from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.models import Base, Course, StudyGroup


def initialize(engine: Engine) -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if db.scalar(select(StudyGroup.id).limit(1)) is not None:
            return
        db.add_all([
            StudyGroup(name="Query Club", course=Course(name="Databases"),
                       description="Practice joins and design a schema together."),
            StudyGroup(name="Proof Workshop", course=Course(name="Discrete Mathematics"),
                       description="Work through induction problems in pairs."),
        ])
        db.commit()
