from collections.abc import Awaitable, Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr, StringConstraints

from cityscope.business.auth.auth_service import AuthService
from cityscope.business.auth.passwords import PASSWORD_MAX_LENGTH, USERNAME_MAX_LENGTH

_bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=USERNAME_MAX_LENGTH)
    ]
    password: SecretStr = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class CurrentUserResponse(BaseModel):
    id: str
    username: str


class AuthRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        handle = super().get_route_handler()

        async def handle_without_credential_echo(request: Request) -> Response:
            try:
                return await handle(request)
            except RequestValidationError:
                # Validation details can contain raw passwords or the request body.
                raise HTTPException(422, "Invalid login request") from None

        return handle_without_credential_echo


class AuthController:
    def __init__(self, auth: AuthService | None) -> None:
        self._auth = auth
        self.router = APIRouter(prefix="/api/auth", tags=["auth"], route_class=AuthRoute)
        self.router.add_api_route("/login", self.login, methods=["POST"])
        self.router.add_api_route("/me", self.require_user, methods=["GET"])

    def login(self, request: LoginRequest, response: Response) -> LoginResponse:
        token = self._service().login(request.username, request.password.get_secret_value())
        if token is None:
            raise HTTPException(
                401, "Invalid username or password", headers={"WWW-Authenticate": "Bearer"}
            )
        response.headers["Cache-Control"] = "no-store"
        return LoginResponse(access_token=token)

    def require_user(
        self,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    ) -> CurrentUserResponse:
        if credentials is not None:
            user = self._service().authenticate(credentials.credentials)
            if user is not None:
                return CurrentUserResponse(id=user.id, username=user.username)
        raise HTTPException(
            401, "Invalid or missing access token", headers={"WWW-Authenticate": "Bearer"}
        )

    def _service(self) -> AuthService:
        if self._auth is None:
            raise HTTPException(503, "Authentication is unavailable")
        return self._auth
