from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Form, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.integrations.google import ProviderError
from app.repositories.database import healthy
from app.services import google
from app.schemas import AgendaDraft, Credentials, GroupDetails, SessionDetails
from app.services import groups as group_service
from app.services import students

router = APIRouter(default_response_class=HTMLResponse)
templates = Jinja2Templates(directory="app/templates")


def database(request: Request):
    with Session(request.app.state.engine) as db:
        yield db


Database = Annotated[Session, Depends(database)]
Login = Annotated[Credentials, Form()]
Token = Annotated[str | None, Cookie(alias="session")]


def auth_page(request: Request, error: str = "", status: int = 200):
    return templates.TemplateResponse(
        request, "auth.html",
        {"register": request.url.path == "/register", "error": error},
        status_code=status,
    )


async def invalid_form(request: Request, exc: RequestValidationError):
    if request.url.path.endswith("/agenda"):
        return error_page(request, "Enter a topic and a duration of 1–1440 minutes to generate an agenda.", 422)
    if request.url.path.startswith("/groups"):
        return error_page(request, "Check the required fields, date and duration (1–1440 minutes).", 422)
    return auth_page(request, "Enter a valid email address and a password.", 422)


@router.get("/")
def home(session: Token = None):
    return RedirectResponse("/groups" if session else "/login", 303)


@router.get("/register")
@router.get("/login")
def show_form(request: Request):
    return auth_page(request)


@router.post("/register")
def register(request: Request, db: Database, credentials: Login):
    try:
        students.register(db, credentials)
    except students.DuplicateEmail:
        return auth_page(request, "This email is already registered.", 409)
    except ValueError as exc:
        return auth_page(request, str(exc), 422)
    return RedirectResponse("/login?registered=1", 303)


@router.post("/login")
def login(request: Request, db: Database, credentials: Login):
    try:
        token = students.sign_in(db, credentials)
    except students.AuthenticationRequired:
        return auth_page(request, "Incorrect email or password.", 401)
    return signed_in(request, token)


def signed_in(request: Request, token: str):
    response = RedirectResponse("/groups", 303)
    response.set_cookie("session", token, httponly=True, samesite="lax",
                        secure=request.app.state.production or request.url.scheme == "https", max_age=students.SESSION_SECONDS)
    return response


@router.post("/logout")
def logout(db: Database, session: Token = None):
    if session:
        students.sign_out(db, session)
    response = RedirectResponse("/login", 303)
    response.delete_cookie("session")
    return response


@router.get("/groups")
def groups(request: Request, db: Database, session: Token = None):
    try:
        items = students.list_groups(db, session)
    except students.AuthenticationRequired:
        return auth_page(request, "Sign in to view study groups.", 401)
    discover = request.query_params.get("view") == "discover"
    mine = {item.id: item for item in items if item.viewer_is_member}
    return templates.TemplateResponse(request, "groups.html", {
        "discover": discover, "mine": mine,
        "available": [item for item in items if not item.viewer_is_member],
        "upcoming": group_service.upcoming(db, session) if mine and not discover else [],
    })


@router.get("/account")
def account(request: Request, db: Database, session: Token = None):
    email, connected = students.account_info(db, session)
    return templates.TemplateResponse(request, "account.html", {
        "email": email, "connected": connected,
    })


def error_page(request: Request, message: str, status: int):
    return templates.TemplateResponse(request, "error.html", {"error": message}, status_code=status)


async def group_error(request: Request, exc: group_service.GroupError):
    codes = {group_service.UnknownGroup: 404, group_service.Forbidden: 403,
             group_service.AlreadyJoined: 409}
    return error_page(request, str(exc), codes[type(exc)])


async def unauthorized(request: Request, exc: students.AuthenticationRequired):
    return auth_page(request, "Sign in to view study groups.", 401)


GroupForm = Annotated[GroupDetails, Form()]
SessionForm = Annotated[SessionDetails, Form()]


