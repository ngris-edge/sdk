"""Route-contract tests covering all 28 Letter S Python SDK (v0.4.2) repairs."""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from ngris import (
    AsyncNgris,
    Ngris,
    WebhookSignatureError,
    __version__,
    connect,
    kill_all,
    parse_event,
    verify_signature,
)
from ngris._tunnel import _AGENT_BINARY_CANDIDATES, _PUBLIC_URL_PATTERN
from ngris.models.regions_plans import Addon, Plan
from ngris.models.sso import SSOConfig

BASE = "https://api.example.test"
SIGNIN = "https://auth.example.test"
KEY = "ngk_test_key"

EP_UUID = "11111111-1111-1111-1111-111111111111"
PROV_UUID = "22222222-2222-2222-2222-222222222222"
ACCT_UUID = "33333333-3333-3333-3333-333333333333"
TMPL_UUID = "44444444-4444-4444-4444-444444444444"
RULE_UUID = "55555555-5555-5555-5555-555555555555"
SSO_UUID = "66666666-6666-6666-6666-666666666666"
POL_A = "77777777-7777-7777-7777-777777777777"
POL_B = "88888888-8888-8888-8888-888888888888"


def _sync() -> Ngris:
    return Ngris(api_key=KEY, base_url=BASE, signin_base_url=SIGNIN)


def _async() -> AsyncNgris:
    return AsyncNgris(api_key=KEY, base_url=BASE, signin_base_url=SIGNIN)


def test_version_is_0_4_0() -> None:
    assert __version__ == "0.4.2"


# ── 1A-1..1A-7: Broken/crashing HTTP calls (sync + async) ──────────────────


@respx.mock
def test_1a_1_certificates_upload_sync() -> None:
    route = respx.post(f"{BASE}/certificates/self").respond(
        200, json={"ok": True, "domain_uuid": EP_UUID, "domain_status": "active"}
    )
    with _sync() as c:
        out = c.certificates.upload({"domain_uuid": EP_UUID, "cert": "PEM", "key": "KEY"})
    assert route.called
    assert out == {"ok": True, "domain_uuid": EP_UUID, "domain_status": "active"}


@respx.mock
async def test_1a_1_certificates_upload_async() -> None:
    respx.post(f"{BASE}/certificates/self").respond(
        200, json={"ok": True, "domain_uuid": EP_UUID, "domain_status": "active"}
    )
    async with _async() as c:
        out = await c.certificates.upload({"domain_uuid": EP_UUID, "cert": "PEM", "key": "KEY"})
    assert out["domain_status"] == "active"


@respx.mock
def test_1a_2_domains_create_202_sync() -> None:
    payload = {
        "ok": True,
        "uuid": EP_UUID,
        "status": "pending_dns",
        "provisioning_mode": "manual",
        "message": "Add CNAME record",
        "cert_method": "http01",
    }
    respx.post(f"{BASE}/domains/self").respond(202, json=payload)
    with _sync() as c:
        out = c.domains.create({"name": "shop.example.com", "cert_method": "http01"})
    assert out["uuid"] == EP_UUID
    assert out["status"] == "pending_dns"


@respx.mock
async def test_1a_2_domains_create_202_async() -> None:
    respx.post(f"{BASE}/domains/self").respond(202, json={"ok": True, "uuid": EP_UUID, "status": "pending_dns"})
    async with _async() as c:
        out = await c.domains.create({"name": "shop.example.com"})
    assert out["ok"] is True


@respx.mock
def test_1a_3_users_get_usage_nested_sync() -> None:
    live_usage = {
        "account_uuid": ACCT_UUID,
        "plan": "team",
        "limits": {"max_endpoints": 50, "bandwidth_limit": 5000000000},
        "current": {"endpoints": 3, "ephemeral_endpoints": 1, "tunnels": 2, "bandwidth_used": 1024, "requests_used": 9},
        "totals": {"bandwidth": 9999, "requests": 42},
        "period": {"start": "2026-12-01T00:00:00Z", "end": "2027-01-01T00:00:00Z"},
        "exceeded": {"endpoints": False, "bandwidth": False},
        "percent_used": {"endpoints": 6.0},
    }
    respx.get(f"{BASE}/account/usage").respond(200, json=live_usage)
    with _sync() as c:
        u = c.users.get_usage()
    assert u.account_uuid == ACCT_UUID
    assert u.plan == "team"
    assert u.current is not None and u.current["requests_used"] == 9
    assert u.totals is not None and u.totals["requests"] == 42


@respx.mock
async def test_1a_3_users_get_usage_nested_async() -> None:
    respx.get(f"{BASE}/account/usage").respond(200, json={"account_uuid": ACCT_UUID, "plan": "pro", "totals": {}})
    async with _async() as c:
        u = await c.users.get_usage()
    assert u.plan == "pro"


