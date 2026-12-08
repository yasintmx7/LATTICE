import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import httpx
from fastapi import Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .config import Settings
from .db import Database
from .errors import AppError
from .models import AuthSession, LocalIdentity, Membership, Profile, Workspace, new_id
from .schemas import AuthInput
from .security import SecretBox, csrf_token, digest, password_hash, password_matches

COOKIE = "lattice_session"


@dataclass(frozen=True)
class Principal:
    user_id: str
    session_id: str
    token: str


class AuthService:
    def __init__(self, settings: Settings, database: Database):
        self.settings, self.database = settings, database
        self.box = SecretBox(settings.secret_key.get_secret_value())
        # Constant work even when an email does not exist; local development adapter only.
        self.dummy_hash = password_hash(secrets.token_urlsafe(32))

    def origin(self, request: Request):
        if request.headers.get("origin") not in self.settings.allowed_origins:
            raise AppError("ORIGIN_DENIED", "This application origin is not allowed", 403)
        if request.headers.get("x-lattice-client") != "web":
            raise AppError("CLIENT_HEADER_REQUIRED", "Use the authorized application client", 403)

    async def supabase(self, path: str, *, data: dict | None = None, token: str | None = None, method="POST"):
        headers = {"apikey": self.settings.supabase_anon_key.get_secret_value()}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            async with httpx.AsyncClient(timeout=10, follow_redirects=False, trust_env=False) as client:
                response = await client.request(
                    method,
                    self.settings.supabase_url.rstrip("/") + "/auth/v1/" + path,
                    json=data,
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            raise AppError(
                "AUTH_UNAVAILABLE", "Identity service is temporarily unavailable", 503, retryable=True
            ) from exc
        if response.status_code >= 400:
            raise AppError(
                "AUTH_FAILED",
                "Authentication could not be completed; check credentials and email confirmation",
                401,
            )
        return response.json() if response.content else {}

    async def sign_in(self, data: AuthInput, response: Response, signup: bool):
        email = str(data.email).lower()
        user_id = None
        tokens = None
        if self.settings.auth_mode == "supabase":
            tokens = await self.supabase(
                "signup" if signup else "token?grant_type=password",
                data={"email": email, "password": data.password.get_secret_value()},
            )
            if not tokens.get("access_token"):
                if signup:
                    return {"authenticated": False, "email_confirmation_required": True}
                raise AppError("AUTH_FAILED", "Identity service did not establish a session", 401)
            user = await self.supabase("user", token=tokens["access_token"], method="GET")
            user_id = str(UUID(user["id"]))
            if not user.get("email") or user["email"].lower() != email:
                raise AppError("AUTH_FAILED", "Identity validation failed", 401)
        token = secrets.token_urlsafe(48)
        now = datetime.now(UTC)
        try:
            async with self.database.session("lattice_auth") as db:
                profile = await db.scalar(select(Profile).where(Profile.email == email))
                if self.settings.auth_mode == "local":
                    if signup:
                        if profile:
                            raise AppError(
                                "AUTH_FAILED", "Account could not be created with these details", 409
                            )
                        user_id = new_id()
                    else:
                        identity = (
                            await db.scalar(select(LocalIdentity).where(LocalIdentity.user_id == profile.id))
                            if profile
                            else None
                        )
                        valid = password_matches(
                            data.password.get_secret_value(),
                            identity.password_hash if identity else self.dummy_hash,
                        )
                        if not profile or not identity or not valid:
                            raise AppError("AUTH_FAILED", "Invalid email or password", 401)
                        user_id = profile.id
                elif profile and profile.id != user_id:
                    raise AppError(
                        "AUTH_CONFLICT", "Account identity does not match the existing profile", 409
                    )
                if not profile:
                    profile = Profile(id=user_id, email=email, display_name=data.display_name)
                    db.add(profile)
                    await db.flush()
                    if self.settings.auth_mode == "local":
                        db.add(
                            LocalIdentity(
                                user_id=user_id, password_hash=password_hash(data.password.get_secret_value())
                            )
                        )
                    workspace = Workspace(id=new_id(), owner_id=user_id)
                    db.add(workspace)
                    await db.flush()
                    db.add(Membership(workspace_id=workspace.id, user_id=user_id, role="owner"))
                session_id = new_id()
                db.add(
                    AuthSession(
                        id=session_id,
                        user_id=user_id,
                        token_hash=digest(token),
                        encrypted_tokens=self.box.encrypt(tokens, session_id) if tokens else None,
                        expires_at=now + timedelta(hours=self.settings.session_hours),
                        upstream_expires_at=now + timedelta(seconds=tokens.get("expires_in", 3600))
                        if tokens
                        else None,
                    )
                )
        except IntegrityError as exc:
            raise AppError("AUTH_CONFLICT", "Account could not be created; please sign in", 409) from exc
        response.set_cookie(
            COOKIE,
            token,
            httponly=True,
            secure=self.settings.environment == "production",
            samesite="lax",
            max_age=self.settings.session_hours * 3600,
            path="/v1",
        )
        return {
            "authenticated": True,
            "csrf_token": csrf_token(self.settings.secret_key.get_secret_value(), token),
        }

    async def principal(self, request: Request, *, mutation: bool = False) -> Principal:
        token = request.cookies.get(COOKIE, "")
        if not token or len(token) > 150:
            raise AppError("AUTH_REQUIRED", "Sign in to access your private workspace", 401)
        if mutation:
            self.origin(request)
            if not hmac.compare_digest(
                request.headers.get("x-csrf-token", ""),
                csrf_token(self.settings.secret_key.get_secret_value(), token),
            ):
                raise AppError("CSRF_REJECTED", "Session verification failed; reload and retry", 403)
        async with self.database.session("lattice_auth") as db:
            session = await db.scalar(
                select(AuthSession).where(AuthSession.token_hash == digest(token)).with_for_update()
            )
            if not session or session.revoked_at or session.expires_at <= datetime.now(UTC):
                raise AppError("AUTH_REQUIRED", "Your session has expired; sign in again", 401)
            if (
                self.settings.auth_mode == "supabase"
                and session.upstream_expires_at
                and session.upstream_expires_at <= datetime.now(UTC) + timedelta(seconds=30)
            ):
                old = self.box.decrypt(session.encrypted_tokens, session.id)
                refreshed = await self.supabase(
                    "token?grant_type=refresh_token", data={"refresh_token": old["refresh_token"]}
                )
                user = await self.supabase("user", token=refreshed["access_token"], method="GET")
                if user.get("id") != session.user_id:
                    raise AppError("AUTH_REQUIRED", "Identity refresh failed", 401)
                session.encrypted_tokens = self.box.encrypt(refreshed, session.id)
                session.upstream_expires_at = datetime.now(UTC) + timedelta(
                    seconds=refreshed.get("expires_in", 3600)
                )
            return Principal(session.user_id, session.id, token)

    async def logout(self, principal: Principal, response: Response):
        async with self.database.session("lattice_auth") as db:
            session = await db.get(AuthSession, principal.session_id)
            if session:
                session.revoked_at = datetime.now(UTC)
                session.encrypted_tokens = None
        response.delete_cookie(
            COOKIE,
            path="/v1",
            httponly=True,
            secure=self.settings.environment == "production",
            samesite="lax",
        )
