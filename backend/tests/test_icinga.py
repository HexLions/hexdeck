"""Icinga 2: the REST API.

The shapes in ``fixtures/icinga_*.json`` were written after Icinga 2 v2.16.7's
source: ``/v1/status/CIB`` as ``results[0].status`` with the ``num_*`` keys of
``CIB::StatsFunc`` (lib/icinga/cib.cpp), object queries as ``results`` of
``{name, type, attrs, joins, meta}`` (lib/remote/objectqueryhandler.cpp, the
documentation's examples), errors as ``{"error": 403, "status": "..."}``
(HttpUtility::SendJsonError). The hosts are made up. No instance was queried.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

BASE = "https://icinga.local:5665"
CONFIG = {"url": BASE, "username": "hexdeck", "password": "made-up", "insecure": True}
FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / f"icinga_{name}.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _icinga() -> dict[str, respx.Route]:
    def services(request: httpx.Request) -> httpx.Response:
        wanted = "unhandled" if "handled" in request.url.params.get("filter", "") else "all"
        return httpx.Response(200, json=_load("services_unhandled" if wanted == "unhandled" else "services"))

    return {
        "cib": respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(200, json=_load("cib"))),
        "hosts": respx.get(f"{BASE}/v1/objects/hosts").mock(return_value=httpx.Response(200, json=_load("hosts"))),
        "services": respx.get(f"{BASE}/v1/objects/services").mock(side_effect=services),
    }


@respx.mock
async def test_the_overview_counts_unhandled_problems_and_is_red_with_a_critical_one() -> None:
    routes = _icinga()
    data = await get_adapter("icinga").fetch("overview", CONFIG, {}, _ctx())
    request = routes["cib"].calls.last.request
    assert request.headers["authorization"].startswith("Basic ")
    assert "made-up" not in str(request.url)
    # Two hosts are a problem and one of them is handled; three unhandled services.
    assert data.primary["value"] == 1 + 3
    assert data.status == "bad"
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips == {"Hosts up": 9, "Hosts down": 2, "OK": 40, "Warning": 2, "Critical": 3, "Unknown": 1}, \
        "the two services never checked are not unknown"
    assert data.metrics == {"unhandled": 4, "critical": 3}


@respx.mock
async def test_the_overview_asks_for_unhandled_services_only_and_names_the_attributes() -> None:
    routes = _icinga()
    await get_adapter("icinga").fetch("overview", CONFIG, {}, _ctx())
    params = routes["services"].calls.last.request.url.params
    assert params["filter"] == "service.problem && !service.handled"
    assert params.get_list("attrs") == ["state"]


@respx.mock
async def test_the_overview_is_amber_when_only_a_warning_is_unhandled() -> None:
    cib = _load("cib")
    cib["results"][0]["status"]["num_hosts_problem"] = 1
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(200, json=cib))
    respx.get(f"{BASE}/v1/objects/services").mock(return_value=httpx.Response(200, json={"results": [
        {"name": "web-1!apt", "type": "Service", "attrs": {"state": 1.0}}]}))
    data = await get_adapter("icinga").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "warn" and data.primary["value"] == 1


@respx.mock
async def test_the_overview_is_green_with_everything_handled() -> None:
    cib = _load("cib")
    cib["results"][0]["status"]["num_hosts_problem"] = 1
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(200, json=cib))
    respx.get(f"{BASE}/v1/objects/services").mock(return_value=httpx.Response(200, json={"results": []}))
    data = await get_adapter("icinga").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "ok" and data.primary["value"] == 0


@respx.mock
async def test_the_problems_put_the_unhandled_first_and_the_host_before_its_services() -> None:
    routes = _icinga()
    data = await get_adapter("icinga").fetch("problems", CONFIG, {}, _ctx())
    assert [row["id"] for row in data.items] == [
        "nas-2", "web-1!disk /", "db-1!backup age", "web-1!apt", "printer", "nas-2!ssh", "web-1!http"]
    rows = {row["id"]: row for row in data.items}
    assert rows["nas-2"]["value"] == "Down" and rows["nas-2"]["status"] == "bad"
    assert rows["nas-2"]["subtitle"].startswith("PING CRITICAL - Packet loss = 100% · "), "only the first line"
    assert rows["web-1!disk /"]["title"] == "web-1 / disk /"
    assert rows["web-1!disk /"]["value"] == "Critical"
    assert rows["db-1!backup age"]["value"] == "Unknown" and rows["db-1!backup age"]["status"] == "warn"
    assert rows["web-1!apt"]["status"] == "warn"
    assert rows["printer"]["value"] == "Down · acknowledged" and rows["printer"]["status"] == "unknown"
    assert rows["printer"]["subtitle"] == "PING CRITICAL - Packet loss = 100%", "no age for a state change at 0"
    assert rows["web-1!http"]["value"] == "Critical · in downtime"
    assert rows["nas-2!ssh"]["value"] == "Critical · host down"
    assert data.status == "bad"
    assert {chip["label"]: chip["value"] for chip in data.secondary} == {"Unhandled": 4, "Problems": 7}
    assert routes["hosts"].calls.last.request.url.params["filter"] == "host.problem"
    assert routes["services"].calls.last.request.url.params["filter"] == "service.problem"


@respx.mock
async def test_hide_handled_and_limit() -> None:
    _icinga()
    data = await get_adapter("icinga").fetch("problems", CONFIG, {"hide_handled": True, "limit": 2}, _ctx())
    assert [row["id"] for row in data.items] == ["nas-2", "web-1!disk /"]
    assert data.secondary[1]["value"] == 4


@respx.mock
async def test_a_card_with_every_problem_handled_is_green() -> None:
    respx.get(f"{BASE}/v1/objects/hosts").mock(return_value=httpx.Response(200, json={"results": [_load("hosts")["results"][1]]}))
    respx.get(f"{BASE}/v1/objects/services").mock(return_value=httpx.Response(200, json={"results": []}))
    data = await get_adapter("icinga").fetch("problems", CONFIG, {}, _ctx())
    assert data.status == "ok" and len(data.items) == 1


@respx.mock
async def test_no_problems_is_an_empty_green_list() -> None:
    respx.get(f"{BASE}/v1/objects/hosts").mock(return_value=httpx.Response(200, json={"results": []}))
    respx.get(f"{BASE}/v1/objects/services").mock(return_value=httpx.Response(200, json={"results": []}))
    data = await get_adapter("icinga").fetch("problems", CONFIG, {}, _ctx())
    assert data.status == "ok" and data.items == [] and data.meta["empty"]


@respx.mock
async def test_a_wrong_password_is_refused_with_the_permissions_in_the_hint() -> None:
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(
        401, json={"error": 401, "status": "Unauthorized. Please check your user credentials."},
        headers={"www-authenticate": 'Basic realm="Icinga 2"'}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("icinga").test(CONFIG, _ctx())
    assert "password" in caught.value.message and "objects/query/Host" in caught.value.hint


@respx.mock
async def test_a_missing_permission_passes_icingas_sentence_on() -> None:
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(
        403, json={"error": 403, "status": "Missing permission: status/query"}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("icinga").test(CONFIG, _ctx())
    assert "Missing permission: status/query" in caught.value.message and caught.value.status == 403


@respx.mock
async def test_something_that_is_not_icinga_is_refused() -> None:
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(200, text="<html>Welcome</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("icinga").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(200, json={"results": []}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("icinga").test(CONFIG, _ctx())
    assert caught.value.code == "no_cib"
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(200, json={"hello": 1}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("icinga").test(CONFIG, _ctx())
    assert caught.value.code == "not_icinga"


@respx.mock
async def test_a_server_error_says_what_icinga_said() -> None:
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(404, json={"error": 404, "status": "No objects found."}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("icinga").test(CONFIG, _ctx())
    assert caught.value.code == "http_error" and "No objects found." in caught.value.message


@respx.mock
async def test_the_connection_test_counts_hosts_and_services() -> None:
    _icinga()
    assert await get_adapter("icinga").test(CONFIG, _ctx()) == "Icinga answers, with 11 hosts and 48 services."


@respx.mock
async def test_the_connection_test_finds_a_missing_object_permission() -> None:
    respx.get(f"{BASE}/v1/status/CIB").mock(return_value=httpx.Response(200, json=_load("cib")))
    respx.get(f"{BASE}/v1/objects/hosts").mock(return_value=httpx.Response(200, json={"results": []}))
    respx.get(f"{BASE}/v1/objects/services").mock(return_value=httpx.Response(
        403, json={"error": 403, "status": "Missing permission: objects/query/service"}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("icinga").test(CONFIG, _ctx())
    assert "objects/query/service" in caught.value.message


@pytest.mark.parametrize("kind", ["overview", "problems"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("icinga").demo(kind, {}, 3)
    assert data.items or data.primary
