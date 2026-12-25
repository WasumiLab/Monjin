"""Who may use an endpoint. main.py asks for a login on every router except the open one."""

import functools
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, Header, Request, Response
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.exceptions import NotAllowedError, NotSignedInError, OtherAccountError
from app.models import LoginSession, UserAccount
from app.services import account_service

Db = Annotated[Session, Depends(get_db)]


class Route(APIRoute):
    """Gives the database connection back as soon as the endpoint has returned. FastAPI checks the answer
    in a second thread before it closes `db`. With many requests at once, all threads would wait for a
    connection, and the requests that hold them would wait for a thread."""

    def __init__(self, path: str, endpoint: Callable[..., Any], **kwargs: Any) -> None:
        @functools.wraps(endpoint)
        def run(*args: Any, **values: Any) -> Any:
            try:
                return endpoint(*args, **values)
            finally:
                if "db" in values:
                    values["db"].close()

        super().__init__(path, run, **kwargs)


def _cookie_name() -> str:
    # The database's name, or signing in to the demo would end the login of the real website.
    # With __Host-, a browser takes the cookie only over https, and no neighbouring subdomain can set it.
    return f"__Host-{settings.db_name}" if settings.https else settings.db_name


def cookie(request: Request) -> str | None:
    return request.cookies.get(_cookie_name())


def set_cookie(response: Response, secret: str, stays: bool) -> None:
    # Without an end date, the browser drops it when it closes.
    lasts = int(account_service.STAYS_FOR.total_seconds()) if stays else None
    response.set_cookie(
        _cookie_name(), secret, max_age=lasts, httponly=True, samesite="strict", secure=settings.https
    )


def clear_cookie(response: Response) -> None:
    response.delete_cookie(_cookie_name(), httponly=True, samesite="strict", secure=settings.https)


def current_login(request: Request, response: Response, db: Db) -> LoginSession:
    secret = cookie(request)
    login, extended = account_service.current_login(db, secret) if secret else (None, False)
    if secret is None or login is None:
        raise NotSignedInError("Sign in first.")
    if extended:
        set_cookie(response, secret, login.stays)
    return login


Login = Annotated[LoginSession, Depends(current_login)]


def signed_in(login: Login, x_monjin_account: Annotated[str | None, Header()] = None) -> UserAccount:
    """Every page names the account it was loaded for. After a sign-in with another one in a second tab,
    the first tab would otherwise save into the wrong account."""
    if x_monjin_account != str(login.user_id):
        raise OtherAccountError("Another account is signed in now. Load the page again.")
    return login.user


User = Annotated[UserAccount, Depends(signed_in)]


def admin(user: User) -> UserAccount:
    if not user.is_admin:
        raise NotAllowedError("Only an admin can do this.")
    return user


Admin = Annotated[UserAccount, Depends(admin)]
