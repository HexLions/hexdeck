"""NATS: the server, its connections and its JetStream streams.

``nats_varz.json``, ``nats_connz.json`` and ``nats_jsz.json`` hold what
nats-server v2.15.3 answered on its monitoring port locally on 2026-11-29: two
named Python clients, JetStream on with the streams ORDERS (280 messages, the
durable consumer "shipper" with all 280 pending) and EVENTS (40 messages, no
consumer). The store path and the client addresses were replaced. The answer
of a server without JetStream was measured the same day; the 503 of /healthz
is written after its shape in nats-server's ``HealthStatus``.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

BASE = "http://nats.local:8222"
CONFIG = {"url": BASE}
FIXTURES = Path(__file__).parent / "fixtures"
VARZ = json.loads((FIXTURES / "nats_varz.json").read_text())
CONNZ = json.loads((FIXTURES / "nats_connz.json").read_text())
JSZ = json.loads((FIXTURES / "nats_jsz.json").read_text())
DISABLED = {"memory": 0, "storage": 0, "server_id": "NB2ROYURRBQ", "disabled": True, "config": {"max_memory": 0, "max_storage": 0},
            "streams": 0, "consumers": 0, "messages": 0, "bytes": 0, "total": 0}


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _nats(health: httpx.Response | None = None) -> None:
    respx.get(f"{BASE}/varz").mock(return_value=httpx.Response(200, json=VARZ))
    respx.get(f"{BASE}/healthz").mock(return_value=health or httpx.Response(200, json={"status": "ok"}))
    respx.get(f"{BASE}/connz").mock(return_value=httpx.Response(200, json=CONNZ))
    respx.get(f"{BASE}/jsz").mock(return_value=httpx.Response(200, json=JSZ))


@respx.mock
async def test_the_server_card_counts_connections_and_messages() -> None:
    _nats()
    data = await get_adapter("nats").fetch("server", CONFIG, {}, _ctx())
    assert data.status == "ok"
    assert data.primary["value"] == 2
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips["Messages in"] == 323 and chips["Messages out"] == 323
    assert chips["Subscriptions"] == 78 and chips["Slow consumers"] == 0
    assert data.metrics == {"connections": 2}


@respx.mock
async def test_slow_consumers_turn_the_server_amber() -> None:
    _nats()
    respx.get(f"{BASE}/varz").mock(return_value=httpx.Response(200, json={**VARZ, "slow_consumers": 3}))
    data = await get_adapter("nats").fetch("server", CONFIG, {}, _ctx())
    assert data.status == "warn"


@respx.mock
async def test_an_unhealthy_server_is_red_with_its_reason() -> None:
    _nats(httpx.Response(503, json={"status": "unavailable", "status_code": 503, "error": "JetStream is not current with the meta leader"}))
    data = await get_adapter("nats").fetch("server", CONFIG, {}, _ctx())
    assert data.status == "bad"
    assert "JetStream is not current" in data.meta["notice"]


@respx.mock
async def test_the_connections_are_asked_busiest_first() -> None:
    _nats()
    data = await get_adapter("nats").fetch("connections", CONFIG, {"limit": 5}, _ctx())
    asked = respx.calls.last.request.url
    assert asked.params["sort"] == "msgs_to" and asked.params["limit"] == "5"
    assert [row["title"] for row in data.items] == ["orders-api", "billing-worker"]
    assert data.items[0]["subtitle"] == "192.168.1.31 · python3 2.17.0 · 1 subs"
    assert data.items[0]["value"] == "↓ 323 ↑ 293"
    assert data.status == "ok"


@respx.mock
async def test_a_client_without_a_name_is_shown_by_its_address_and_pending_bytes_are_amber() -> None:
    _nats()
    unnamed = {**CONNZ["connections"][1], "name": "", "pending_bytes": 4096}
    respx.get(f"{BASE}/connz").mock(return_value=httpx.Response(200, json={**CONNZ, "connections": [unnamed]}))
    data = await get_adapter("nats").fetch("connections", CONFIG, {}, _ctx())
    assert data.items[0]["title"] == "192.168.1.32"
    assert data.items[0]["subtitle"] == "python3 2.17.0 · 1 subs"
    assert data.status == "warn"


@respx.mock
async def test_the_streams_say_what_their_consumers_still_have_to_take() -> None:
    _nats()
    data = await get_adapter("nats").fetch("streams", CONFIG, {}, _ctx())
    asked = respx.calls.last.request.url
    assert asked.params["streams"] == "true" and asked.params["consumers"] == "true"
    rows = {row["title"]: row for row in data.items}
    assert rows["ORDERS"]["subtitle"] == "280 messages · 59.9 KB · 1 consumer"
    assert rows["ORDERS"]["value"] == "280 waiting"
    assert rows["EVENTS"]["value"] == ""
    assert data.status == "ok"
    assert {chip["label"]: chip["value"] for chip in data.secondary} == {"Streams": 2, "Messages": 320}


@respx.mock
async def test_a_consumer_far_behind_turns_its_stream_amber() -> None:
    _nats()
    data = await get_adapter("nats").fetch("streams", CONFIG, {"pending_warn": 100}, _ctx())
    assert data.items[0]["title"] == "ORDERS" and data.items[0]["status"] == "warn"
    assert data.status == "warn"
    quiet = await get_adapter("nats").fetch("streams", CONFIG, {"pending_warn": 0}, _ctx())
    assert quiet.status == "ok"


@respx.mock
async def test_a_server_without_jetstream_says_so() -> None:
    _nats()
    respx.get(f"{BASE}/jsz").mock(return_value=httpx.Response(200, json=DISABLED))
    data = await get_adapter("nats").fetch("streams", CONFIG, {}, _ctx())
    assert data.status == "unknown" and data.items == []
    assert data.meta["empty"] == "JetStream is not enabled on this server."


@respx.mock
async def test_a_proxy_that_refuses_is_said_and_gets_basic_auth() -> None:
    respx.get(f"{BASE}/varz").mock(return_value=httpx.Response(401, text="Unauthorized"))
    with pytest.raises(AuthFailed):
        await get_adapter("nats").test({**CONFIG, "username": "ops", "password": "made-up"}, _ctx())
    assert respx.calls.last.request.headers["authorization"].startswith("Basic ")


@respx.mock
async def test_the_client_port_or_another_page_is_refused() -> None:
    respx.get(f"{BASE}/varz").mock(return_value=httpx.Response(200, text="<html>not nats</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("nats").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"
    respx.get(f"{BASE}/varz").mock(return_value=httpx.Response(404, text="404 page not found"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("nats").test(CONFIG, _ctx())
    assert caught.value.code == "http_error"


@respx.mock
async def test_the_connection_test_names_the_server() -> None:
    _nats()
    assert await get_adapter("nats").test(CONFIG, _ctx()) == "NATS 2.15.3 (hub) answers, with 2 connections."


@pytest.mark.parametrize("kind", ["server", "connections", "streams"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("nats").demo(kind, {}, 3)
    assert data.items or data.primary
