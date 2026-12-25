"""Links for whoever runs Monjin, made in the terminal instead of on a page.

python -m app.account_links          the link for the first account, if there is none (scripts/dev.sh)
python -m app.account_links <name>   a link for a new password, when no admin can sign in any more
"""

import sys

from app.core.db import session_maker
from app.daos import account_dao
from app.services import account_service


def main(args: list[str]) -> None:
    with session_maker() as db:
        if args:
            user = account_dao.by_name(db, args[0].lower())
            if user is None:
                sys.exit(f"There is no account named {args[0]}.")
            link = account_service.reset_link(db, user)
            until = f"{link.expires_at.astimezone():%d %b, %H:%M}"
            print(f"Set a new password for {user.name} here. The link works once, until {until}:")
            print(f"  {link.url}")
        elif first := account_service.invite_first(db):
            print("There is no account yet. Create yours here once the website runs. The link works once:")
            print(f"  {first.url}")


if __name__ == "__main__":
    main(sys.argv[1:])
