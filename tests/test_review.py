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


@pytest.mark.parametrize("reason", ["MAX_TOKENS", "SAFETY", "STOP"],
                         ids=["AC-14 incomplete", "AC-14 blocked", "AC-13 complete"])
def test_ac_13_ac_14_finish_reason(reason):
    def respond(request):
        text = json.dumps({"activities": [{"activity": "Read notes", "minutes": 15}]})
        return httpx.Response(200, json={"candidates": [
            {"finishReason": reason, "content": {"parts": [{"text": text}]}}
        ]})

    client = GeminiClient("fake", "mock", httpx.MockTransport(respond))
    agenda, fallback = suggest(client, "Math", "Proofs", 15)
    assert fallback == (reason != "STOP")
    expected = "Review and practice the topic" if fallback else "Read notes"
    assert agenda.editable_text() == f"15 min — {expected}"