@respx.mock
def test_1a_4_billing_list_invoices_envelope_and_bare_list() -> None:
    inv1 = {
        "id": "in_101",
        "number": "INV-101",
        "amount_due": 2000,
        "amount_paid": 2000,
        "currency": "usd",
        "status": "paid",
        "created": 1700000000,
    }
    inv2 = {
        "id": "in_102",
        "number": "INV-102",
        "amount_due": 3000,
        "amount_paid": 3000,
        "currency": "usd",
        "status": "paid",
        "created": 1700000100,
    }
    seen_params: list[tuple[str | None, str | None]] = []

    def _reply(req: httpx.Request) -> httpx.Response:
        p = req.url.params.get("page")
        ps = req.url.params.get("page_size")
        seen_params.append((p, ps))
        if p == "1":
            return httpx.Response(200, json={"invoices": [inv1], "total": 2, "page": 1, "page_size": 100})
        return httpx.Response(200, json={"invoices": [inv2], "total": 2, "page": 2, "page_size": 100})

    respx.get(f"{BASE}/billing/invoices").mock(side_effect=_reply)
    with _sync() as c:
        invoices = c.billing.list_invoices()
    assert [i.id for i in invoices] == ["in_101", "in_102"]
    assert seen_params == [("1", "100"), ("2", "100")]


@respx.mock
def test_1a_4_billing_list_invoices_bare_empty_list() -> None:
    route = respx.get(f"{BASE}/billing/invoices").respond(200, json=[])
    with _sync() as c:
        assert c.billing.list_invoices() == []
    assert len(route.calls) == 1


@respx.mock
async def test_1a_4_billing_list_invoices_async() -> None:
    inv1 = {"id": "in_201", "amount_due": 1000, "amount_paid": 1000, "currency": "usd", "status": "paid", "created": 1}
    inv2 = {"id": "in_202", "amount_due": 1000, "amount_paid": 1000, "currency": "usd", "status": "paid", "created": 2}
    seen_params: list[tuple[str | None, str | None]] = []

    def _reply(req: httpx.Request) -> httpx.Response:
        p = req.url.params.get("page")
        ps = req.url.params.get("page_size")
        seen_params.append((p, ps))
        if p == "1":
            return httpx.Response(200, json={"invoices": [inv1], "total": 2, "page": 1, "page_size": 100})
        return httpx.Response(200, json={"invoices": [inv2], "total": 2, "page": 2, "page_size": 100})

    respx.get(f"{BASE}/billing/invoices").mock(side_effect=_reply)
    async with _async() as c:
        invoices = await c.billing.list_invoices()
    assert [i.id for i in invoices] == ["in_201", "in_202"]
    assert seen_params == [("1", "100"), ("2", "100")]


@respx.mock
def test_support_list_tickets_walks_all_pages_when_server_caps_at_50() -> None:
    pages = {
        "1": [{"uuid": f"t-{i}"} for i in range(50)],
        "2": [{"uuid": f"t-{i}"} for i in range(50, 100)],
        "3": [{"uuid": f"t-{i}"} for i in range(100, 120)],
        "4": [],
    }
    seen_params: list[tuple[str | None, str | None]] = []

    def _reply(req: httpx.Request) -> httpx.Response:
        p = req.url.params.get("page")
        ps = req.url.params.get("page_size")
        seen_params.append((p, ps))
        return httpx.Response(200, json=pages.get(p or "1", []))

    respx.get("https://support.ngris.com/api/support/tickets").mock(side_effect=_reply)
    with _sync() as c:
        tickets = c.support.list_tickets()
    assert len(tickets) == 120
    assert tickets[0]["uuid"] == "t-0" and tickets[-1]["uuid"] == "t-119"
    assert seen_params == [("1", "200"), ("2", "200"), ("3", "200"), ("4", "200")]


@respx.mock
async def test_support_list_tickets_walks_all_pages_when_server_caps_at_50_async() -> None:
    pages = {
        "1": [{"uuid": f"t-{i}"} for i in range(50)],
        "2": [{"uuid": f"t-{i}"} for i in range(50, 100)],
        "3": [{"uuid": f"t-{i}"} for i in range(100, 115)],
        "4": [],
    }
    seen_params: list[tuple[str | None, str | None]] = []

    def _reply(req: httpx.Request) -> httpx.Response:
        p = req.url.params.get("page")
        ps = req.url.params.get("page_size")
        seen_params.append((p, ps))
        return httpx.Response(200, json=pages.get(p or "1", []))

    respx.get("https://support.ngris.com/api/support/tickets").mock(side_effect=_reply)
    async with _async() as c:
        tickets = await c.support.list_tickets()
    assert len(tickets) == 115
    assert tickets[0]["uuid"] == "t-0" and tickets[-1]["uuid"] == "t-114"
    assert seen_params == [("1", "200"), ("2", "200"), ("3", "200"), ("4", "200")]


