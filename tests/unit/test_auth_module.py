"""Unit and API tests for scrypt hashing, HS256 JWT auth, and user management."""

from __future__ import annotations

import importlib
import json
import time
import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from _asgi_client import AsgiTestClient
from ai_lifecycle.api.dependencies import (
    get_auth_command_service,
    get_auth_query_service,
    get_jwt_user_lookup,
)
from ai_lifecycle.api.main import create_app
from ai_lifecycle.auth import (
    DuplicateUserError,
    InvalidAuthConfigError,
    InvalidCredentialsError,
    SelfModificationForbiddenError,
    UserSnapshot,
    create_access_token,
    decode_access_token,
    hash_password,
    validate_jwt_secret,
    verify_password,
)
from ai_lifecycle.auth.models import User
from ai_lifecycle.auth.schemas import UpdateUserCommand
from ai_lifecycle.auth.service import AuthCommandService
from ai_lifecycle.cli.main import main as cli_main
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.infrastructure.config import get_settings

_TEST_SECRET = "s" * 40


def _sample_user(
    *,
    user_id: uuid.UUID | None = None,
    roles: frozenset[Role] | None = None,
    is_active: bool = True,
) -> UserSnapshot:
    now = datetime.now(UTC)
    return UserSnapshot(
        id=user_id or uuid.uuid4(),
        username="alice",
        email="alice@example.com",
        display_name="Alice",
        roles=roles or frozenset({Role.ADMIN}),
        is_active=is_active,
        created_at=now,
        updated_at=now,
    )


def test_scrypt_password_hashing_and_verification() -> None:
    hashed = hash_password("StrongPass!123")
    assert hashed.startswith("scrypt$")
    assert verify_password("StrongPass!123", hashed) is True
    assert verify_password("WrongPass!123", hashed) is False
    assert verify_password("anything", "plain$bad") is False

    with pytest.raises(ValueError, match="at least 8"):
        hash_password("short")


def test_jwt_create_decode_tamper_and_expiry() -> None:
    uid = uuid.uuid4()
    token = create_access_token(
        user_id=uid,
        username="alice",
        roles=frozenset({Role.ADMIN, Role.REVIEWER}),
        secret=_TEST_SECRET,
        ttl_minutes=10,
    )
    payload = decode_access_token(token, secret=_TEST_SECRET)
    assert payload.user_id == uid
    assert payload.username == "alice"
    assert payload.roles == (Role.ADMIN, Role.REVIEWER)

    header, body, sig = token.split(".")
    tampered = f"{header}.{body}.{'A' if sig[0] != 'A' else 'B'}{sig[1:]}"
    with pytest.raises(InvalidCredentialsError, match="signature"):
        decode_access_token(tampered, secret=_TEST_SECRET)

    with pytest.raises(InvalidCredentialsError, match="signature"):
        decode_access_token(token, secret="other-" + "x" * 35)

    with pytest.raises(InvalidAuthConfigError):
        validate_jwt_secret("too-short")

    with pytest.raises(InvalidCredentialsError, match="expired"):
        expired = create_access_token(
            user_id=uid,
            username="alice",
            roles=frozenset({Role.ADMIN}),
            secret=_TEST_SECRET,
            ttl_minutes=1,
        )
        # Advance clock past token exp without mutating internal helpers
        orig_time = time.time
        try:
            time.time = lambda: orig_time() + 120
            decode_access_token(expired, secret=_TEST_SECRET)
        finally:
            time.time = orig_time