@router.post("/groups")
def create_group(db: Database, details: GroupForm, session: Token = None):
    item = group_service.create_group(db, session, details)
    return RedirectResponse(f"/groups/{item.id}", 303)


@router.get("/groups/{group_id}")
def group_page(request: Request, db: Database, group_id: int, session: Token = None):
    item, member = group_service.group_details(db, session, group_id)
    sessions = group_service.list_sessions(db, session, group_id) if member else []
    return templates.TemplateResponse(request, "group.html", {
        "group": item, "member": member, "sessions": sessions,
        "now": datetime.now(UTC).replace(tzinfo=None),
    }, headers={"Cache-Control": "no-store"})


@router.post("/groups/{group_id}/join")
def join_group(db: Database, group_id: int, session: Token = None):
    group_service.join_group(db, session, group_id)
    return RedirectResponse(f"/groups/{group_id}", 303)


@router.post("/groups/{group_id}/edit")
def edit_group(db: Database, group_id: int, details: GroupForm, session: Token = None):
    group_service.edit_group(db, session, group_id, details)
    return RedirectResponse(f"/groups/{group_id}", 303)


@router.get("/groups/{group_id}/sessions")
def list_sessions(request: Request, db: Database, group_id: int, session: Token = None):
    items = group_service.list_sessions(db, session, group_id)
    return templates.TemplateResponse(request, "sessions.html", {
        "sessions": items, "group_id": group_id, "now": datetime.now(UTC).replace(tzinfo=None),
    }, headers={"Cache-Control": "no-store"})


@router.post("/groups/{group_id}/sessions")
def schedule(db: Database, group_id: int, details: SessionForm, session: Token = None):
    group_service.schedule(db, session, group_id, details)
    return RedirectResponse(f"/groups/{group_id}", 303)


@router.post("/groups/{group_id}/agenda")
def draft(request: Request, db: Database, group_id: int,
          details: Annotated[AgendaDraft, Form()], session: Token = None):
    agenda, fallback = group_service.generate_agenda(
        db, session, group_id, details, request.app.state.model_client
    )
    return templates.TemplateResponse(request, "draft.html", {
        "group_id": group_id, "details": details, "agenda": agenda.editable_text(),
        "fallback": fallback,
    }, headers={"Cache-Control": "no-store"})


@router.get("/health", response_class=PlainTextResponse)
def health(db: Database):
    return PlainTextResponse("ok") if healthy(db) else PlainTextResponse("unavailable", 503)


def authorize(request: Request, db: Session, token=None, password=None):
    try:
        url, verifier = google.start(db, request.app.state.google, token, password)
    except students.AuthenticationRequired:
        return error_page(request, "Check your password and sign in again.", 401)
    except ProviderError:
        return auth_page(request, "Google sign-in is unavailable. Use email and password.", 503)
    response = RedirectResponse(url, 303)
    response.set_cookie("oauth_flow", verifier, max_age=google.FLOW_SECONDS,
                        path="/auth/google/callback", httponly=True, samesite="lax",
                        secure=request.app.state.production or request.url.scheme == "https")
    return response


@router.post("/auth/google")
def google_login(request: Request, db: Database):
    return authorize(request, db)


@router.post("/auth/google/link")
def google_link(request: Request, db: Database, password: Annotated[str, Form()], session: Token = None):
    return authorize(request, db, session, password)


@router.get("/auth/google/callback")
def google_callback(request: Request, db: Database, session: Token = None,
                    oauth_flow: Annotated[str, Cookie()] = "", code: str = "", state: str = "",
                    error: str = ""):
    try:
        token = google.finish(db, request.app.state.google, state, oauth_flow,
                              "" if error else code, session)
        response = signed_in(request, token)
    except google.LinkRequired:
        response = auth_page(request, "Sign in with your password, then open Account and choose Link Google account. "
                                      "A different Google account cannot replace an existing link.", 409)
    except (students.AuthenticationRequired, ProviderError):
        response = auth_page(request, "Google sign-in failed or expired. Please try again.", 401)
    response.delete_cookie("oauth_flow", path="/auth/google/callback")
    return response