@respx.mock
def test_support_list_tickets_stops_on_repeated_page() -> None:
    route = respx.get("https://support.ngris.com/api/support/tickets").respond(
        200, json=[{"uuid": "t-1"}, {"uuid": "t-2"}]
    )
    with _sync() as c:
        tickets = c.support.list_tickets()
    assert [t["uuid"] for t in tickets] == ["t-1", "t-2"]
    assert len(route.calls) == 2


@respx.mock
async def test_support_list_tickets_stops_on_repeated_page_async() -> None:
    route = respx.get("https://support.ngris.com/api/support/tickets").respond(
        200, json=[{"uuid": "t-1"}, {"uuid": "t-2"}]
    )
    async with _async() as c:
        tickets = await c.support.list_tickets()
    assert [t["uuid"] for t in tickets] == ["t-1", "t-2"]
    assert len(route.calls) == 2


@respx.mock
def test_support_list_tickets_keeps_unseen_when_ticket_arrives_between_pages() -> None:
    # A new ticket arrives between page 1 and page 2, shifting t-2 to slot 0 of page 2.
    pages = {
        "1": [{"uuid": "t-1"}, {"uuid": "t-2"}],
        "2": [{"uuid": "t-2"}, {"uuid": "t-3"}],
        "3": [],
    }
    route = respx.get("https://support.ngris.com/api/support/tickets").mock(
        side_effect=lambda req: httpx.Response(200, json=pages.get(req.url.params.get("page") or "1", []))
    )
    with _sync() as c:
        tickets = c.support.list_tickets()
    assert [t["uuid"] for t in tickets] == ["t-1", "t-2", "t-3"]
    assert len(route.calls) == 3


@respx.mock
async def test_support_list_tickets_keeps_unseen_when_ticket_arrives_between_pages_async() -> None:
    pages = {
        "1": [{"uuid": "t-1"}, {"uuid": "t-2"}],
        "2": [{"uuid": "t-2"}, {"uuid": "t-3"}],
        "3": [],
    }
    route = respx.get("https://support.ngris.com/api/support/tickets").mock(
        side_effect=lambda req: httpx.Response(200, json=pages.get(req.url.params.get("page") or "1", []))
    )
    async with _async() as c:
        tickets = await c.support.list_tickets()
    assert [t["uuid"] for t in tickets] == ["t-1", "t-2", "t-3"]
    assert len(route.calls) == 3


@respx.mock
def test_support_list_tickets_handles_same_second_tie_across_boundary() -> None:
    same_ts = "2026-12-30T16:00:00Z"
    pages = {
        "1": [
            {"uuid": "t-0", "updated_at": "2026-12-30T16:05:00Z"},
            {"uuid": "t-a", "updated_at": same_ts},
        ],
        "2": [
            {"uuid": "t-a", "updated_at": same_ts},
            {"uuid": "t-b", "updated_at": same_ts},
            {"uuid": "t-c", "updated_at": "2026-12-30T15:59:00Z"},
        ],
        "3": [],
    }
    route = respx.get("https://support.ngris.com/api/support/tickets").mock(
        side_effect=lambda req: httpx.Response(200, json=pages.get(req.url.params.get("page") or "1", []))
    )
    with _sync() as c:
        tickets = c.support.list_tickets()
    assert [t["uuid"] for t in tickets] == ["t-0", "t-a", "t-b", "t-c"]
    assert len(route.calls) == 3


@respx.mock
async def test_support_list_tickets_handles_same_second_tie_across_boundary_async() -> None:
    same_ts = "2026-12-30T16:00:00Z"
    pages = {
        "1": [
            {"uuid": "t-0", "updated_at": "2026-12-30T16:05:00Z"},
            {"uuid": "t-a", "updated_at": same_ts},
        ],
        "2": [
            {"uuid": "t-a", "updated_at": same_ts},
            {"uuid": "t-b", "updated_at": same_ts},
            {"uuid": "t-c", "updated_at": "2026-12-30T15:59:00Z"},
        ],
        "3": [],
    }
    route = respx.get("https://support.ngris.com/api/support/tickets").mock(
        side_effect=lambda req: httpx.Response(200, json=pages.get(req.url.params.get("page") or "1", []))
    )
    async with _async() as c:
        tickets = await c.support.list_tickets()
    assert [t["uuid"] for t in tickets] == ["t-0", "t-a", "t-b", "t-c"]
    assert len(route.calls) == 3


