from fastapi import APIRouter, Request, Response

from app.models import LoginSession
from app.routers.access import Db, Login, Route, clear_cookie, cookie, set_cookie
from app.schemas.account import AccountOut, JoinIn, PasswordIn, ResetIn, SignInIn, SignOutIn
from app.services import account_service

# For people who are not signed in, and for a page that doesn't know yet who is.
open_router = APIRouter(prefix="/auth", tags=["auth"], route_class=Route)
router = APIRouter(prefix="/auth", tags=["auth"], route_class=Route)


def _account(login: LoginSession) -> AccountOut:
    return AccountOut(id=login.user.id, name=login.user.name, is_admin=login.user.is_admin, login=login.id)


@open_router.get("/me")
def me(login: Login) -> AccountOut:
    return _account(login)


@open_router.post("/sign-in")
def sign_in(request: Request, response: Response, db: Db, data: SignInIn) -> AccountOut:
    login, secret = account_service.sign_in(db, data, cookie(request))
    set_cookie(response, secret, login.stays)
    return _account(login)


@open_router.post("/sign-out", status_code=204)
def sign_out(request: Request, response: Response, db: Db, data: SignOutIn) -> None:
    secret = cookie(request)
    if secret and account_service.sign_out(db, secret, data.login):
        clear_cookie(response)


@open_router.post("/join")
def join(request: Request, response: Response, db: Db, data: JoinIn) -> AccountOut:
    login, secret = account_service.join(db, data, cookie(request))
    set_cookie(response, secret, login.stays)
    return _account(login)


@open_router.post("/reset", status_code=204)
def reset(db: Db, data: ResetIn) -> None:
    account_service.reset_password(db, data)


@router.put("/password", status_code=204)
def change_password(response: Response, db: Db, login: Login, data: PasswordIn) -> None:
    set_cookie(response, account_service.change_password(db, login, data), login.stays)
