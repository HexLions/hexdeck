"""LibreNMS: the devices and the active alerts.

``librenms_api.json`` is written after the shapes in LibreNMS's source at
26.11.0: ``app/Http/Resources/Device.php`` for a device, ``list_alerts`` in
``includes/html/api_functions.inc.php`` for an alert (``hostname``, the rule's
``name`` and ``severity`` and the columns of ``alert_faults``) and
``api_success`` and ``api_error`` for ``status``. Hosts are made up. The 401
answer is Laravel's own and was not measured against an instance.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

BASE = "http://librenms.local"
TOKEN = "1|made-up-token"
CONFIG = {"url": BASE, "token": TOKEN}
ANSWERS = json.loads((Path(__file__).parent / "fixtures" / "librenms_api.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _librenms() -> dict[str, respx.Route]:
    return {name: respx.get(f"{BASE}/api/v0/{name}").mock(return_value=httpx.Response(200, json=ANSWERS[name])) for name in ("system", "devices", "alerts")}


@respx.mock
async def test_the_overview_counts_devices_by_kind_and_alerts_by_severity() -> None:
    routes = _librenms()
    data = await get_adapter("librenms").fetch("overview", CONFIG, {}, _ctx())
    assert routes["devices"].calls.last.request.headers["x-auth-token"] == TOKEN
    assert routes["devices"].call_count == 1 and routes["alerts"].call_count == 1
    assert data.status == "bad"
    assert data.primary["value"] == "2/5", "two up, three down; the disabled and the ignored one are not counted"
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips == {"Down": 3, "Disabled": 1, "Ignored": 1, "Critical alerts": 2, "Warning alerts": 1}
    assert data.metrics == {"devices_up": 2.0, "devices_down": 3.0, "alerts": 3.0}


@respx.mock
async def test_the_overview_is_amber_for_a_warning_and_green_without_trouble() -> None:
    respx.get(f"{BASE}/api/v0/devices").mock(return_value=httpx.Response(200, json={"status": "ok", "devices": ANSWERS["devices"]["devices"][:2]}))
    respx.get(f"{BASE}/api/v0/alerts").mock(return_value=httpx.Response(200, json={"status": "ok", "alerts": ANSWERS["alerts"]["alerts"][:1]}))
    assert (await get_adapter("librenms").fetch("overview", CONFIG, {}, _ctx())).status == "warn"
    respx.get(f"{BASE}/api/v0/alerts").mock(return_value=httpx.Response(200, json={"status": "ok", "alerts": []}))
    assert (await get_adapter("librenms").fetch("overview", CONFIG, {}, _ctx())).status == "ok"


@respx.mock
async def test_the_down_card_lists_the_devices_down_longest_first_with_what_failed() -> None:
    _librenms()
    data = await get_adapter("librenms").fetch("down", CONFIG, {}, _ctx())
    assert [row["title"] for row in data.items] == ["ap-attic", "printer.local", "new.local"]
    attic = data.items[0]
    assert attic["subtitle"] == "No ping answer · 192.168.1.4", "the sysName is the title, the hostname goes under it"
    assert attic["value"].endswith(("min", "h", "d")), "how long ago it last answered"
    assert data.items[1]["subtitle"] == "No SNMP answer", "the display name is the hostname, so it is not said twice"
    assert data.items[2]["subtitle"] == "No ping answer · No SNMP answer" and data.items[2]["value"] == "Down"
    assert all(row["status"] == "bad" for row in data.items)
    assert data.status == "bad"


@respx.mock
async def test_the_down_card_is_green_and_says_so_when_nothing_is_down() -> None:
    respx.get(f"{BASE}/api/v0/devices").mock(return_value=httpx.Response(200, json={"status": "ok", "devices": ANSWERS["devices"]["devices"][:2]}))
    data = await get_adapter("librenms").fetch("down", CONFIG, {}, _ctx())
    assert data.status == "ok" and data.items == []
    assert data.meta["empty"] == "No device is down."


@respx.mock
async def test_the_alerts_card_puts_critical_first_and_the_newest_first_within_a_severity() -> None:
    routes = _librenms()
    data = await get_adapter("librenms").fetch("alerts", CONFIG, {}, _ctx())
    assert routes["alerts"].call_count == 1 and routes["devices"].call_count == 0
    assert [row["id"] for row in data.items] == ["22", "23", "21"]
    first = data.items[0]
    assert first["title"] == "Devices up/down" and first["subtitle"] == "192.168.1.4"
    assert first["status"] == "bad" and first["value"].startswith("Critical · ")
    assert data.items[2]["status"] == "warn"
    assert data.status == "bad"
    assert (await get_adapter("librenms").fetch("alerts", CONFIG, {"limit": 1}, _ctx())).items[0]["id"] == "22"


@respx.mock
async def test_the_overview_and_the_down_card_share_one_list_of_devices() -> None:
    routes = _librenms()
    ctx = _ctx()
    await get_adapter("librenms").fetch("overview", CONFIG, {}, ctx)
    await get_adapter("librenms").fetch("down", CONFIG, {}, ctx)
    assert routes["devices"].call_count == 1


@respx.mock
@pytest.mark.parametrize("code", [401, 403])
async def test_a_refused_token_is_said_as_such(code: int) -> None:
    respx.get(f"{BASE}/api/v0/system").mock(return_value=httpx.Response(code, json={"message": "Unauthenticated."}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("librenms").test(CONFIG, _ctx())
    assert "refused" in caught.value.message and caught.value.hint


@respx.mock
async def test_an_error_answer_a_login_page_and_a_failure_are_refused() -> None:
    respx.get(f"{BASE}/api/v0/devices").mock(return_value=httpx.Response(200, json={"status": "error", "message": "Something broke"}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("librenms").fetch("down", CONFIG, {}, _ctx())
    assert caught.value.code == "api_error" and "Something broke" in caught.value.message
    respx.get(f"{BASE}/api/v0/devices").mock(return_value=httpx.Response(200, text="<html>Login</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("librenms").fetch("down", CONFIG, {}, _ctx())
    assert caught.value.code == "not_json"
    respx.get(f"{BASE}/api/v0/devices").mock(return_value=httpx.Response(404, json={"status": "error", "message": "This API route doesn't exist."}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("librenms").fetch("down", CONFIG, {}, _ctx())
    assert caught.value.code == "http_error" and "route" in caught.value.message
    respx.get(f"{BASE}/api/v0/devices").mock(return_value=httpx.Response(502, text="Bad gateway"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("librenms").fetch("down", CONFIG, {}, _ctx())
    assert caught.value.code == "http_error", "an error page is the status, not a JSON problem"


@respx.mock
async def test_an_address_pasted_with_the_api_path_still_works() -> None:
    routes = _librenms()
    await get_adapter("librenms").fetch("alerts", {"url": f"{BASE}/api/v0/", "token": TOKEN}, {}, _ctx())
    assert routes["alerts"].call_count == 1


@respx.mock
async def test_the_connection_test_names_the_version_and_counts_devices() -> None:
    _librenms()
    assert await get_adapter("librenms").test(CONFIG, _ctx()) == "LibreNMS 26.11.0 answers, with 7 devices."


@pytest.mark.parametrize("kind", ["overview", "down", "alerts"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("librenms").demo(kind, {}, 3)
    assert data.items or data.primary
