"""Snipe-IT: assets by state, audits and low stock.

``snipeit_api.json`` is written after the shapes in Snipe-IT's source at v8.8.6
(``StatuslabelsTransformer``, ``AssetsTransformer``, ``LowStockTransformer`` and
``DatatablesTransformer`` for the ``total`` and ``rows`` wrapper, ``/version`` in
``routes/api.php``), with made-up names. Nothing here was measured on a running
instance. The refusals follow ``Handler.php`` (401 as ``{"error": ...}``, errors
that are HTTP 200 with ``status: error``) and ``EnforceApiUserAgent``.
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

URL = "http://snipeit.local"
API = f"{URL}/api/v1"
CONFIG = {"url": URL, "token": "made-up-token"}
DATA: dict[str, Any] = json.loads((Path(__file__).parent / "fixtures" / "snipeit_api.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _answer(path: str, key: str, **match: Any) -> respx.Route:
    return respx.get(f"{API}{path}", params=match or None).mock(return_value=httpx.Response(200, json=DATA[key]))


@respx.mock
async def test_the_overview_counts_deployed_and_ready_at_the_source_and_the_rest_from_the_labels() -> None:
    _answer("/statuslabels", "statuslabels", limit="500")
    _answer("/hardware", "deployed", status="Deployed", limit="1")
    ready = _answer("/hardware", "rtd", status="RTD", limit="1")
    data = await get_adapter("snipeit").fetch("overview", CONFIG, {}, _ctx())
    request = ready.calls.last.request
    assert request.headers["authorization"] == "Bearer made-up-token"
    assert request.headers["accept"] == "application/json"
    assert "made-up-token" not in str(request.url)
    assert data.primary["value"] == 251
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips == {"Deployed": 88, "Ready to deploy": 117, "Pending": 7, "Archived": 30, "Undeployable": 4}
    assert data.metrics == {"assets": 251, "deployed": 88, "ready": 117}
    assert data.status == "ok"


@respx.mock
async def test_the_audits_list_the_overdue_first_and_unescape_names() -> None:
    overdue = _answer("/hardware/audit/overdue", "overdue", limit="10", sort="next_audit_date", order="asc")
    _answer("/hardware/audit/due", "due", limit="10", sort="next_audit_date", order="asc")
    data = await get_adapter("snipeit").fetch("audits", CONFIG, {}, _ctx())
    assert overdue.called
    assert [row["id"] for row in data.items] == ["42", "107", "230"]
    assert [row["status"] for row in data.items] == ["bad", "bad", "warn"]
    assert data.items[0]["title"] == "Reception laptop"
    assert data.items[0]["subtitle"] == "A-0042 · ThinkPad T14 · Front desk"
    assert data.items[0]["value"] == "2026-11-02"
    assert data.items[1]["title"] == "R&D bench scope"
    assert data.items[1]["subtitle"] == "A-0107 · Rigol DS1054Z"
    assert data.items[2]["title"] == "A-0230", "an asset without a name is shown by its tag"
    assert data.items[2]["subtitle"] == "Samsung QM55 · Head office"
    assert data.status == "bad"
    assert {chip["label"]: chip["value"] for chip in data.secondary} == {"Overdue": 2, "Due": 1}


@respx.mock
async def test_the_audits_are_amber_when_only_due_and_the_limit_cuts_the_list() -> None:
    respx.get(f"{API}/hardware/audit/overdue").mock(return_value=httpx.Response(200, json={"total": 0, "rows": []}))
    respx.get(f"{API}/hardware/audit/due").mock(return_value=httpx.Response(200, json=DATA["due"]))
    data = await get_adapter("snipeit").fetch("audits", CONFIG, {}, _ctx())
    assert data.status == "warn" and len(data.items) == 1
    respx.get(f"{API}/hardware/audit/overdue").mock(return_value=httpx.Response(200, json=DATA["overdue"]))
    data = await get_adapter("snipeit").fetch("audits", CONFIG, {"limit": 1}, _ctx())
    assert [row["id"] for row in data.items] == ["42"]
    assert data.secondary[0]["value"] == 2, "the count is the total, not the page"


@respx.mock
async def test_nothing_due_is_green() -> None:
    empty = httpx.Response(200, json={"total": 0, "rows": []})
    respx.get(f"{API}/hardware/audit/overdue").mock(return_value=empty)
    respx.get(f"{API}/hardware/audit/due").mock(return_value=empty)
    data = await get_adapter("snipeit").fetch("audits", CONFIG, {}, _ctx())
    assert data.status == "ok" and data.items == []


@respx.mock
async def test_low_stock_names_the_kind_and_marks_what_is_gone() -> None:
    route = _answer("/low-stock", "low_stock", limit="10", sort="remaining", order="asc")
    data = await get_adapter("snipeit").fetch("lowstock", CONFIG, {}, _ctx())
    assert route.called
    assert data.status == "bad", "a remaining count below zero is out"
    first = data.items[0]
    assert first["title"] == "Toner & drum"
    assert first["subtitle"] == "Consumable"
    assert first["value"] == "-1 / 2" and first["status"] == "bad"
    assert data.items[1]["status"] == "warn" and data.items[1]["subtitle"] == "Accessory" and data.items[1]["value"] == "3 / 5"
    assert data.items[2]["subtitle"] == "License"
    assert data.secondary[0]["value"] == 3


@respx.mock
async def test_nothing_running_low_is_green() -> None:
    respx.get(f"{API}/low-stock").mock(return_value=httpx.Response(200, json={"total": 0, "rows": []}))
    data = await get_adapter("snipeit").fetch("lowstock", CONFIG, {}, _ctx())
    assert data.status == "ok" and data.items == []


@respx.mock
async def test_a_trailing_api_path_in_the_address_is_dropped() -> None:
    route = respx.get(f"{API}/low-stock").mock(return_value=httpx.Response(200, json={"total": 0, "rows": []}))
    await get_adapter("snipeit").fetch("lowstock", {**CONFIG, "url": f"{URL}/api/v1/"}, {}, _ctx())
    assert route.called


@respx.mock
async def test_a_refused_token_is_said_as_such() -> None:
    respx.get(f"{API}/version").mock(return_value=httpx.Response(401, json={"error": "Unauthorized."}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("snipeit").test(CONFIG, _ctx())
    assert "token" in caught.value.message
    respx.get(f"{API}/version").mock(return_value=httpx.Response(403, json={"message": "This action is unauthorized."}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("snipeit").test(CONFIG, _ctx())
    assert "user" in caught.value.message and "two-factor" in caught.value.hint


@respx.mock
async def test_a_blocked_user_agent_is_not_taken_for_a_bad_token() -> None:
    respx.get(f"{API}/version").mock(return_value=httpx.Response(
        403, json={"status": "error", "messages": "Blocked.", "payload": {"user_agent": "HexDeck"}}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("snipeit").test(CONFIG, _ctx())
    assert caught.value.code == "user_agent_blocked"


@respx.mock
async def test_an_error_with_status_200_is_an_error() -> None:
    respx.get(f"{API}/low-stock").mock(return_value=httpx.Response(200, json={"status": "error", "messages": {"limit": ["The limit is invalid."]}, "payload": None}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("snipeit").fetch("lowstock", CONFIG, {}, _ctx())
    assert caught.value.code == "snipeit_error" and "limit is invalid" in caught.value.message


@respx.mock
async def test_the_limit_the_throttle_and_a_missing_list_are_told_apart() -> None:
    respx.get(f"{API}/low-stock").mock(return_value=httpx.Response(429, json={"message": "Too Many Attempts."}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("snipeit").fetch("lowstock", CONFIG, {}, _ctx())
    assert caught.value.code == "rate_limited"
    respx.get(f"{API}/low-stock").mock(return_value=httpx.Response(404, json={"status": "error", "messages": "404 endpoint not found", "payload": None}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("snipeit").fetch("lowstock", CONFIG, {}, _ctx())
    assert caught.value.code == "not_supported"
    respx.get(f"{API}/low-stock").mock(return_value=httpx.Response(500, text="<html>boom</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("snipeit").fetch("lowstock", CONFIG, {}, _ctx())
    assert caught.value.code == "http_error"


@respx.mock
async def test_a_login_page_is_not_snipeit_json() -> None:
    respx.get(f"{API}/version").mock(return_value=httpx.Response(200, text="<html>Sign in</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("snipeit").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"


@respx.mock
async def test_the_connection_test_gives_the_version_and_the_asset_count() -> None:
    _answer("/version", "version")
    respx.get(f"{API}/hardware", params={"limit": "1"}).mock(return_value=httpx.Response(200, json={"total": 251, "rows": []}))
    assert await get_adapter("snipeit").test(CONFIG, _ctx()) == "Snipe-IT v8.8.6 answers; 251 assets."


@pytest.mark.parametrize("kind", ["overview", "audits", "lowstock"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("snipeit").demo(kind, {}, 3)
    assert data.items or data.primary


@respx.mock
async def test_an_odd_hardware_answer_counts_as_none() -> None:
    respx.get(f"{API}/statuslabels").mock(return_value=httpx.Response(200, json=DATA["statuslabels"]))
    respx.get(f"{API}/hardware").mock(return_value=httpx.Response(200, json=[]))
    data = await get_adapter("snipeit").fetch("overview", CONFIG, {}, _ctx())
    assert data.primary is not None
