"""HAProxy: the statistics page as CSV.

``haproxy_stats.csv`` is what HAProxy 3.0.11 (Debian 13) answered at
``/stats;csv`` locally on 2026-11-29: the frontend "web" routing to the backend
"app" (app1 up, app2 put in maintenance over the admin socket) and to "api"
(api1 and the backup api2 unreachable), and the stats page's own section. The
server addresses were replaced. The 401 with the realm "HAProxy Statistics" was
measured the same day with a wrong password.
"""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context
from app.adapters.haproxy import parse

PAGE = "http://haproxy.local:8404/stats"
CONFIG = {"url": PAGE, "username": "admin", "password": "made-up"}
CSV = (Path(__file__).parent / "fixtures" / "haproxy_stats.csv").read_text()


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _haproxy(text: str = CSV) -> respx.Route:
    return respx.get(f"{PAGE};csv").mock(return_value=httpx.Response(200, text=text))


@respx.mock
async def test_the_overview_counts_sessions_backends_and_servers_down() -> None:
    route = _haproxy()
    data = await get_adapter("haproxy").fetch("overview", CONFIG, {}, _ctx())
    assert route.calls.last.request.headers["authorization"].startswith("Basic ")
    assert data.status == "bad", "the api backend is down"
    assert data.primary["value"] == 1
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips == {"Requests/s": 31, "Backends up": "2/3", "Servers down": 2, "5xx": 20}


@respx.mock
async def test_the_backends_say_how_many_servers_answer_and_leave_maintenance_out() -> None:
    _haproxy()
    data = await get_adapter("haproxy").fetch("backends", CONFIG, {}, _ctx())
    rows = {row["title"]: row for row in data.items}
    assert [row["title"] for row in data.items][0] == "api"
    assert rows["api"]["status"] == "bad" and rows["api"]["value"] == "Down"
    assert rows["api"]["subtitle"] == "0/2 servers up · 0 sessions · 20 5xx"
    assert rows["app"]["status"] == "ok", "app2 was put in maintenance by hand"
    assert rows["app"]["subtitle"] == "1/1 servers up · 0 sessions"


@respx.mock
async def test_the_servers_show_their_check_and_a_down_backup_is_amber() -> None:
    _haproxy()
    data = await get_adapter("haproxy").fetch("servers", CONFIG, {}, _ctx())
    rows = {row["id"]: row for row in data.items}
    assert data.items[0]["id"] == "api/api1"
    assert rows["api/api1"]["status"] == "bad"
    assert rows["api/api1"]["subtitle"] == "api · Layer4 connection problem"
    assert rows["api/api2"]["status"] == "warn" and "backup" in rows["api/api2"]["subtitle"]
    assert rows["app/app2"]["status"] == "unknown" and rows["app/app2"]["value"].startswith("Maintenance")
    assert rows["app/app1"]["value"] == "Up · 4s"
    assert data.status == "bad"


@respx.mock
async def test_only_trouble_leaves_the_servers_that_are_up_out() -> None:
    _haproxy()
    data = await get_adapter("haproxy").fetch("servers", CONFIG, {"only_trouble": True}, _ctx())
    assert "app/app1" not in [row["id"] for row in data.items]
    assert len(data.items) == 3


def test_a_status_in_transition_counts_by_its_first_word() -> None:
    header = CSV.splitlines()[0]
    rows = parse(header + "\nweb,w1," + ",".join([""] * 15) + ",UP 1/3\nweb,w2," + ",".join([""] * 15) + ",MAINT(via)\n")
    from app.adapters.haproxy import _state

    assert [_state(row) for row in rows] == ["UP", "MAINT"]


@respx.mock
async def test_a_wrong_password_is_said_as_such() -> None:
    respx.get(f"{PAGE};csv").mock(return_value=httpx.Response(401, text="<html>401</html>",
                                                              headers={"www-authenticate": 'Basic realm="HAProxy Statistics"'}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("haproxy").test(CONFIG, _ctx())
    assert "refused" in caught.value.message
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("haproxy").test({"url": PAGE}, _ctx())
    assert "asks for" in caught.value.message


@respx.mock
async def test_a_page_that_is_not_the_stats_page_is_refused() -> None:
    _haproxy("<html><body>Welcome to nginx!</body></html>")
    with pytest.raises(AdapterError) as caught:
        await get_adapter("haproxy").test(CONFIG, _ctx())
    assert caught.value.code == "not_haproxy"
    respx.get(f"{PAGE};csv").mock(return_value=httpx.Response(503, text="<html>No server is available</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("haproxy").test(CONFIG, _ctx())
    assert caught.value.code == "http_error"


@respx.mock
async def test_the_connection_test_counts_frontends_and_backends() -> None:
    _haproxy()
    assert await get_adapter("haproxy").test(CONFIG, _ctx()) == "HAProxy answers, with 2 frontends and 3 backends."


@pytest.mark.parametrize("kind", ["overview", "backends", "servers"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("haproxy").demo(kind, {}, 3)
    assert data.items or data.primary
