"""Consul: the services of a datacenter and their health checks.

``consul_datacenter.json`` holds what Consul 2.1.0 answered in dev mode locally
on 2026-11-29 to a read-only token, with ACLs on and the default policy deny:
the leader, the catalog's services and nodes, and every check. "web" has an
HTTP check passing, "api" one instance whose TCP check fails and one passing,
"worker" a TTL check set to warning with a note. The HTTP checks' output (a
directory listing) was shortened and the addresses replaced. A token without
rights got empty lists with ``X-Consul-Results-Filtered-By-Acls: true``, and a
token Consul did not know 403 "ACL not found", both measured the same day.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

BASE = "http://consul.local:8500"
TOKEN = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
CONFIG = {"url": BASE, "token": TOKEN}
ANSWERS = json.loads((Path(__file__).parent / "fixtures" / "consul_datacenter.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _consul(leader: str | None = None, filtered: bool = False) -> None:
    headers = {"X-Consul-Results-Filtered-By-Acls": "true"} if filtered else {}
    respx.get(f"{BASE}/v1/status/leader").mock(return_value=httpx.Response(200, json=ANSWERS["leader"] if leader is None else leader))
    respx.get(f"{BASE}/v1/catalog/services").mock(return_value=httpx.Response(200, json={} if filtered else ANSWERS["services"], headers=headers))
    respx.get(f"{BASE}/v1/catalog/nodes").mock(return_value=httpx.Response(200, json=[] if filtered else ANSWERS["nodes"], headers=headers))
    respx.get(f"{BASE}/v1/health/state/any").mock(return_value=httpx.Response(200, json=[] if filtered else ANSWERS["checks"], headers=headers))


@respx.mock
async def test_the_overview_counts_services_and_checks_and_sends_the_token() -> None:
    _consul()
    data = await get_adapter("consul").fetch("overview", CONFIG, {}, _ctx())
    assert respx.calls.last.request.headers["x-consul-token"] == TOKEN
    assert data.status == "bad", "the api check is critical"
    assert data.primary["value"] == 4
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips == {"Nodes": 1, "Passing": 3, "Warning": 1, "Critical": 1, "Leader": "Yes"}
    assert data.metrics == {"critical": 1}


@respx.mock
async def test_without_a_leader_the_overview_is_red_and_says_so() -> None:
    _consul(leader="")
    respx.get(f"{BASE}/v1/health/state/any").mock(return_value=httpx.Response(200, json=[c for c in ANSWERS["checks"] if c["Status"] == "passing"]))
    data = await get_adapter("consul").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "bad"
    assert data.meta["notice"] == "The Consul servers have no leader."


@respx.mock
async def test_the_services_show_their_instances_and_the_failing_first() -> None:
    _consul()
    data = await get_adapter("consul").fetch("services", CONFIG, {}, _ctx())
    assert [row["title"] for row in data.items] == ["api", "worker", "web", "consul"]
    rows = {row["title"]: row for row in data.items}
    assert rows["api"] == {"id": "api", "title": "api", "subtitle": "2 instances", "value": "1/2 failing", "status": "bad"}
    assert rows["worker"]["status"] == "warn"
    assert rows["web"]["subtitle"] == "http, v2 · 1 instance" and rows["web"]["value"] == "Passing"
    assert rows["consul"]["status"] == "unknown" and rows["consul"]["value"] == "No checks"


@respx.mock
async def test_the_failing_checks_are_listed_critical_first_with_their_output() -> None:
    _consul()
    data = await get_adapter("consul").fetch("checks", CONFIG, {}, _ctx())
    assert [(row["title"], row["value"]) for row in data.items] == [("api", "Critical"), ("worker", "Warning")]
    assert data.items[1]["subtitle"] == "nas-1 · queue backing up"
    assert data.status == "bad"


@respx.mock
async def test_a_token_that_may_read_nothing_is_not_an_empty_healthy_datacenter() -> None:
    _consul(filtered=True)
    for kind in ("overview", "services", "checks"):
        data = await get_adapter("consul").fetch(kind, CONFIG, {}, _ctx())
        assert data.status == "unknown", kind
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("consul").test(CONFIG, _ctx())
    assert "service_prefix" in caught.value.hint


@respx.mock
async def test_a_token_consul_does_not_know_is_said_as_such() -> None:
    respx.get(f"{BASE}/v1/status/leader").mock(return_value=httpx.Response(403, text="ACL not found"))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("consul").test(CONFIG, _ctx())
    assert caught.value.message == "Consul does not know this token."
    respx.get(f"{BASE}/v1/status/leader").mock(return_value=httpx.Response(403, text="Permission denied"))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("consul").test(CONFIG, _ctx())
    assert caught.value.message == "Consul refused the token."


@respx.mock
async def test_the_datacenter_is_asked_when_one_is_set() -> None:
    _consul()
    await get_adapter("consul").fetch("services", {**CONFIG, "datacenter": "home"}, {}, _ctx())
    assert respx.calls.last.request.url.params["dc"] == "home"


@respx.mock
async def test_another_service_is_refused() -> None:
    respx.get(f"{BASE}/v1/status/leader").mock(return_value=httpx.Response(200, text="<html>hello</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("consul").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"
    respx.get(f"{BASE}/v1/status/leader").mock(return_value=httpx.Response(500, text="No known Consul servers"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("consul").test(CONFIG, _ctx())
    assert caught.value.message == "Consul answered with HTTP 500: No known Consul servers"


@respx.mock
async def test_the_connection_test_names_the_leader() -> None:
    _consul()
    assert await get_adapter("consul").test(CONFIG, _ctx()) == "Consul answers with the leader at 192.168.1.20:8300; 4 services."


@pytest.mark.parametrize("kind", ["overview", "services", "checks"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("consul").demo(kind, {}, 3)
    assert data.items or data.primary
