from dataclasses import dataclass, field


@dataclass(frozen=True)
class User:
    id: str
    username: str
    password_hash: str = field(repr=False)
