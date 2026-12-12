from datetime import datetime, timedelta, timezone

import jwt


class AccessTokens:
    lifetime = timedelta(minutes=30)
    _issuer = "cityscope"
    _audience = "cityscope-api"
    _algorithm = "HS256"

    def __init__(self, secret: str) -> None:
        if len(secret.encode("utf-8")) < 32:
            raise ValueError("CITYSCOPE_AUTH_SECRET must be at least 32 bytes")
        self._secret = secret

    def issue(self, user_id: str) -> str:
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {
                "sub": user_id,
                "iat": now,
                "exp": now + self.lifetime,
                "iss": self._issuer,
                "aud": self._audience,
            },
            self._secret,
            algorithm=self._algorithm,
        )

    def read_subject(self, token: str) -> str | None:
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                issuer=self._issuer,
                audience=self._audience,
                options={"require": ["sub", "iat", "exp", "iss", "aud"]},
            )
        except jwt.InvalidTokenError:
            return None
        return claims["sub"]