def test_auth_service_prevents_admin_self_deactivation_and_demotion() -> None:
    admin_id = uuid.uuid4()
    admin_model = User(
        id=admin_id,
        username="admin",
        email="admin@local.test",
        display_name="Admin",
        password_hash=hash_password("AdminPass123!"),
        roles=[Role.ADMIN.value],
        is_active=True,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    session = MagicMock()
    service = AuthCommandService(session)
    service._repository = MagicMock()
    service._repository.get_for_update.return_value = admin_model

    actor = ActorContext(actor_id=admin_id, roles=frozenset({Role.ADMIN}))

    with pytest.raises(SelfModificationForbiddenError):
        service.update_user(admin_id, UpdateUserCommand(is_active=False), actor)

    with pytest.raises(SelfModificationForbiddenError):
        service.update_user(admin_id, UpdateUserCommand(roles=frozenset({Role.ML_ENGINEER})), actor)


def test_jwt_mode_login_cookie_me_and_users_routes(monkeypatch: pytest.MonkeyPatch) -> None:
    user = _sample_user(roles=frozenset({Role.ADMIN, Role.ML_ENGINEER}))
    monkeypatch.setenv("AUTH_MODE", "jwt")
    monkeypatch.setenv("AUTH_JWT_SECRET", _TEST_SECRET)
    monkeypatch.setenv("AUTH_COOKIE_NAME", "ailf_access_token")
    get_settings.cache_clear()
    try:
        app = create_app()
        auth_cmd = MagicMock()
        auth_cmd.authenticate.return_value = user
        auth_cmd.create_user.return_value = user
        auth_cmd.update_user.side_effect = SelfModificationForbiddenError("cannot demote self")

        auth_query = MagicMock()
        auth_query.list_users.return_value = [user]
        auth_query.require_user.return_value = user

        current_lookup_user: dict[str, UserSnapshot | None] = {"user": user}
        app.dependency_overrides[get_auth_command_service] = lambda: auth_cmd
        app.dependency_overrides[get_auth_query_service] = lambda: auth_query
        app.dependency_overrides[get_jwt_user_lookup] = lambda: (
            lambda _uid: current_lookup_user["user"]
        )

        client = AsgiTestClient(app)

        unauth = client.get("/auth/me")
        assert unauth.status_code == 401

        login_resp = client.post(
            "/auth/login",
            json_data={"username": "alice", "password": "Password123!"},
        )
        assert login_resp.status_code == 200
        set_cookie = login_resp.headers.get("set-cookie", "")
        assert "ailf_access_token=" in set_cookie
        assert "HttpOnly" in set_cookie or "httponly" in set_cookie.lower()
        token = login_resp.json()["access_token"]

        me_cookie = client.get("/auth/me", headers={"Cookie": f"ailf_access_token={token}"})
        assert me_cookie.status_code == 200
        assert me_cookie.json()["username"] == "alice"

        me_bearer = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_bearer.status_code == 200

        current_lookup_user["user"] = _sample_user(user_id=user.id, is_active=False)
        inactive_resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert inactive_resp.status_code == 403

        current_lookup_user["user"] = user
        users_resp = client.get("/users", headers={"Authorization": f"Bearer {token}"})
        assert users_resp.status_code == 200
        assert len(users_resp.json()) == 1

        self_mod = client.request(
            "PATCH",
            f"/users/{user.id}",
            json_data={"is_active": False},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert self_mod.status_code == 403

        logout_resp = client.post("/auth/logout")
        assert logout_resp.status_code == 200
        assert "ailf_access_token=" in logout_resp.headers.get("set-cookie", "")
    finally:
        get_settings.cache_clear()


def test_cli_bootstrap_admin_and_if_missing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    created = _sample_user()
    fake_session = MagicMock()
    fake_cm = MagicMock()
    fake_cm.__enter__.return_value = fake_session
    fake_cm.__exit__.return_value = False
    fake_factory = MagicMock(return_value=fake_cm)

    fake_service = MagicMock()
    fake_service.bootstrap_admin.return_value = created

    cli_mod = importlib.import_module("ai_lifecycle.cli.main")
    monkeypatch.setattr(cli_mod, "get_session_factory", lambda: fake_factory)
    monkeypatch.setattr(cli_mod, "AuthCommandService", lambda _sess: fake_service)

    rc = cli_main(["bootstrap-admin", "--password", "SecretPass123"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "CREATED"
    assert out["username"] == "alice"

    fake_service.bootstrap_admin.side_effect = DuplicateUserError("username", "admin")
    rc2 = cli_main(["bootstrap-admin", "--password", "SecretPass123", "--if-missing"])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["status"] == "EXISTS"
