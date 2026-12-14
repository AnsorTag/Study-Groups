import json
import os
import runpy
import secrets
import subprocess
import sys
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.model_client import GeminiClient
from app.main import create_app
from app.models import Membership, StudyGroup, StudySession, User
from app.services import tools

GROUP = {"name": "Study circle", "course": "Algebra", "description": "Work in pairs"}
SESSION = {"topic": "Matrices", "starts_at": "2030-01-02T10:00", "duration": 30,
           "location": "Room 42", "agenda": "Bring notes"}


def login(client, email):
    account = {"email": email, "password": secrets.token_hex()}
    assert client.post("/register", data=account).status_code == 200
    assert client.post("/login", data=account).status_code == 200
    return client.cookies["session"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/groups.db")
    monkeypatch.delenv("MCP_TOKEN", raising=False)
    app = create_app()
    app.state.model_client = Mock(spec=GeminiClient)
    with TestClient(app) as browser:
        yield browser


@pytest.fixture
def group(client):
    login(client, "owner@example.org")
    response = client.post("/groups", data=GROUP)
    assert response.status_code == 200
    return response.url.path


@pytest.mark.parametrize("name", ["New name"], ids=["AC-6 create AC-9 edit"])
def test_ac_6_ac_9_owner(client, group, name):
    assert "the owner" in client.get(group).text
    response = client.post(group + "/edit", data=dict(GROUP, name=name, course="Geometry"))
    assert name in response.text
    with Session(client.app.state.engine) as db:
        item = db.get(StudyGroup, int(group.split("/")[-1]))
        assert (item.name, item.course.name) == (name, "Geometry")
        member, = db.scalars(select(Membership))
        assert member.group_id == item.id and member.is_owner
    assert client.post("/groups", data=dict(GROUP, name="  ")).status_code == 422
    assert client.post("/groups/999/join").status_code == 404
    client.post("/logout")
    assert client.post("/groups", data=GROUP).status_code == 401


@pytest.mark.parametrize("topic", ["Matrices"], ids=["AC-7 AC-8 AC-10 AC-11 AC-12 permissions"])
def test_ac_7_ac_8_ac_10_ac_11_ac_12_membership(client, group, topic):
    assert client.post(group + "/sessions", data=dict(SESSION, duration=0)).status_code == 422
    assert topic in client.post(group + "/sessions", data=SESSION).text
    login(client, "student@example.org")
    assert topic not in client.get(group).text
    assert client.get(group + "/sessions").status_code == 403
    assert client.post(group + "/edit", data=dict(GROUP, name="Changed")).status_code == 403
    assert "a member" in client.post(group + "/join").text
    assert client.post(group + "/join").status_code == 409
    assert topic in client.get(group + "/sessions").text
    for action in ("sessions", "agenda", "edit"):
        payload = dict(GROUP, name="Changed") if action == "edit" else SESSION
        assert client.post(group + "/" + action, data=payload).status_code == 403
    client.app.state.model_client.generate.assert_not_called()
    with Session(client.app.state.engine) as db:
        assert len(list(db.scalars(select(Membership)))) == 2
        item, = db.scalars(select(StudySession))
        assert (item.topic, item.duration, item.location) == (topic, 30, "Room 42")
        assert db.get(StudyGroup, item.group_id).name == GROUP["name"]


@pytest.mark.parametrize("valid", [True, False], ids=["AC-13 editable", "AC-14 manual fallback"])
def test_ac_13_ac_14_draft(client, group, valid):
    fake = client.app.state.model_client.generate
    fake.return_value = '{"activities":[{"activity":"Compare solutions","minutes":30}]}' if valid else '{}'
    response = client.post(group + "/agenda", data=SESSION)
    fake.assert_called_once_with("Algebra", "Matrices", 30)
    assert response.status_code == 200
    assert ("Compare solutions" if valid else "default agenda") in response.text
    assert "Matrices" not in client.get(group).text
    assert "Edited draft" in client.post(group + "/sessions", data=dict(SESSION, agenda="Edited draft")).text


@pytest.mark.parametrize("email", ["OWNER@example.org"], ids=["AC-15 local identity safeguards only"])
def test_ac_15_local_identity(client, email):
    # Exercise 4 must also test Google's callback and verified linking.
    login(client, "owner@example.org")
    client.post("/logout")
    forged = {"email": email, "password": secrets.token_hex(), "email_verified": "true",
              "provider": "google"}
    assert client.post("/login", data=forged).status_code == 401
    assert client.post("/register", data=forged).status_code == 409
    assert client.get("/groups").status_code == 401
    with Session(client.app.state.engine) as db:
        assert list(db.scalars(select(User.email))) == ["owner@example.org"]


@pytest.fixture
def call(monkeypatch):
    monkeypatch.setattr(sys, "path", sys.path.copy())
    handle = runpy.run_path("mcp-server/server.py")["handle"]

    def invoke(name, **args):
        return handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": name, "arguments": args}})["result"]
    return invoke


@pytest.mark.parametrize("tool", ["list_groups", "join_group", "list_sessions"],
                         ids=["AC-17 discovery", "AC-17 join", "AC-17 sessions"])
def test_ac_17_token(client, call, monkeypatch, tool):
    args = {} if tool == "list_groups" else {"group_id": 1}
    for token in (None, "invalid"):
        if token:
            monkeypatch.setenv("MCP_TOKEN", token)
        result = call(tool, **args)
        assert result["isError"] and "Sign in" in result["content"][0]["text"]


@pytest.mark.parametrize("tool", ["join_group"], ids=["AC-16 AC-18 HTTP and MCP parity"])
def test_ac_16_ac_18_tools(client, group, call, monkeypatch, tool):
    client.post(group + "/sessions", data=SESSION)
    token = login(client, "mcp@example.org")
    monkeypatch.setenv("MCP_TOKEN", token)
    gid = int(group.split("/")[-1])
    listed = json.loads(call("list_groups")["content"][0]["text"])
    assert dict(GROUP, id=gid) in listed
    assert client.get(group + "/sessions").status_code == 403
    assert call("list_sessions", group_id=gid)["isError"]
    assert call(tool, group_id=True)["isError"]
    assert call("list_groups", token=token)["isError"]
    assert not call(tool, group_id=gid)["isError"]
    assert call(tool, group_id=gid)["isError"]
    assert client.post(group + "/join").status_code == 409
    assert "Matrices" in client.get(group + "/sessions").text
    assert "Matrices" in call("list_sessions", group_id=gid)["content"][0]["text"]
    client.post("/logout")
    assert call("list_groups")["isError"]
    with pytest.raises(ValueError):
        tools.call("unknown", token)


@pytest.mark.parametrize("tool", ["list_groups"], ids=["AC-16 stdio"])
def test_ac_16_stdio(client, group, tool):
    message = {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": tool}, "id": 42}
    proc = subprocess.run([sys.executable, "mcp-server/server.py"], text=True, timeout=15,
                          input=json.dumps(message) + "\n", capture_output=True, check=True,
                          env=dict(os.environ, MCP_TOKEN=client.cookies["session"]))
    response = json.loads(proc.stdout)
    assert response["id"] == 42 and GROUP["name"] in response["result"]["content"][0]["text"]


@pytest.mark.parametrize("endpoint", ["join", "sessions", "edit", "agenda"],
                         ids=["AC-5 join", "AC-5 schedule", "AC-5 edit", "AC-5 generate"])
def test_ac_5_anonymous_writes(client, endpoint):
    payload = GROUP if endpoint == "edit" else SESSION
    assert client.post(f"/groups/1/{endpoint}", data=payload).status_code == 401
    client.app.state.model_client.generate.assert_not_called()
    with Session(client.app.state.engine) as db:
        assert db.scalar(select(Membership)) is None
        assert db.scalar(select(StudySession)) is None
        assert db.get(StudyGroup, 1).name == "Query Club"


@pytest.mark.parametrize("role", ["owner", "member"], ids=["AC-11 owner UI", "AC-12 member UI"])
def test_ac_11_ac_12_schedule_controls(client, group, role):
    if role == "member":
        login(client, "member@example.org")
        assert client.post(group + "/join").status_code == 200
    listing = client.get("/groups").text
    page = client.get(group).text
    if role == "owner":
        assert f'href="{group}#schedule"' in listing
        assert '<article id="schedule">' in page
        assert f'action="{group}/sessions" method="post"' in page
        assert f'formnovalidate formaction="{group}/agenda"' in page
        assert 'name="starts_at" required' in page and 'name="location" required' in page
    else:
        assert "#schedule" not in listing
        assert "Only the group owner" in page
        assert 'name="starts_at"' not in page
        assert client.post(group + "/agenda", data={"topic": "Test", "duration": 30}).status_code == 403
        client.app.state.model_client.generate.assert_not_called()


@pytest.mark.parametrize("failure", [False, True], ids=["AC-13 draft before scheduling", "AC-14 draft timeout"])
def test_ac_13_ac_14_partial_draft(client, group, failure):
    generate = client.app.state.model_client.generate
    if failure:
        generate.side_effect = TimeoutError
    else:
        generate.return_value = '{"activities":[{"activity":"Compare proofs","minutes":45}]}'
    payload = {"topic": "Induction", "duration": 45, "starts_at": "", "location": ""}
    response = client.post(group + "/agenda", data=payload)
    assert response.status_code == 200
    generate.assert_called_once_with("Algebra", "Induction", 45)
    expected = "Review and practice the topic" if failure else "Compare proofs"
    assert f'45 min — {expected}</textarea>' in response.text
    assert ('role="alert"' if failure else 'role="status"') in response.text
    assert client.post(group + "/sessions", data=payload).status_code == 422
    assert "Induction" not in client.get(group).text
    for changes in ({"topic": " "}, {"duration": 0}):
        invalid = client.post(group + "/agenda", data=payload | changes)
        assert invalid.status_code == 422
        assert "Enter a topic" in invalid.text
    generate.assert_called_once()
    complete = payload | {"starts_at": SESSION["starts_at"], "location": "Lab A"}
    preview = client.post(group + "/agenda", data=complete)
    assert 'value="Lab A"' in preview.text and 'value="2030-01-02T10:00"' in preview.text
    saved = client.post(group + "/sessions", data=complete | {"agenda": "Edited agenda"})
    assert saved.status_code == 200 and "Edited agenda" in saved.text


@pytest.mark.parametrize("view", ["mine", "discover"], ids=["AC-4 my groups", "AC-7 discover"])
def test_ac_4_ac_7_group_views(client, group, view):
    assert "Create Group" in client.get("/groups?view=create").text
    page = client.get("/groups", params={"view": view}).text
    if view == "mine":
        assert GROUP["name"] in page and "Owner" in page
        assert "Query Club" not in page
        assert "No upcoming sessions" in page
    else:
        assert GROUP["name"] not in page
        assert "Query Club" in page and "Join Group" in page


@pytest.mark.parametrize("path", ["/groups"], ids=["AC-12 member-only upcoming sessions"])
def test_ac_12_upcoming(client, group, path):
    for year in (2000, 2095, 2090):
        data = dict(SESSION, topic=f"Revision {year}", starts_at=f"{year}-03-01T10:00")
        assert client.post(group + "/sessions", data=data).status_code == 200
    assert "Past sessions" in client.get(group).text
    assert "Revision 2000" not in client.get(path).text
    login(client, "peer@example.org")
    assert "Revision" not in client.get(path).text
    client.post(group + "/join")
    page = client.get(path).text
    assert "Member" in page and "Revision 2000" not in page
    assert page.index("Revision 2090") < page.index("Revision 2095")
    assert group + "#session-" in page
    assert "Revision" not in client.get("/groups?view=discover").text


@pytest.mark.parametrize("group_id", [2**63], ids=["AC-4 out-of-range group"])
def test_ac_4_group_id_range(client, group, group_id):
    assert client.get(f"/groups/{group_id}").status_code == 404
