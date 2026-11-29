"""NGINX: the stub_status page.

``nginx_stub_status.txt`` is what nginx 1.26.3 (Debian 13) wrote locally on
2026-11-29 after 25 plain requests, with two more held open on an upstream that
never answered. The 403 of a location limited with ``allow`` and ``deny`` was
measured the same day, and so was that a reload keeps the counters.
"""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters import nginx as module
from app.adapters.base import AdapterError, AuthFailed, Context
from app.adapters.nginx import parse

PAGE = "http://nginx.local/nginx_status"
CONFIG = {"url": PAGE}
TEXT = (Path(__file__).parent / "fixtures" / "nginx_stub_status.txt").read_text()


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def test_the_page_is_read_number_by_number() -> None:
    assert parse(TEXT) == {"active": 3, "accepts": 28, "handled": 28, "requests": 28, "reading": 0, "writing": 3, "waiting": 0}


@respx.mock
async def test_the_card_shows_the_connections_and_no_rate_on_the_first_reading() -> None:
    respx.get(PAGE).mock(return_value=httpx.Response(200, text=TEXT, headers={"server": "nginx/1.26.3"}))
    data = await get_adapter("nginx").fetch("status", CONFIG, {}, _ctx())
    assert data.status == "ok"
    assert data.primary["value"] == 3
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips == {"Requests/s": "–", "Reading": 0, "Writing": 3, "Waiting": 0, "Requests": 28, "Dropped": 0}
    assert data.metrics == {"active": 3}


def test_the_rate_is_the_difference_between_readings_far_enough_apart(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = _ctx()
    clock = [1000.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: clock[0])
    assert module._rate(ctx, 100) is None
    clock[0] += 30
    assert module._rate(ctx, 400) == 10.0
    clock[0] += 2
    assert module._rate(ctx, 400) == 10.0, "a second card on the same kept answer keeps the rate"
    clock[0] += 30
    assert module._rate(ctx, 5) is None, "a counter that went down is a restart"


@respx.mock
async def test_dropped_connections_turn_the_card_amber() -> None:
    respx.get(PAGE).mock(return_value=httpx.Response(200, text=TEXT.replace(" 28 28 28", " 40 37 52")))
    data = await get_adapter("nginx").fetch("status", CONFIG, {}, _ctx())
    assert data.status == "warn"
    assert {chip["label"]: chip["value"] for chip in data.secondary}["Dropped"] == 3


@respx.mock
async def test_another_page_of_nginx_is_not_the_status_page() -> None:
    respx.get(PAGE).mock(return_value=httpx.Response(200, text="hi\n"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("nginx").test(CONFIG, _ctx())
    assert caught.value.code == "not_stub_status"
    respx.get(PAGE).mock(return_value=httpx.Response(404, text="<html>404 Not Found</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("nginx").test(CONFIG, _ctx())
    assert caught.value.code == "http_error"


@respx.mock
async def test_a_location_closed_to_hexdeck_and_a_wrong_password_are_said() -> None:
    respx.get(PAGE).mock(return_value=httpx.Response(403, text="<html>403 Forbidden</html>"))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("nginx").test(CONFIG, _ctx())
    assert "allow" in caught.value.hint
    route = respx.get(PAGE).mock(return_value=httpx.Response(401, text="<html>401</html>"))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("nginx").test({**CONFIG, "username": "ops", "password": "made-up"}, _ctx())
    assert "refused" in caught.value.message
    assert route.calls.last.request.headers["authorization"].startswith("Basic ")


@respx.mock
async def test_the_connection_test_names_the_version_when_nginx_tells_it() -> None:
    respx.get(PAGE).mock(return_value=httpx.Response(200, text=TEXT, headers={"server": "nginx/1.26.3"}))
    assert await get_adapter("nginx").test(CONFIG, _ctx()) == "nginx/1.26.3 answers, with 3 active connections."
    respx.get(PAGE).mock(return_value=httpx.Response(200, text=TEXT, headers={"server": "cloudflare"}))
    assert await get_adapter("nginx").test(CONFIG, _ctx()) == "nginx answers, with 3 active connections."


def test_the_card_has_a_demo() -> None:
    assert get_adapter("nginx").demo("status", {}, 3).primary
