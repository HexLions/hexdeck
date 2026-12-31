"""Matomo: the visits of one website, and its most viewed pages.

``matomo_reports.json`` is written after the shapes in Matomo's source at 6.0.1,
not captured from an instance: ``VisitsSummary.get`` as an object of columns
(``plugins/VisitsSummary/API.php`` and the processed metrics ``bounce_rate``,
``nb_actions_per_visit``, ``avg_time_on_site``), ``Live.getCounters`` as a list
with one row (``plugins/Live/API.php``), ``Actions.getPageUrls`` flattened, scalars
as ``{"value": ...}``, and an error as ``{"result": "error", "message": ...}``
(``plugins/API/Renderer/Json.php``, HTTP 401 for a refusal in
``core/API/ResponseBuilder.php``). The hosts are made up.
"""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

BASE = "http://matomo.local"
TOKEN = "0123456789abcdef0123456789abcdef"
CONFIG = {"url": BASE, "token": TOKEN, "site_id": 1}
ANSWERS = json.loads((Path(__file__).parent / "fixtures" / "matomo_reports.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _matomo(answer: object, status: int = 200) -> respx.Route:
    return respx.post(f"{BASE}/index.php").mock(return_value=httpx.Response(status, json=answer))


def _form(route: respx.Route) -> dict[str, list[str]]:
    return parse_qs(route.calls.last.request.content.decode())


@respx.mock
async def test_the_overview_asks_once_and_keeps_the_token_in_the_body() -> None:
    route = _matomo(ANSWERS["bulk_overview"])
    data = await get_adapter("matomo").fetch("overview", CONFIG, {}, _ctx())
    assert route.call_count == 1
    request = route.calls.last.request
    assert TOKEN not in str(request.url), "the token must not be in the address"
    assert request.url.params["module"] == "API"
    form = _form(route)
    assert form["token_auth"] == [TOKEN] and form["method"] == ["API.getBulkRequest"]
    assert form["format_metrics"] == ["0"]
    nested = [parse_qs(form[f"urls[{n}]"][0]) for n in range(3)]
    assert [one["method"][0] for one in nested] == ["VisitsSummary.get", "VisitsSummary.get", "Live.getCounters"]
    assert [one.get("period", [""])[0] for one in nested[:2]] == ["day", "month"]
    assert nested[2]["lastMinutes"] == ["30"] and all(one["idSite"] == ["1"] for one in nested)
    assert all("token_auth" not in one for one in nested)
    assert data.primary == {"label": "Visits today", "value": 342}
    chips = {chip["label"]: chip for chip in data.secondary}
    assert chips["Online now"]["value"] == 6
    assert chips["Visitors today"]["value"] == 281 and chips["Actions today"]["value"] == 1204
    assert chips["Visits this month"]["value"] == 9120 and chips["Visitors this month"]["value"] == 6840
    assert chips["Bounce rate"]["value"] == 38.3 and chips["Bounce rate"]["unit"] == "%"
    assert data.metrics == {"visits": 342.0, "online": 6.0}


@respx.mock
async def test_a_missing_figure_is_a_dash_and_a_missing_live_plugin_does_not_fail_the_card() -> None:
    day, month, _ = ANSWERS["bulk_overview"]
    month = {key: value for key, value in month.items() if key != "nb_uniq_visitors"}
    _matomo([day, month, ANSWERS["plugin_error"]])
    data = await get_adapter("matomo").fetch("overview", CONFIG, {}, _ctx())
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips["Visitors this month"] == "–" and chips["Online now"] == "–"
    assert data.metrics == {"visits": 342.0}


@respx.mock
async def test_a_day_without_visits_is_zero() -> None:
    _matomo([[], [], [{"visits": 0, "actions": 0, "visitors": 0, "visitsConverted": 0}]])
    data = await get_adapter("matomo").fetch("overview", CONFIG, {}, _ctx())
    assert data.primary["value"] == 0
    assert {chip["label"]: chip["value"] for chip in data.secondary}["Online now"] == 0


@respx.mock
async def test_the_pages_are_flat_sorted_by_views_and_limited() -> None:
    route = _matomo(ANSWERS["pages"])
    data = await get_adapter("matomo").fetch("pages", CONFIG, {"limit": 3, "site_id": 4}, _ctx())
    form = _form(route)
    assert form["method"] == ["Actions.getPageUrls"] and form["flat"] == ["1"] and form["idSite"] == ["4"]
    assert form["filter_limit"] == ["3"] and form["filter_sort_column"] == ["nb_hits"] and form["date"] == ["today"]
    assert form["token_auth"] == [TOKEN]
    assert [row["title"] for row in data.items] == ["/", "/blog/self-hosting-a-dashboard", "/contact"]
    assert data.items[0]["value"] == 412
    assert data.items[0]["subtitle"] == "301 visits · 38% bounce · 54s on the page"
    assert data.items[2]["subtitle"] == "1 visit · 100% bounce"


@respx.mock
async def test_no_pages_is_an_empty_list() -> None:
    _matomo([])
    data = await get_adapter("matomo").fetch("pages", CONFIG, {}, _ctx())
    assert data.items == [] and data.meta["empty"]


@respx.mock
async def test_a_refusal_with_401_or_with_200_is_an_auth_failure_that_names_the_token() -> None:
    for status in (401, 200):
        _matomo(ANSWERS["access_error"], status)
        for kind in ("overview", "pages"):
            with pytest.raises(AuthFailed) as caught:
                await get_adapter("matomo").fetch(kind, CONFIG, {}, _ctx())
            assert "token" in caught.value.hint and "view access" in caught.value.hint


@respx.mock
async def test_a_refused_part_of_the_bulk_answer_is_an_auth_failure() -> None:
    day, month, live = ANSWERS["bulk_overview"]
    _matomo([ANSWERS["access_error"], month, live])
    with pytest.raises(AuthFailed):
        await get_adapter("matomo").fetch("overview", CONFIG, {}, _ctx())


@respx.mock
async def test_another_service_and_other_failures_are_refused() -> None:
    respx.post(f"{BASE}/index.php").mock(return_value=httpx.Response(200, text="<html>Sign in</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("matomo").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"
    respx.post(f"{BASE}/index.php").mock(return_value=httpx.Response(502, text="Bad gateway"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("matomo").test(CONFIG, _ctx())
    assert caught.value.code == "http_error"
    _matomo({"result": "error", "message": "The method name is invalid."}, 400)
    with pytest.raises(AdapterError) as caught:
        await get_adapter("matomo").fetch("pages", CONFIG, {}, _ctx())
    assert caught.value.code == "matomo_error" and "invalid" in caught.value.message
    _matomo({"unexpected": True})
    with pytest.raises(AdapterError) as caught:
        await get_adapter("matomo").fetch("overview", CONFIG, {}, _ctx())
    assert caught.value.code == "not_matomo"


async def test_without_a_token_or_a_site_nothing_is_sent() -> None:
    with pytest.raises(AuthFailed):
        await get_adapter("matomo").fetch("pages", {"url": BASE, "site_id": 1}, {}, _ctx())
    with pytest.raises(AdapterError) as caught:
        await get_adapter("matomo").fetch("pages", {"url": BASE, "token": TOKEN}, {}, _ctx())
    assert caught.value.code == "bad_param"


@respx.mock
async def test_the_connection_test_names_the_version_and_the_site() -> None:
    _matomo(ANSWERS["bulk_connection"])
    assert await get_adapter("matomo").test(CONFIG, _ctx()) == "Matomo 6.0.1 answers; website 1 is Example blog."


@respx.mock
async def test_the_connection_test_refuses_a_token_without_access() -> None:
    _matomo([{"value": "6.0.1"}, ANSWERS["access_error"]])
    with pytest.raises(AuthFailed):
        await get_adapter("matomo").test(CONFIG, _ctx())


@pytest.mark.parametrize("kind", ["overview", "pages"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("matomo").demo(kind, {}, 3)
    assert data.items or data.primary
