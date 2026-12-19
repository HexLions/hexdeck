"""Pi-hole v6: its sessions, as FTL v6.9 hands them out (src/api/auth.c).

The answers are the shapes FTL writes: ``{"session": {"valid": true, "sid": ...}}``
for a login, ``{"error": {"key": ..., "message": ..., "hint": ...}}`` for a
refusal. The 429 ``api_seats_exceeded`` and ``rate_limiting`` keys and the 204 of
a logout are read in that source, not measured.
"""

from __future__ import annotations

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context, hand_back

BASE = "http://pi.hole"
CONFIG = {"url": BASE, "password": "made-up-app-password"}
SUMMARY = {"queries": {"total": 1000, "blocked": 150, "percent_blocked": 15.0}, "clients": {"active": 7}}


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def login(sid: str = "sid-1") -> httpx.Response:
    return httpx.Response(200, json={"session": {"valid": True, "totp": False, "sid": sid, "validity": 1800}})


def refusal(status: int, key: str, message: str) -> httpx.Response:
    return httpx.Response(status, json={"error": {"key": key, "message": message, "hint": None}, "took": 0.001})


@respx.mock
async def test_a_session_ended_by_pihole_is_opened_again_once() -> None:
    """A new app password or a changed setting deletes every session; the card logs in again instead of staying red."""
    auth = respx.post(f"{BASE}/api/auth").mock(side_effect=[login("old"), login("new")])
    seen: list[str] = []

    def summary(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers["sid"])
        if request.headers["sid"] == "old" and len(seen) > 1:
            return refusal(401, "unauthorized", "Unauthorized")
        return httpx.Response(200, json=SUMMARY)

    respx.get(f"{BASE}/api/stats/summary").mock(side_effect=summary)
    respx.get(f"{BASE}/api/dns/blocking").mock(return_value=httpx.Response(200, json={"blocking": "enabled"}))
    ctx = _ctx()
    adapter = get_adapter("pihole")
    await adapter.fetch("summary", CONFIG, {}, ctx)
    ctx.cache.clear()
    ctx.cache["pihole_sid"] = "old"
    data = await adapter.fetch("summary", CONFIG, {}, ctx)
    assert data.primary["value"] == 15.0
    assert seen[-1] == "new" and auth.call_count == 2


@respx.mock
async def test_full_seats_are_said_as_such_and_not_as_a_wrong_password() -> None:
    respx.post(f"{BASE}/api/auth").mock(return_value=refusal(429, "api_seats_exceeded", "API seats exceeded"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("pihole").test(CONFIG, _ctx())
    assert caught.value.code == "api_seats_exceeded"
    assert not isinstance(caught.value, AuthFailed)
    assert "max_sessions" in caught.value.hint


@respx.mock
async def test_too_many_wrong_passwords_are_said_as_such() -> None:
    respx.post(f"{BASE}/api/auth").mock(return_value=refusal(429, "rate_limiting", "Rate-limiting login attempts"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("pihole").test(CONFIG, _ctx())
    assert caught.value.code == "rate_limited"


@respx.mock
async def test_a_wrong_password_says_where_the_app_password_is_enabled() -> None:
    respx.post(f"{BASE}/api/auth").mock(return_value=httpx.Response(401, json={"session": {"valid": False, "totp": False, "sid": None,
                                                                                         "validity": -1, "message": "password incorrect"}}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("pihole").test(CONFIG, _ctx())
    assert "Enable new app password" in caught.value.hint


@respx.mock
async def test_the_session_is_handed_back_when_its_context_ends() -> None:
    """Every Test press and every save used to leave a session behind for half an hour."""
    respx.post(f"{BASE}/api/auth").mock(return_value=login("sid-9"))
    respx.get(f"{BASE}/api/info/version").mock(return_value=httpx.Response(200, json={"version": {"core": {"local": {"version": "v6.4.3"}}}}))
    logout = respx.delete(f"{BASE}/api/auth").mock(return_value=httpx.Response(204))
    ctx = _ctx()
    adapter = get_adapter("pihole")
    assert await adapter.test(CONFIG, ctx) == "Pi-hole v6.4.3 answers."
    await hand_back(adapter, CONFIG, ctx)
    assert logout.called and logout.calls.last.request.headers["sid"] == "sid-9"
    assert "pihole_sid" not in ctx.cache


@respx.mock
async def test_pausing_logs_in_again_when_the_session_is_gone() -> None:
    respx.post(f"{BASE}/api/auth").mock(side_effect=[login("a"), login("b")])
    blocking = respx.post(f"{BASE}/api/dns/blocking").mock(side_effect=[refusal(401, "unauthorized", "Unauthorized"),
                                                                        httpx.Response(200, json={"blocking": "disabled", "timer": 300})])
    message = await get_adapter("pihole").action("summary", "disable", {"timer": 300}, CONFIG, {}, _ctx())
    assert message == "Blocking paused for five minutes."
    assert blocking.calls.last.request.headers["sid"] == "b"
