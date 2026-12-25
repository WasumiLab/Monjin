from fastapi import APIRouter, Depends

from app.core.time import utcnow
from app.daos import account_dao
from app.models import Invitation, UserAccount
from app.routers.access import Admin, Db, Route, admin
from app.schemas.account import ConfirmIn, InvitationIn, InvitationOut, LinkOut, ListedAccountOut
from app.services import account_service

router = APIRouter(prefix="/admin", tags=["admin"], route_class=Route, dependencies=[Depends(admin)])


@router.get("/invitations", response_model=list[InvitationOut])
def invitations(db: Db) -> list[Invitation]:
    return account_dao.open_invitations(db, utcnow())


@router.post("/invitations")
def invite(db: Db, user: Admin, data: InvitationIn) -> LinkOut:
    return account_service.invite(db, user, data)


@router.delete("/invitations/{invitation_id}", status_code=204)
def revoke(db: Db, invitation_id: int) -> None:
    account_service.revoke_invitation(db, invitation_id)


@router.get("/accounts", response_model=list[ListedAccountOut])
def accounts(db: Db) -> list[UserAccount]:
    return account_dao.accounts(db)


@router.post("/accounts/{user_id}/reset-link")
def reset_link(db: Db, user: Admin, user_id: int, data: ConfirmIn) -> LinkOut:
    return account_service.reset_link_for(db, user, user_id, data.password)
