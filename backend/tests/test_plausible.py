"""Plausible Analytics: the Stats API.

The fixtures follow the shapes in Plausible v3.2.2: ``results`` as a list of
``{"dimensions": [...], "metrics": [...]}`` in the order of the requested
metrics (``docs/stats-api.md``, ``external_query_api_controller.ex``), errors as
``{"error": "..."}`` with 401, 402, 429 and 400 (``plugs/authorize_public_api.ex``,
``controllers/api/helpers.ex``) and a bare number from
``GET /api/v1/stats/realtime/visitors``. Not measured against an instance.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

BASE = "http://plausible.local:8000"
CONFIG = {"url": BASE, "api_key": "made-up-key", "site_id": "example.local"}
FIXTURES = Path(__file__).parent / "fixtures"
AGGREGATE = json.loads((FIXTURES / "plausible_aggregate.json").read_text())
PAGES = json.loads((FIXTURES / "plausible_pages.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


@respx.mock
async def test_the_overview_shows_visitors_now_and_the_days_numbers() -> None:
    query = respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(200, json=AGGREGATE))
    realtime = respx.get(f"{BASE}/api/v1/stats/realtime/visitors").mock(return_value=httpx.Response(200, json=7))
    data = await get_adapter("plausible").fetch("overview", CONFIG, {}, _ctx())
    sent = json.loads(query.calls.last.request.content)
    assert sent["site_id"] == "example.local" and sent["date_range"] == "day"
    assert sent["metrics"] == ["visitors", "pageviews", "bounce_rate", "visit_duration"]
    assert query.calls.last.request.headers["authorization"] == "Bearer made-up-key"
    assert realtime.calls.last.request.url.params["site_id"] == "example.local"
    assert "made-up-key" not in str(realtime.calls.last.request.url)
    assert data.primary["value"] == 7
    rows = {row["label"]: row["value"] for row in data.secondary}
    assert rows == {"Visitors today": 588, "Pageviews": 1009, "Bounce rate": "61%", "Visit duration": "1m 34s"}
    assert data.metrics == {"now": 7.0, "visitors": 588.0}
    assert data.link == f"{BASE}/example.local"


@respx.mock
async def test_a_card_can_name_another_site() -> None:
    query = respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(200, json=AGGREGATE))
    respx.get(f"{BASE}/api/v1/stats/realtime/visitors").mock(return_value=httpx.Response(200, json=0))
    data = await get_adapter("plausible").fetch("overview", CONFIG, {"site_id": "other.local"}, _ctx())
    assert json.loads(query.calls.last.request.content)["site_id"] == "other.local"
    assert data.primary["value"] == 0


@respx.mock
async def test_a_quiet_site_shows_zeros() -> None:
    quiet = {"results": [{"dimensions": [], "metrics": [0, 0, 0, 0]}], "meta": {}, "query": {}}
    respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(200, json=quiet))
    respx.get(f"{BASE}/api/v1/stats/realtime/visitors").mock(return_value=httpx.Response(200, json=0))
    data = await get_adapter("plausible").fetch("overview", CONFIG, {}, _ctx())
    assert {row["label"]: row["value"] for row in data.secondary}["Visitors today"] == 0


@respx.mock
async def test_the_top_pages_are_one_row_per_path() -> None:
    query = respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(200, json=PAGES))
    data = await get_adapter("plausible").fetch("pages", CONFIG, {"limit": 3}, _ctx())
    sent = json.loads(query.calls.last.request.content)
    assert sent["dimensions"] == ["event:page"] and sent["pagination"] == {"limit": 3, "offset": 0}
    assert sent["order_by"] == [["visitors", "desc"]]
    assert [row["title"] for row in data.items] == ["/", "/blog/self-hosting-notes", "/about"]
    assert data.items[0]["value"] == 412 and data.items[0]["subtitle"] == "530 pageviews"
    assert query.call_count == 1


@respx.mock
async def test_no_page_at_all_is_an_empty_list() -> None:
    respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(200, json={"results": [], "meta": {}, "query": {}}))
    data = await get_adapter("plausible").fetch("pages", CONFIG, {}, _ctx())
    assert data.items == [] and data.meta["empty"]


@pytest.mark.parametrize("status", [401, 403])
@respx.mock
async def test_a_wrong_key_or_unreadable_site_is_refused(status: int) -> None:
    respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(status, json={
        "error": "Invalid API key or site ID. Please make sure you're using a valid API key with access to the site you've requested."}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("plausible").test(CONFIG, _ctx())
    assert "site" in caught.value.hint.lower()


@respx.mock
async def test_no_key_is_refused_before_asking() -> None:
    with pytest.raises(AuthFailed):
        await get_adapter("plausible").test({"url": BASE, "site_id": "example.local"}, _ctx())


@respx.mock
async def test_the_other_refusals_say_what_they_are() -> None:
    route = respx.post(f"{BASE}/api/v2/query")
    route.mock(return_value=httpx.Response(429, json={"error": "Too many API requests. Your API key is limited to 600 requests per hour."}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("plausible").test(CONFIG, _ctx())
    assert caught.value.code == "rate_limited" and "600" in caught.value.message
    route.mock(return_value=httpx.Response(402, json={"error": "This Plausible site is locked due to missing active subscription."}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("plausible").test(CONFIG, _ctx())
    assert caught.value.code == "payment_required"
    route.mock(return_value=httpx.Response(400, json={"error": "Invalid site_id."}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("plausible").test(CONFIG, _ctx())
    assert caught.value.code == "http_error" and "Invalid site_id" in caught.value.message
    route.mock(return_value=httpx.Response(200, text="<html>Welcome</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("plausible").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"
    route.mock(return_value=httpx.Response(200, json={"unexpected": True}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("plausible").test(CONFIG, _ctx())
    assert caught.value.code == "bad_answer"


@respx.mock
async def test_a_realtime_answer_that_is_not_a_number_is_refused() -> None:
    respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(200, json=AGGREGATE))
    respx.get(f"{BASE}/api/v1/stats/realtime/visitors").mock(return_value=httpx.Response(200, json={"visitors": 3}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("plausible").fetch("overview", CONFIG, {}, _ctx())
    assert caught.value.code == "bad_answer"


async def test_no_site_is_said_so() -> None:
    with pytest.raises(AdapterError) as caught:
        await get_adapter("plausible").test({"url": BASE, "api_key": "k"}, _ctx())
    assert caught.value.code == "no_site"


@respx.mock
async def test_the_connection_test_names_the_site() -> None:
    respx.post(f"{BASE}/api/v2/query").mock(return_value=httpx.Response(200, json={"results": [{"dimensions": [], "metrics": [588]}]}))
    assert await get_adapter("plausible").test(CONFIG, _ctx()) == "Plausible answers for example.local: 588 visitors today."


@pytest.mark.parametrize("kind", ["overview", "pages"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("plausible").demo(kind, {}, 3)
    assert data.items or data.primary
