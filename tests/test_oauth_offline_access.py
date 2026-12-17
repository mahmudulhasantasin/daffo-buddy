"""OAuth discovery/scope tests for ChatGPT refresh-token (offline_access) support.

ChatGPT only stores and uses a refresh token when the authorization server
advertises "offline_access" and requests it. Without it the connection dies
when the 30-minute access token expires and the user must re-approve in
Telegram on every reconnect.
"""
import asyncio
import os
import sys
from pathlib import Path

# config.py reads required env vars at import time; provide dummies first.
for _key, _val in {
    "BOT_TOKEN": "test-bot-token",
    "STORAGE_CHANNEL_ID": "123456",
    "SUPABASE_URL": "https://example.supabase.co",
    "SUPABASE_ANON_KEY": "test-anon-key",
    "SUPABASE_SERVICE_ROLE_KEY": "test-service-key",
    "JWT_SECRET": "test-jwt-secret",
    "SIGNED_URL_SECRET": "test-signed-secret",
    "PUBLIC_BASE_URL": "https://daffo-buddy.example.com",
}.items():
    os.environ.setdefault(_key, _val)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from server.oauth import provider  # noqa: E402


def _make_client():
    app = FastAPI()
    app.include_router(provider.router)
    return TestClient(app)


def test_authorization_server_advertises_offline_access():
    metadata = asyncio.run(provider.oauth_authorization_server())
    assert metadata["scopes_supported"] == ["read", "offline_access"]
    assert "refresh_token" in metadata["grant_types_supported"]


def test_protected_resource_advertises_offline_access():
    metadata = asyncio.run(provider.oauth_protected_resource())
    assert metadata["scopes_supported"] == ["read", "offline_access"]


@pytest.mark.parametrize(
    "requested, expected",
    [
        ("read", "read"),
        ("offline_access", "offline_access"),
        ("read offline_access", "read offline_access"),
        ("offline_access read", "offline_access read"),
        ("read,offline_access", "read offline_access"),
        ("read read offline_access", "read offline_access"),
        ("bogus_scope", "read"),
        ("", "read"),
        (None, "read"),
    ],
)
def test_normalize_scopes(requested, expected):
    assert provider._normalize_scopes(requested) == expected


def test_authorize_stores_normalized_scope(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        provider.repo,
        "create_oauth_session",
        lambda **kwargs: captured.update(kwargs),
    )
    response = asyncio.run(
        provider.authorize_get(
            request=None,
            state="state-1",
            code_challenge="challenge-1",
            code_challenge_method="S256",
            client_id="chatgpt-client",
            redirect_uri="https://chatgpt.example/callback",
            scope="offline_access bogus read",
        )
    )
    assert response.status_code == 200
    assert captured["scope"] == "offline_access read"


def test_refresh_grant_preserves_offline_access_scope(monkeypatch):
    saved = {}

    def fake_save(user_id, kb_id, client_id, scope, refresh_token, expires_days=30):
        saved.update(scope=scope, client_id=client_id)
        return {"id": "token-1"}

    monkeypatch.setattr(
        provider.repo,
        "validate_refresh_token",
        lambda token: {
            "id": "token-0",
            "user_id": "user-1",
            "knowledge_base_id": "kb-1",
            "scope": "read offline_access",
        },
    )
    monkeypatch.setattr(provider.repo, "revoke_refresh_token", lambda record_id: None)
    monkeypatch.setattr(provider.repo, "save_refresh_token", fake_save)

    result = asyncio.run(
        provider.token_endpoint(
            grant_type="refresh_token",
            refresh_token="old-refresh-token",
            client_id="chatgpt-client",
        )
    )

    assert result["scope"] == "read offline_access"
    assert result["refresh_token"]
    assert result["refresh_token"] != "old-refresh-token"
    assert saved["scope"] == "read offline_access"


def test_authorization_code_grant_issues_refresh_token_with_scope(monkeypatch):
    saved = {}

    def fake_save(user_id, kb_id, client_id, scope, refresh_token, expires_days=30):
        saved.update(scope=scope, user_id=user_id, kb_id=kb_id)
        return {"id": "token-1"}

    monkeypatch.setattr(
        provider.repo,
        "use_oauth_code",
        lambda code: {
            "knowledge_id": "UNI-TEST1",
            "scope": "read offline_access",
            "code_challenge": "challenge",
        },
    )
    monkeypatch.setattr(provider, "_verify_pkce", lambda verifier, challenge: True)
    monkeypatch.setattr(
        provider.repo,
        "get_knowledge_base_by_kid",
        lambda kid: {"owner_id": "user-1", "id": "kb-1"},
    )
    monkeypatch.setattr(provider.repo, "save_refresh_token", fake_save)

    result = asyncio.run(
        provider.token_endpoint(
            grant_type="authorization_code",
            code="auth-code",
            code_verifier="verifier",
            redirect_uri="https://chatgpt.example/callback",
            client_id="chatgpt-client",
        )
    )

    assert result["scope"] == "read offline_access"
    assert result["refresh_token"]
    assert saved == {
        "scope": "read offline_access",
        "user_id": "user-1",
        "kb_id": "kb-1",
    }


def test_discovery_endpoints_over_http_advertise_offline_access():
    client = _make_client()

    as_metadata = client.get("/oauth/.well-known/oauth-authorization-server")
    assert as_metadata.status_code == 200
    assert as_metadata.json()["scopes_supported"] == ["read", "offline_access"]

    pr_metadata = client.get("/oauth/.well-known/oauth-protected-resource")
    assert pr_metadata.status_code == 200
    assert pr_metadata.json()["scopes_supported"] == ["read", "offline_access"]


def test_authorize_default_scope_over_http_includes_offline_access(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        provider.repo,
        "create_oauth_session",
        lambda **kwargs: captured.update(kwargs),
    )
    client = _make_client()
    params = {
        "state": "state-1",
        "code_challenge": "challenge-1",
        "redirect_uri": "https://chatgpt.example/callback",
    }

    response = client.get("/oauth/authorize", params=params)
    assert response.status_code == 200
    assert captured["scope"] == "read offline_access"

    response = client.get(
        "/oauth/authorize", params={**params, "scope": "offline_access"}
    )
    assert response.status_code == 200
    assert captured["scope"] == "offline_access"
