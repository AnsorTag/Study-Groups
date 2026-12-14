import json

import httpx
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.integrations.model_client import GeminiClient, suggest
from app.models import Membership
from app.repositories.database import database_engine, initialize


@pytest.mark.parametrize("user_id", [999], ids=["AC-7 orphan membership"])
def test_ac_7_membership_references_user(tmp_path, user_id):
    engine = database_engine(f"sqlite:///{tmp_path}/review.db")
    try:
        initialize(engine)
        with Session(engine) as db:
            db.add(Membership(group_id=1, user_id=user_id))
            with pytest.raises(IntegrityError):
                db.commit()
    finally:
        engine.dispose()
