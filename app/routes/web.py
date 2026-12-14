from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Form, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.schemas import Credentials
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
    response = RedirectResponse("/groups", 303)
    response.set_cookie("session", token, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https", max_age=students.SESSION_SECONDS)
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
    return templates.TemplateResponse(request, "groups.html", {"groups": items},
                                      headers={"Cache-Control": "no-store"})
