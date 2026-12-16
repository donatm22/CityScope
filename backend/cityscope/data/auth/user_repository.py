import sqlite3
from collections.abc import Callable
from contextlib import closing
from uuid import uuid4

from cityscope.business.auth.user import User

_SCHEMA = """
CREATE TABLE IF NOT EXISTS auth_users (
    id TEXT PRIMARY KEY NOT NULL,
    username TEXT NOT NULL,
    username_key TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
)
"""


class UsernameTakenError(ValueError):
    """An account already uses this username."""


class UserRepository:
    def __init__(self, connect: Callable[[], sqlite3.Connection]) -> None:
        self._connect = connect

    def create_tables(self) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute(_SCHEMA)

    def add(self, username: str, password_hash: str) -> User:
        user = User(uuid4().hex, username.strip(), password_hash)
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                INSERT INTO auth_users (id, username, username_key, password_hash)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(username_key) DO NOTHING
                """,
                (user.id, user.username, user.username.casefold(), user.password_hash),
            )
            if cursor.rowcount == 0:
                raise UsernameTakenError("Username is already in use")
        return user

    def find_by_username(self, username: str) -> User | None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT id, username, password_hash FROM auth_users WHERE username_key = ?",
                (username.strip().casefold(),),
            ).fetchone()
        return User(*row) if row is not None else None

    def find_by_id(self, user_id: str) -> User | None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT id, username, password_hash FROM auth_users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return User(*row) if row is not None else None
