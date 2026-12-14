from datetime import datetime

import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from app.models import Base, Course, LoginSession, StudyGroup, StudySession, User
from app.repositories import groups
from app.repositories.database import initialize
from app.repositories.migrations import v000_initial
from app.schemas import GroupDetails


@pytest.mark.parametrize("name", ["Study circle"], ids=["AC-6 migration preserves groups"])
def test_ac_6_upgrade(tmp_path, name):
    engine = create_engine(f"sqlite:///{tmp_path}/legacy.db")
    Base.metadata.create_all(engine, tables=[
        model.__table__ for model in (User, LoginSession, Course, StudyGroup)
    ])
    with Session(engine) as db:
        db.add(StudyGroup(name=name, course=Course(name="Math"), description="Practice"))
        db.commit()
    initialize(engine)
    initialize(engine)
    with Session(engine) as db:
        assert list(db.scalars(select(StudyGroup.name))) == [name]
        assert groups.sessions(db, 1) == []
        assert groups.membership(db, 1, 1) is None
    engine.dispose()


@pytest.mark.parametrize("title", ["Proofs"], ids=["AC-6 AC-7 AC-8 AC-9 AC-11 persistence"])
def test_ac_6_ac_7_ac_8_ac_9_ac_11_storage(tmp_path, title):
    engine = create_engine(f"sqlite:///{tmp_path}/storage.db")
    initialize(engine)
    with Session(engine) as db:
        db.add_all([User(email=f"{i}@example.org", password_hash="unused") for i in (1, 2)])
        db.commit()
        details = GroupDetails(name=title, course="Math", description="Practice")
        item = groups.create(db, details, 1)
        group_id = item.id
        assert groups.membership(db, group_id, 1).is_owner
        assert groups.join(db, group_id, 2)
        assert not groups.join(db, group_id, 2)
        assert not groups.membership(db, group_id, 2).is_owner
        groups.update(db, item, GroupDetails(name="New", course="Math", description="Edited"))
        groups.schedule(db, StudySession(group_id=group_id, topic=title, duration=60,
                                         starts_at=datetime(2030, 1, 1), location="Library"))
    with Session(engine) as db:
        assert groups.group(db, group_id).name == "New"
        session, = groups.sessions(db, group_id)
        assert session.topic == title
    engine.dispose()


@pytest.mark.parametrize("email", ["student@example.org"], ids=["AC-1 baseline preserves user"])
def test_ac_1_baseline(tmp_path, email):
    engine = create_engine(f"sqlite:///{tmp_path}/baseline.db")
    try:
        v000_initial.upgrade(engine)
        assert set(inspect(engine).get_table_names()) == {
            "users", "login_sessions", "courses", "study_groups"
        }
        with Session(engine) as db:
            db.add(User(email=email, password_hash="unused"))
            db.commit()
        initialize(engine)
        initialize(engine)
        assert set(inspect(engine).get_table_names()) == set(Base.metadata.tables)
        with Session(engine) as db:
            assert db.scalars(select(User.email)).all() == [email]
            assert len(db.scalars(select(StudyGroup)).all()) == 2
    finally:
        engine.dispose()
