"""The ngris sign-in's calls (A3; his "auth.ngris.com only for ours").

The ``auth`` calls whose routes moved to the ngris sign-in, and every ``sso``
call, go to ``signin_base_url``: https://auth.ngris.com/v1 with our API
(https://api.ngris.com/v1), the API's own address with any other, or what the
caller sets. ``generate_token`` (/auth/token) stays on the API.
"""

from __future__ import annotations

from urllib.parse import urlsplit

import pytest
import respx

from ngris import AsyncNgris, Ngris
from ngris._config import DEFAULT_SIGNIN_BASE_URL, NgrisConfig

OURS = "https://api.ngris.com/v1"
SIGNIN = "https://auth.ngris.com/v1"
OTHER = "https://api.example.test"
KEY = "ngris_test_key"
CFG = "0190a1b2-c3d4-7e5f-8a9b-0c1d2e3f4a5b"
USER = "019a0000-1111-7222-8333-444455556666"

_USER = {"id": 7, "uuid": USER, "username": "alice", "email": "alice@example.com", "role": "user"}
_SIGNED_IN = {"success": True, "access_token": "jwt", "expires_in": 86400, "user": _USER}
_CONFIG = {"uuid": CFG, "email_domain": "acme.test", "provider_type": "oidc", "client_id": "c", "status": "active"}

# Every moved call: (method, path, the call, the answer).
_MOVED = [
    ("POST", "/auth/login", lambda c: c.auth.login("alice", "pw"), _SIGNED_IN),
    ("POST", "/auth/mfa", lambda c: c.auth.mfa_verify(mfa_challenge_token="mct", token="123456"), _SIGNED_IN),
    ("POST", "/auth/forgot-password", lambda c: c.auth.forgot_password("alice@example.com"), {}),
    ("POST", "/auth/reset-password", lambda c: c.auth.reset_password("t", "new-password-1"), {}),
    ("GET", "/auth/verify-email", lambda c: c.auth.verify_email("vt"), {}),
    ("POST", "/auth/resend-verification", lambda c: c.auth.resend_verification(), {}),
    ("GET", "/sso/config", lambda c: c.sso.list(), [_CONFIG]),
    ("POST", "/sso/config", lambda c: c.sso.create({"email_domain": "acme.test"}), _CONFIG),
    ("GET", f"/sso/config/{CFG}", lambda c: c.sso.get(CFG), _CONFIG),
    ("PUT", f"/sso/config/{CFG}", lambda c: c.sso.update(CFG, {"scopes": "openid"}), _CONFIG),
    ("DELETE", f"/sso/config/{CFG}", lambda c: c.sso.delete(CFG), {}),
    ("POST", f"/sso/config/{CFG}/test", lambda c: c.sso.test(CFG), {"success": True}),
]


def _client(base_url: str, **kw: object) -> Ngris:
    return Ngris(api_key=KEY, base_url=base_url, max_retries=0, http2=False, **kw)


# The tests run on respx's default router (@respx.mock), where a call to any address not mocked fails
# (assert_all_mocked is on): a call to the wrong host can't pass.
def _route(method: str, base: str, path: str, answer: object) -> respx.Route:
    # By scheme, host and path, so a query string (verify_email's token) matches too.
    u = urlsplit(base)
    return respx.route(method=method, scheme=u.scheme, host=u.hostname, path=u.path.rstrip("/") + path).respond(
        200, json=answer
    )


@pytest.mark.parametrize(("method", "path", "call", "answer"), _MOVED, ids=[f"{m} {p}" for m, p, _, _ in _MOVED])
@respx.mock
def test_with_our_api_the_moved_calls_go_to_the_signin(method: str, path: str, call, answer) -> None:
    route = _route(method, SIGNIN, path, answer)
    with _client(OURS) as c:
        call(c)
    assert route.call_count == 1
    assert route.calls.last.request.headers["X-API-Key"] == KEY


@pytest.mark.parametrize(("method", "path", "call", "answer"), _MOVED, ids=[f"{m} {p}" for m, p, _, _ in _MOVED])
@respx.mock
async def test_with_our_api_the_async_client_sends_the_moved_calls_to_the_signin(
    method: str, path: str, call, answer
) -> None:
    route = _route(method, SIGNIN, path, answer)
    async with AsyncNgris(api_key=KEY, base_url=OURS, max_retries=0, http2=False) as c:
        await call(c)
    assert route.call_count == 1
    assert route.calls.last.request.headers["X-API-Key"] == KEY


@respx.mock
def test_generate_token_stays_on_the_api() -> None:
    route = respx.post(f"{OURS}/auth/token").respond(200, json={"token": "ngk_x", "key": "ngk_x"})
    with _client(OURS) as c:
        c.auth.generate_token()
    assert route.call_count == 1


@pytest.mark.parametrize(("method", "path", "call", "answer"), _MOVED, ids=[f"{m} {p}" for m, p, _, _ in _MOVED])
@respx.mock
def test_with_another_api_the_moved_calls_stay_there(method: str, path: str, call, answer) -> None:
    route = _route(method, OTHER, path, answer)
    with _client(OTHER) as c:
        call(c)
    assert route.call_count == 1


@respx.mock
def test_an_explicit_signin_base_url_wins() -> None:
    route = respx.get("https://signin.example.test/v1/sso/config").respond(200, json=[])
    with _client(OTHER, signin_base_url="https://signin.example.test/v1/") as c:
        c.sso.list()
    assert route.call_count == 1


@respx.mock
async def test_the_async_client_follows_the_same_rule() -> None:
    signin = respx.get(f"{SIGNIN}/sso/config").respond(200, json=[])
    login = respx.post(f"{SIGNIN}/auth/login").respond(200, json=_SIGNED_IN)
    token = respx.post(f"{OURS}/auth/token").respond(200, json={"token": "ngk_x", "key": "ngk_x"})
    async with AsyncNgris(api_key=KEY, base_url=OURS, max_retries=0, http2=False) as c:
        await c.sso.list()
        await c.auth.login("alice", "pw")
        await c.auth.generate_token()
    assert (signin.call_count, login.call_count, token.call_count) == (1, 1, 1)


def test_the_setting_follows_the_api_address(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NGRIS_BASE_URL", raising=False)
    assert NgrisConfig(api_key="k").signin_base_url == DEFAULT_SIGNIN_BASE_URL == SIGNIN
    assert NgrisConfig(api_key="k", base_url=OURS + "/").signin_base_url == SIGNIN
    assert NgrisConfig(api_key="k", base_url=OTHER).signin_base_url == OTHER
    assert NgrisConfig(api_key="k", base_url=OTHER, signin_base_url="https://s.test/v1").signin_base_url == (
        "https://s.test/v1"
    )
    monkeypatch.setenv("NGRIS_BASE_URL", "https://api.staging.example/v1")
    assert NgrisConfig(api_key="k").signin_base_url == "https://api.staging.example/v1"
