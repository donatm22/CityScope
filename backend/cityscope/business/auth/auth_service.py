from secrets import token_urlsafe
from typing import Protocol

from .access_tokens import AccessTokens
from .passwords import password_hasher
from .user import User


class UserLookup(Protocol):
    def find_by_username(self, username: str) -> User | None: ...

    def find_by_id(self, user_id: str) -> User | None: ...


class AuthService:
    """Authenticate credentials and resolve bearer tokens to current users."""

    def __init__(self, users: UserLookup, tokens: AccessTokens) -> None:
        self._users = users
        self._tokens = tokens
        # Run a password check for unknown usernames as well.
        self._dummy_hash = password_hasher.hash(token_urlsafe(32))

    def login(self, username: str, password: str) -> str | None:
        user = self._users.find_by_username(username)
        password_hash = user.password_hash if user is not None else self._dummy_hash
        verified = password_hasher.verify(password, password_hash)
        if not verified or user is None:
            return None
        return self._tokens.issue(user.id)

    def authenticate(self, token: str) -> User | None:
        subject = self._tokens.read_subject(token)
        if subject is None:
            return None
        return self._users.find_by_id(subject)
