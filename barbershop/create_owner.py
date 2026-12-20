"""Create the owner account from the command line.

Run with:  python -m barbershop.create_owner
There is deliberately no API endpoint for this: nobody can make themselves owner.
"""

from getpass import getpass

from sqlalchemy.orm import Session

from barbershop.auth import AuthService
from barbershop.database import create_db_engine


def main() -> None:
    email = input("Owner email: ")
    password = getpass("Password (hidden while typing): ")
    with Session(create_db_engine()) as session:
        user = AuthService(session).create_owner(email, password)
        session.commit()
        print(f"Owner account created with id {user.id}.")


if __name__ == "__main__":
    main()
