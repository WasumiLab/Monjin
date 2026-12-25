import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field
from pydantic_core import PydanticCustomError

NAME = r"[a-z0-9_-]{2,32}"


def _lowercase(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


def _allowed_name(value: str) -> str:
    # Pydantic's own message would show the pattern, and it puts "Value error" before that of a ValueError.
    if not re.fullmatch(NAME, value):
        raise PydanticCustomError("name", "A name has 2 to 32 characters: a to z, 0 to 9, _ and -")
    return value


NewName = Annotated[str, BeforeValidator(_lowercase), AfterValidator(_allowed_name)]
Password = Annotated[str, Field(max_length=200)]
NewPassword = Annotated[str, Field(min_length=10, max_length=200)]


class SignInIn(BaseModel):
    # Not checked against the rules for a name: a wrong one gets the same answer as a wrong password.
    name: Annotated[str, BeforeValidator(_lowercase), Field(max_length=200)]
    password: Password
    stay: bool = False


class JoinIn(BaseModel):
    secret: str = Field(max_length=200)
    name: NewName
    password: NewPassword
    stay: bool = False


class ResetIn(BaseModel):
    secret: str = Field(max_length=200)
    password: NewPassword


class SignOutIn(BaseModel):
    """`login`: end only this one. Without it, whatever this browser is signed in to. The website sends none
    when its note is damaged. Refusing that would keep the note, and with it block the browser for good."""

    login: int | None = None


class PasswordIn(BaseModel):
    current: Password
    new: NewPassword


class AccountOut(BaseModel):
    """`login` names this browser's login. It opens nothing by itself."""

    id: int
    name: str
    is_admin: bool
    login: int


class InvitationIn(BaseModel):
    makes_admin: bool = False
    # Asked for again when the link makes an admin.
    password: Password | None = None


class ConfirmIn(BaseModel):
    password: Password


class LinkOut(BaseModel):
    """The only time the link is shown: the database keeps just a hash of its secret. `id` is the row's."""

    id: int
    url: str
    expires_at: datetime


class InvitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    makes_admin: bool
    created_at: datetime
    expires_at: datetime


class ListedAccountOut(BaseModel):
    """What an admin sees of an account. Nothing about its learning."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    created_at: datetime
