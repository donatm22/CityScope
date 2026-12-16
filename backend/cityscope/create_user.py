import argparse
import warnings
from getpass import GetPassWarning, getpass

from cityscope.business.auth.passwords import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    password_hasher,
)
from cityscope.data.auth import UsernameTakenError, UserRepository
from cityscope.data.database import Database


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a CityScope login account")
    parser.add_argument("username")
    args = parser.parse_args()

    username = args.username.strip()
    if not 1 <= len(username) <= USERNAME_MAX_LENGTH or not username.isprintable():
        parser.error(f"Username must be printable and 1–{USERNAME_MAX_LENGTH} characters")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            password = getpass("Password: ")
            confirmation = getpass("Confirm password: ")
    except (EOFError, GetPassWarning):
        parser.error("A terminal with hidden password entry is required")

    if password != confirmation:
        parser.error("Passwords do not match")
    if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
        parser.error(f"Password must be {PASSWORD_MIN_LENGTH}–{PASSWORD_MAX_LENGTH} characters")

    users = UserRepository(Database.from_environment().connect)
    users.create_tables()
    try:
        users.add(username, password_hasher.hash(password))
    except UsernameTakenError as error:
        parser.error(str(error))
    print("CityScope account created")


if __name__ == "__main__":
    main()