@respx.mock
def test_1a_5_billing_portal_reads_portal_url() -> None:
    respx.post(f"{BASE}/billing/portal").respond(200, json={"portal_url": "https://billing.example.test/sess"})
    with _sync() as c:
        p = c.billing.portal()
    assert p.url == "https://billing.example.test/sess"
    assert p.portal_url == "https://billing.example.test/sess"


@respx.mock
def test_1a_6_billing_checkout_direct_charge_fields() -> None:
    respx.post(f"{BASE}/billing/checkout").respond(
        200,
        json={
            "success": True,
            "action": "upgraded",
            "status": "active",
            "subscription_id": "sub_123",
            "requires_action": False,
            "message": "Plan updated",
        },
    )
    with _sync() as c:
        res = c.billing.checkout(plan="team", interval="monthly")
    assert res.success is True
    assert res.action == "upgraded"
    assert res.subscription_id == "sub_123"
    assert res.message == "Plan updated"


@respx.mock
def test_1a_7_endpoint_oauth_toggle_provider_sends_enabled_sync() -> None:
    seen: list[dict[str, Any]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(json.loads(req.content))
        return httpx.Response(200, json={"ok": True, "enabled": seen[-1]["enabled"]})

    respx.put(f"{BASE}/endpoints/{EP_UUID}/oauth/providers/{PROV_UUID}/toggle").mock(side_effect=handler)
    with _sync() as c:
        assert c.endpoint_oauth.toggle_provider(EP_UUID, PROV_UUID, True)["enabled"] is True
        assert c.endpoint_oauth.toggle_provider(EP_UUID, PROV_UUID, False)["enabled"] is False
    assert seen == [{"enabled": True}, {"enabled": False}]


@respx.mock
async def test_1a_7_endpoint_oauth_toggle_provider_async() -> None:
    route = respx.put(f"{BASE}/endpoints/{EP_UUID}/oauth/providers/{PROV_UUID}/toggle").respond(
        200, json={"ok": True, "enabled": True}
    )
    async with _async() as c:
        out = await c.endpoint_oauth.toggle_provider(EP_UUID, PROV_UUID, True)
    assert out["enabled"] is True
    assert json.loads(route.calls.last.request.content) == {"enabled": True}


# ── 1A-8: Webhook signature verification with sha256= prefix ──────────────


def test_1a_8_verify_signature_accepts_live_sha256_prefix_and_bare_hex() -> None:
    body = b'{"event":"alert.fired","timestamp":"2099-01-01T00:00:00Z","data":{"id":"1"}}'
    secret = "whsec_live_test"
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

    verify_signature(body, f"sha256={digest}", secret)
    verify_signature(body, digest, secret)
    event = parse_event(body, f"sha256={digest}", secret, max_age_seconds=None)
    assert event["event"] == "alert.fired"

    with pytest.raises(WebhookSignatureError):
        verify_signature(body, f"sha256={'0' * 64}", secret)
    with pytest.raises(WebhookSignatureError):
        verify_signature(body, f"sha256={digest.upper()}", secret)


# ── 1A-9..1A-12: Tunnel wrapper fixes ─────────────────────────────────────


def test_1a_9_and_1a_10_binary_candidates_and_url_pattern() -> None:
    assert _AGENT_BINARY_CANDIDATES[0] == "ngris"
    assert "ngris-agent" in _AGENT_BINARY_CANDIDATES
    assert "easytunnel-agent" in _AGENT_BINARY_CANDIDATES

    for line, want in [
        ("🔁 localhost:8080 -> https://demo.ngris.dev (HTTP/1.1)", "https://demo.ngris.dev"),
        ("🔁 localhost:5432 -> tcp://edge.ngris.dev:20001 (TCP)", "tcp://edge.ngris.dev:20001"),
        ("🔁 localhost:5353 -> udp://edge.ngris.dev:25565 (UDP)", "udp://edge.ngris.dev:25565"),
        ("🌐 Public URL: https://solo.ngris.dev (HTTP/1.1)", "https://solo.ngris.dev"),
    ]:
        m = _PUBLIC_URL_PATTERN.search(line)
        assert m is not None, f"failed to match {line!r}"
        assert m.group(1) == want


@respx.mock
def test_1a_12_kill_all_closes_active_tunnels(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    respx.post(f"{BASE}/keys/auth").respond(200, json={"uuid": "tok-1", "token": "SECRET"})
    respx.delete(f"{BASE}/keys/auth/tok-1").respond(204)

    fake = tmp_path / "fake-ngris"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import time\n"
        "print('🔁 localhost:8080 -> https://live.ngris.dev (HTTP/1.1)', flush=True)\n"
        "time.sleep(30)\n"
    )
    fake.chmod(0o755)
    monkeypatch.setenv("NGRIS_AGENT_BIN", str(fake))

    t = connect(8080, api_key=KEY, base_url=BASE, timeout=5.0)
    assert t.is_alive()
    kill_all()
    assert not t.is_alive()


# ── 1B-1..1B-8: Envelope unwrapping (16 sync+async list methods + presets) ─


@respx.mock
def test_1b_1_to_8_list_envelopes_unwrapped_sync() -> None:
    respx.get(f"{BASE}/keys/api").respond(200, json={"items": [{"uuid": "k1"}], "total": 1})
    respx.get(f"{BASE}/keys/auth").respond(200, json={"items": [{"uuid": "t1"}], "total": 1})
    respx.get(f"{BASE}/certificates/self").respond(200, json={"items": [{"uuid": "c1"}], "total": 1})
    respx.get(f"{BASE}/client-cas").respond(200, json={"items": [{"uuid": "ca1"}], "total": 1})
    respx.get(f"{BASE}/dedicated-ips").respond(200, json={"items": [{"uuid": "ip1"}], "total": 1})
    respx.get(f"{BASE}/dedicated-ips/requests").respond(200, json={"items": [{"uuid": "r1"}], "total": 1})
    respx.get(f"{BASE}/domains/available").respond(200, json={"items": [{"name": "ngris.dev"}], "total": 1})
    respx.get(f"{BASE}/domains/self/{EP_UUID}/dns-records").respond(200, json={"records": [{"id": "rec1"}]})
    respx.get(f"{BASE}/endpoints/{EP_UUID}/oauth/providers").respond(200, json={"providers": [{"uuid": PROV_UUID}]})
    respx.get(f"{BASE}/oauth/presets").respond(200, json={"google": {"auth_url": "https://accounts.google.com"}})
    respx.get(f"{BASE}/firewall/policies").respond(200, json={"policies": [{"uuid": POL_A}]})
    respx.get(f"{BASE}/firewall/rate-limits").respond(200, json={"rules": [{"uuid": RULE_UUID}], "pagination": {}})
    respx.get(f"{BASE}/plans").respond(200, json={"items": [{"slug": "team"}]})
    respx.get(f"{BASE}/regions").respond(200, json={"items": [{"slug": "eu-central"}]})
    respx.get(f"{BASE}/addons").respond(200, json={"items": [{"key": "dedicated_ip"}]})
    respx.get(f"{BASE}/tunnels").respond(200, json={"items": [{"uuid": "tun1"}], "total": 1})

    with _sync() as c:
        assert c.api_keys.list_api_keys() == [{"uuid": "k1"}]
        assert c.api_keys.list_auth_tokens() == [{"uuid": "t1"}]
        assert c.certificates.list() == [{"uuid": "c1"}]
        assert c.client_cas.list() == [{"uuid": "ca1"}]
        assert c.dedicated_ips.list() == [{"uuid": "ip1"}]
        assert c.dedicated_ips.list_requests() == [{"uuid": "r1"}]
        assert c.domains.list_available() == [{"name": "ngris.dev"}]
        assert c.domains.list_dns_records(EP_UUID) == [{"id": "rec1"}]
        assert c.endpoint_oauth.list_providers(EP_UUID) == [{"uuid": PROV_UUID}]
        assert c.endpoint_oauth.get_presets() == {"google": {"auth_url": "https://accounts.google.com"}}
        assert c.firewall.list_policies() == [{"uuid": POL_A}]
        assert c.firewall.list_rate_limits() == [{"uuid": RULE_UUID}]
        assert c.regions.list_plans() == [{"slug": "team"}]
        assert c.regions.list_regions() == [{"slug": "eu-central"}]
        assert c.regions.list_addons() == [{"key": "dedicated_ip"}]
        assert c.tunnels.list() == [{"uuid": "tun1"}]


@respx.mock
async def test_1b_1_to_8_list_envelopes_unwrapped_async() -> None:
    respx.get(f"{BASE}/keys/api").respond(200, json={"items": [{"uuid": "k1"}]})
    respx.get(f"{BASE}/keys/auth").respond(200, json={"items": [{"uuid": "t1"}]})
    respx.get(f"{BASE}/certificates/self").respond(200, json={"items": [{"uuid": "c1"}]})
    respx.get(f"{BASE}/client-cas").respond(200, json={"items": [{"uuid": "ca1"}]})
    respx.get(f"{BASE}/dedicated-ips").respond(200, json={"items": [{"uuid": "ip1"}]})
    respx.get(f"{BASE}/dedicated-ips/requests").respond(200, json={"items": [{"uuid": "r1"}]})
    respx.get(f"{BASE}/domains/available").respond(200, json={"items": [{"name": "ngris.dev"}]})
    respx.get(f"{BASE}/domains/self/{EP_UUID}/dns-records").respond(200, json={"records": [{"id": "rec1"}]})
    respx.get(f"{BASE}/endpoints/{EP_UUID}/oauth/providers").respond(200, json={"providers": [{"uuid": PROV_UUID}]})
    respx.get(f"{BASE}/oauth/presets").respond(200, json={"github": {"auth_url": "https://github.com"}})
    respx.get(f"{BASE}/firewall/policies").respond(200, json={"policies": [{"uuid": POL_A}]})
    respx.get(f"{BASE}/firewall/rate-limits").respond(200, json={"rules": [{"uuid": RULE_UUID}]})
    respx.get(f"{BASE}/plans").respond(200, json={"items": [{"slug": "team"}]})
    respx.get(f"{BASE}/regions").respond(200, json={"items": [{"slug": "eu-central"}]})
    respx.get(f"{BASE}/addons").respond(200, json={"items": [{"key": "dedicated_ip"}]})
    respx.get(f"{BASE}/tunnels").respond(200, json={"items": [{"uuid": "tun1"}]})

    async with _async() as c:
        assert await c.api_keys.list_api_keys() == [{"uuid": "k1"}]
        assert await c.api_keys.list_auth_tokens() == [{"uuid": "t1"}]
        assert await c.certificates.list() == [{"uuid": "c1"}]
        assert await c.client_cas.list() == [{"uuid": "ca1"}]
        assert await c.dedicated_ips.list() == [{"uuid": "ip1"}]
        assert await c.dedicated_ips.list_requests() == [{"uuid": "r1"}]
        assert await c.domains.list_available() == [{"name": "ngris.dev"}]
        assert await c.domains.list_dns_records(EP_UUID) == [{"id": "rec1"}]
        assert await c.endpoint_oauth.list_providers(EP_UUID) == [{"uuid": PROV_UUID}]
        assert await c.endpoint_oauth.get_presets() == {"github": {"auth_url": "https://github.com"}}
        assert await c.firewall.list_policies() == [{"uuid": POL_A}]
        assert await c.firewall.list_rate_limits() == [{"uuid": RULE_UUID}]
        assert await c.regions.list_plans() == [{"slug": "team"}]
        assert await c.regions.list_regions() == [{"slug": "eu-central"}]
        assert await c.regions.list_addons() == [{"key": "dedicated_ip"}]
        assert await c.tunnels.list() == [{"uuid": "tun1"}]


# ── 1B-12 & 1C-1: Models (Plan, Addon, SSOConfig SAML + DNS fields) ───────


def test_1b_12_plan_and_addon_models_validate_live_v2_payloads() -> None:
    plan = Plan.model_validate(
        {
            "slug": "team",
            "name": "Team",
            "price_monthly": 29.0,
            "price_yearly": 290.0,
            "entitlements": {"sso": True},
            "plan_limits": {"max_endpoints": 100},
        }
    )
    assert plan.slug == "team"
    assert plan.entitlements == {"sso": True}
    assert plan.max_endpoints is None
    assert plan.is_purchasable is None

    minimal_plan = Plan.model_validate({"slug": "custom", "name": "Custom"})
    assert minimal_plan.price_monthly is None
    assert minimal_plan.price_yearly is None
    assert minimal_plan.is_purchasable is None

    addon = Addon.model_validate(
        {"key": "dedicated_ip", "name": "Dedicated IP", "unit_amount_cents": 1500, "currency": "usd"}
    )
    assert addon.enabled is None


def test_unwrap_list_raises_on_missing_key() -> None:
    from ngris.services._base import unwrap_list

    with pytest.raises(KeyError):
        unwrap_list({"unexpected": []}, "items")
    assert unwrap_list({"items": None}, "items") == []


@respx.mock
def test_paginated_list_methods_walk_multiple_pages_sync() -> None:
    def _paged(key: str, prefix: str, *, nested_pagination: bool = False):
        def _handler(request: httpx.Request) -> httpx.Response:
            page = int(request.url.params.get("page", "1"))
            assert request.url.params.get("page_size") == "200"
            if page == 1:
                batch = [{"uuid": f"{prefix}-1"}, {"uuid": f"{prefix}-2"}]
            elif page == 2:
                batch = [{"uuid": f"{prefix}-3"}]
            else:
                batch = []
            if nested_pagination:
                return httpx.Response(
                    200,
                    json={key: batch, "pagination": {"page": page, "limit": 2, "total": 3, "totalPages": 2}},
                )
            return httpx.Response(200, json={key: batch, "total": 3, "page": page, "page_size": 2})

        return _handler

    t_route = respx.get(f"{BASE}/tunnels").mock(side_effect=_paged("items", "tun"))
    c_route = respx.get(f"{BASE}/certificates/self").mock(side_effect=_paged("items", "cert"))
    rl_route = respx.get(f"{BASE}/firewall/rate-limits").mock(
        side_effect=_paged("rules", "rl", nested_pagination=True)
    )
    dns_route = respx.get(f"{BASE}/domains/self/{EP_UUID}/dns-records").mock(
        side_effect=_paged("records", "rec")
    )
    req_route = respx.get(f"{BASE}/dedicated-ips/requests").mock(side_effect=_paged("items", "req"))

    with _sync() as c:
        assert [x["uuid"] for x in c.tunnels.list()] == ["tun-1", "tun-2", "tun-3"]
        assert [x["uuid"] for x in c.certificates.list()] == ["cert-1", "cert-2", "cert-3"]
        assert [x["uuid"] for x in c.firewall.list_rate_limits()] == ["rl-1", "rl-2", "rl-3"]
        assert [x["uuid"] for x in c.domains.list_dns_records(EP_UUID)] == ["rec-1", "rec-2", "rec-3"]
        assert [x["uuid"] for x in c.dedicated_ips.list_requests()] == ["req-1", "req-2", "req-3"]

    assert t_route.call_count == 2
    assert c_route.call_count == 2
    assert rl_route.call_count == 2
    assert dns_route.call_count == 2
    assert req_route.call_count == 2


@respx.mock
async def test_paginated_list_methods_walk_multiple_pages_async() -> None:
    def _paged(key: str, prefix: str, *, nested_pagination: bool = False):
        def _handler(request: httpx.Request) -> httpx.Response:
            page = int(request.url.params.get("page", "1"))
            assert request.url.params.get("page_size") == "200"
            if page == 1:
                batch = [{"uuid": f"{prefix}-1"}, {"uuid": f"{prefix}-2"}]
            elif page == 2:
                batch = [{"uuid": f"{prefix}-3"}]
            else:
                batch = []
            if nested_pagination:
                return httpx.Response(
                    200,
                    json={key: batch, "pagination": {"page": page, "limit": 2, "total": 3, "totalPages": 2}},
                )
            return httpx.Response(200, json={key: batch, "total": 3, "page": page, "page_size": 2})

        return _handler

    t_route = respx.get(f"{BASE}/tunnels").mock(side_effect=_paged("items", "tun"))
    c_route = respx.get(f"{BASE}/certificates/self").mock(side_effect=_paged("items", "cert"))
    rl_route = respx.get(f"{BASE}/firewall/rate-limits").mock(
        side_effect=_paged("rules", "rl", nested_pagination=True)
    )
    dns_route = respx.get(f"{BASE}/domains/self/{EP_UUID}/dns-records").mock(
        side_effect=_paged("records", "rec")
    )
    req_route = respx.get(f"{BASE}/dedicated-ips/requests").mock(side_effect=_paged("items", "req"))

    async with _async() as c:
        assert [x["uuid"] for x in await c.tunnels.list()] == ["tun-1", "tun-2", "tun-3"]
        assert [x["uuid"] for x in await c.certificates.list()] == ["cert-1", "cert-2", "cert-3"]
        assert [x["uuid"] for x in await c.firewall.list_rate_limits()] == ["rl-1", "rl-2", "rl-3"]
        assert [x["uuid"] for x in await c.domains.list_dns_records(EP_UUID)] == ["rec-1", "rec-2", "rec-3"]
        assert [x["uuid"] for x in await c.dedicated_ips.list_requests()] == ["req-1", "req-2", "req-3"]

    assert t_route.call_count == 2
    assert c_route.call_count == 2
    assert rl_route.call_count == 2
    assert dns_route.call_count == 2
    assert req_route.call_count == 2


def test_1c_1_sso_config_model_supports_saml_and_dns_fields() -> None:
    cfg = SSOConfig.model_validate(
        {
            "uuid": SSO_UUID,
            "email_domain": "acme.test",
            "provider_type": "saml",
            "status": "pending",
            "domain_verified": False,
            "domain_verify_record_name": "_ngris-sso-verify.acme.test",
            "domain_verify_record_value": "ngris-sso-verify=abc",
            "saml": {"sp_acs_url": "https://auth.ngris.com/sso/saml/acs"},
        }
    )
    assert cfg.client_id == ""
    assert cfg.domain_verified is False
    assert cfg.saml is not None and cfg.saml["sp_acs_url"].startswith("https://")


# ── 1C-1..1C-3: Additive service methods (sync + async) ───────────────────


@respx.mock
def test_1c_additive_methods_sync() -> None:
    sw_route = respx.post(f"{BASE}/user/switch-account").respond(200, json={"account": {"uuid": ACCT_UUID}})
    vd_route = respx.post(f"{SIGNIN}/sso/config/{SSO_UUID}/verify-domain").respond(200, json={"verified": True})
    rl_route = respx.put(f"{BASE}/firewall/rate-limits/{RULE_UUID}/toggle").respond(200, json={"status": "inactive"})
    re_route = respx.post(f"{BASE}/firewall/policies/reorder").respond(200, json={"ok": True})
    up_route = respx.put(f"{BASE}/templates/{TMPL_UUID}").respond(
        200,
        json={
            "uuid": TMPL_UUID,
            "type": "firewall",
            "content": "<!DOCTYPE html><p>Blocked</p>",
            "is_active": True,
            "created_at": "2026-12-30T00:00:00Z",
            "updated_at": "2026-12-30T00:00:00Z",
        },
    )
    de_route = respx.post(f"{BASE}/templates/{TMPL_UUID}/deactivate").respond(200)

    with _sync() as c:
        assert c.accounts.switch_account(ACCT_UUID) == {"account": {"uuid": ACCT_UUID}}
        assert c.sso.verify_domain(SSO_UUID) == {"verified": True}
        assert c.firewall.toggle_rate_limit(RULE_UUID, "inactive") == {"status": "inactive"}
        assert c.firewall.reorder_policies([POL_B, POL_A]) == {"ok": True}
        tmpl = c.templates.update(TMPL_UUID, "<!DOCTYPE html><p>Blocked</p>", active=True)
        c.templates.deactivate(TMPL_UUID)

    assert json.loads(sw_route.calls.last.request.content) == {"account_uuid": ACCT_UUID}
    assert vd_route.called
    assert json.loads(rl_route.calls.last.request.content) == {"status": "inactive"}
    assert json.loads(re_route.calls.last.request.content) == {"ordered_uuids": [POL_B, POL_A]}
    assert json.loads(up_route.calls.last.request.content) == {
        "content": "<!DOCTYPE html><p>Blocked</p>",
        "active": True,
    }
    assert tmpl.is_active is True
    assert de_route.called


@respx.mock
async def test_1c_additive_methods_async() -> None:
    respx.post(f"{BASE}/user/switch-account").respond(200, json={"account": {"uuid": ACCT_UUID}})
    respx.post(f"{SIGNIN}/sso/config/{SSO_UUID}/verify-domain").respond(200, json={"verified": True})
    respx.put(f"{BASE}/firewall/rate-limits/{RULE_UUID}/toggle").respond(200, json={"status": "active"})
    respx.post(f"{BASE}/firewall/policies/reorder").respond(200, json={"ok": True})
    respx.put(f"{BASE}/templates/{TMPL_UUID}").respond(
        200,
        json={
            "uuid": TMPL_UUID,
            "type": "firewall",
            "content": "<!DOCTYPE html><p>Updated</p>",
            "is_active": False,
            "created_at": "2026-12-30T00:00:00Z",
            "updated_at": "2026-12-30T00:00:00Z",
        },
    )
    respx.post(f"{BASE}/templates/{TMPL_UUID}/deactivate").respond(200)

    async with _async() as c:
        assert (await c.accounts.switch_account(ACCT_UUID))["account"]["uuid"] == ACCT_UUID
        assert (await c.sso.verify_domain(SSO_UUID))["verified"] is True
        assert (await c.firewall.toggle_rate_limit(RULE_UUID, "active"))["status"] == "active"
        assert (await c.firewall.reorder_policies([POL_A, POL_B]))["ok"] is True
        tmpl = await c.templates.update(TMPL_UUID, "<!DOCTYPE html><p>Updated</p>")
        await c.templates.deactivate(TMPL_UUID)
    assert tmpl.uuid == TMPL_UUID


# ── 1B-9..1B-11: README / metadata checks ─────────────────────────────────


def test_1b_docs_and_metadata_have_no_stale_io_or_users_get() -> None:
    root = Path(__file__).resolve().parent.parent
    readme = (root / "README.md").read_text(encoding="utf-8")
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")

    assert "ngris.io" not in readme
    assert "ngris.io" not in pyproject
    assert "ngris_..." not in readme
    assert "X-Ngris-Signature" in readme
    assert "X-Webhook-Signature" not in readme
    assert "| `client.users` | me," in readme
    assert "ngk_" in readme
    assert "nak_" in readme
