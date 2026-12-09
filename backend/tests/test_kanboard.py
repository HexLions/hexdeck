"""Kanboard: the JSON-RPC API at /jsonrpc.php.

``fixtures/kanboard_api.json`` is written after the shapes in Kanboard's source
at v1.2.58, not taken from a running instance: the project rows from
``ProjectApiFormatter``, the overdue rows from the columns of
``TaskFinderModel::getOverdueTasksQuery``, the board from ``BoardFormatter``,
``BoardSwimlaneFormatter`` and ``BoardColumnFormatter`` (the same column in
every swimlane, with ``nb_open_tasks`` the count of the whole column), and the
errors from ``libs/jsonrpc/src/JsonRPC/Response/ResponseBuilder.php`` and
``BatchRequestParser.php``: HTTP 401 with ``error.code`` 401 for wrong
credentials, and ``error.code`` 403 per item inside a batch. Ids and counts are
strings, as some databases return them. ``{{DUE_9D}}`` and ``{{DUE_5H}}`` stand
for a due date nine days and five hours ago.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

KB = "http://kanboard.local"
API = f"{KB}/jsonrpc.php"
APP = {"url": KB, "username": "jsonrpc", "token": "made-up-app-token"}
USER = {"url": KB, "username": "maria", "token": "made-up-user-token"}
FORBIDDEN = {"code": 403, "message": "Forbidden"}


def _fixture() -> dict[str, Any]:
    now = int(time.time())
    text = (Path(__file__).parent / "fixtures" / "kanboard_api.json").read_text()
    text = text.replace('"{{DUE_9D}}"', f'"{now - 9 * 86400}"').replace('"{{DUE_5H}}"', f'"{now - 5 * 3600}"')
    return json.loads(text)


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _server(refuse: tuple[str, ...] = (), override: dict[str, Any] | None = None) -> list[list[dict[str, Any]]]:
    """Answer every batch from the fixture; the methods in ``refuse`` answer 403. Returns the batches received."""
    data = _fixture()
    data.update(override or {})
    seen: list[list[dict[str, Any]]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        batch = json.loads(request.content)
        seen.append(batch)
        out = []
        for call in batch:
            method, params = call["method"], call["params"]
            if method in refuse:
                out.append({"jsonrpc": "2.0", "error": FORBIDDEN, "id": call["id"]})
            elif method == "getAllTasks":
                out.append({"jsonrpc": "2.0", "result": [{"id": str(n)} for n in range(data["tasks"][str(params[0])])], "id": call["id"]})
            else:
                out.append({"jsonrpc": "2.0", "result": data[method], "id": call["id"]})
        return httpx.Response(200, json=out)

    respx.post(API).mock(side_effect=answer)
    return seen


@respx.mock
async def test_the_overview_counts_open_overdue_and_active_projects() -> None:
    seen = _server()
    data = await get_adapter("kanboard").fetch("overview", APP, {}, _ctx())
    assert data.status == "warn", "overdue is amber here, red only on the list after a week"
    assert data.primary["value"] == 11, "9 + 2 open tasks, in the two active projects only"
    assert {chip["label"]: chip["value"] for chip in data.secondary} == {"Overdue": 2, "Projects": 2}
    assert data.metrics == {"open": 11.0, "overdue": 2.0}
    assert [call["method"] for call in seen[0]] == ["getAllProjects", "getOverdueTasks"], "the application token asks for no user procedure"
    assert [call["method"] for call in seen[1]] == ["getAllTasks", "getAllTasks"] and [call["params"] for call in seen[1]] == [[1], [2]]
    assert not data.meta.get("notice")


@respx.mock
async def test_the_credentials_go_as_basic_auth_and_never_in_the_url() -> None:
    _server()
    route = respx.routes[0]
    await get_adapter("kanboard").fetch("overview", APP, {}, _ctx())
    request = route.calls.last.request
    assert request.headers["authorization"].startswith("Basic ")
    assert "made-up-app-token" not in str(request.url)
    assert request.method == "POST"


@respx.mock
async def test_an_address_that_already_ends_in_jsonrpc_is_not_doubled() -> None:
    _server()
    data = await get_adapter("kanboard").fetch("overview", {**APP, "url": f"{KB}/jsonrpc.php"}, {}, _ctx())
    assert data.primary["value"] == 11


@respx.mock
async def test_a_user_who_is_not_an_administrator_gets_its_own_projects_and_tasks() -> None:
    seen = _server(refuse=("getAllProjects", "getOverdueTasks"))
    data = await get_adapter("kanboard").fetch("overdue", USER, {}, _ctx())
    assert [call["method"] for call in seen[0]] == ["getAllProjects", "getOverdueTasks", "getMyProjects", "getMyOverdueTasks"]
    assert [row["id"] for row in data.items] == ["11"]
    assert "assigned to it" in data.meta["notice"]
    overview = await get_adapter("kanboard").fetch("overview", USER, {}, _ctx())
    assert {chip["label"]: chip["value"] for chip in overview.secondary} == {"Overdue": 1, "Projects": 1}
    assert "not an administrator" in overview.meta["notice"]


@respx.mock
async def test_an_administrator_user_sees_every_overdue_task() -> None:
    _server(refuse=("getMyOverdueTasks", "getMyProjects"))
    data = await get_adapter("kanboard").fetch("overdue", USER, {}, _ctx())
    assert len(data.items) == 2 and not data.meta.get("notice")


@respx.mock
async def test_the_overdue_list_says_how_long_and_the_longest_comes_first() -> None:
    _server()
    data = await get_adapter("kanboard").fetch("overdue", APP, {}, _ctx())
    first, second = data.items
    assert first["title"] == "Renew the TLS certificate" and first["value"] == "9d overdue" and first["status"] == "bad"
    assert first["subtitle"] == "Website relaunch · Maria Rossi"
    assert second["value"] == "5h overdue" and second["status"] == "warn" and second["subtitle"] == "Office"
    assert "task_id=10" in first["url"]
    assert data.status == "bad"
    limited = await get_adapter("kanboard").fetch("overdue", APP, {"limit": 1}, _ctx())
    assert len(limited.items) == 1 and limited.secondary == [{"label": "Overdue", "value": 2}]


@respx.mock
async def test_an_empty_overdue_list_is_green() -> None:
    _server(override={"getOverdueTasks": []})
    data = await get_adapter("kanboard").fetch("overdue", APP, {}, _ctx())
    assert data.status == "ok" and data.items == []


@respx.mock
async def test_the_board_by_id_is_one_batch_and_counts_each_column_once() -> None:
    seen = _server()
    data = await get_adapter("kanboard").fetch("board", APP, {"project": "1"}, _ctx())
    assert len(seen) == 1
    assert [call["method"] for call in seen[0]] == ["getProjectById", "getBoard", "getOverdueTasksByProject"]
    assert [(row["title"], row["value"]) for row in data.items] == [("Backlog", 5), ("Work in progress", 3), ("Done", 1)]
    assert data.items[1]["subtitle"] == "Limit 2" and data.items[1]["status"] == "bad", "three open tasks over a limit of two"
    assert data.status == "bad"
    assert {chip["label"]: chip["value"] for chip in data.secondary} == {"Open tasks": 9, "Overdue": 1}
    assert data.link == f"{KB}/?controller=BoardViewController&action=show&project_id=1"


@respx.mock
async def test_the_board_by_name_asks_for_the_project_first() -> None:
    seen = _server()
    data = await get_adapter("kanboard").fetch("board", APP, {"project": "Website relaunch"}, _ctx())
    assert [[call["method"] for call in batch] for batch in seen] == [["getProjectByName"], ["getBoard", "getOverdueTasksByProject"]]
    assert seen[0][0]["params"] == ["Website relaunch"] and seen[1][0]["params"] == [1]
    assert len(data.items) == 3


@respx.mock
async def test_digits_that_are_no_project_id_are_tried_as_a_name() -> None:
    seen = _server(override={"getProjectById": None})
    await get_adapter("kanboard").fetch("board", APP, {"project": "2024"}, _ctx())
    assert seen[1][0] == {"jsonrpc": "2.0", "method": "getProjectByName", "params": ["2024"], "id": 1}


@respx.mock
async def test_a_project_that_does_not_exist_is_said_so() -> None:
    _server(override={"getProjectByName": False})
    with pytest.raises(AdapterError) as caught:
        await get_adapter("kanboard").fetch("board", APP, {"project": "Nowhere"}, _ctx())
    assert caught.value.code == "no_project"
    with pytest.raises(AdapterError) as caught:
        await get_adapter("kanboard").fetch("board", APP, {"project": ""}, _ctx())
    assert caught.value.code == "no_project"


@respx.mock
async def test_a_project_the_user_is_not_a_member_of_is_forbidden() -> None:
    _server(refuse=("getProjectById", "getBoard", "getOverdueTasksByProject"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("kanboard").fetch("board", USER, {"project": "1"}, _ctx())
    assert caught.value.code == "forbidden"


@respx.mock
async def test_a_board_without_columns_is_unknown_not_green() -> None:
    _server(override={"getBoard": []})
    data = await get_adapter("kanboard").fetch("board", APP, {"project": "1"}, _ctx())
    assert data.status == "unknown" and data.items == [] and "no column" in data.meta["empty"]


@respx.mock
async def test_wrong_credentials_are_http_401_for_the_whole_call() -> None:
    respx.post(API).mock(return_value=httpx.Response(
        401, json={"jsonrpc": "2.0", "error": {"code": 401, "message": "Unauthorized"}, "id": None},
        headers={"www-authenticate": 'Basic realm="JsonRPC"'}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("kanboard").test(APP, _ctx())
    assert "application API token" in caught.value.message
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("kanboard").fetch("overdue", USER, {}, _ctx())
    assert "user or the API token" in caught.value.message and caught.value.hint


@respx.mock
async def test_a_page_that_is_not_the_api_is_refused() -> None:
    respx.post(API).mock(return_value=httpx.Response(200, text="<html>Sign in</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("kanboard").test(APP, _ctx())
    assert caught.value.code == "not_json"
    respx.post(API).mock(return_value=httpx.Response(404, text="not found"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("kanboard").test(APP, _ctx())
    assert caught.value.code == "http_error"
    respx.post(API).mock(return_value=httpx.Response(200, json={"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": None}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("kanboard").test(APP, _ctx())
    assert caught.value.code == "rpc_error"


@respx.mock
async def test_a_failing_call_in_the_batch_carries_kanboards_reason() -> None:
    respx.post(API).mock(return_value=httpx.Response(200, json=[
        {"jsonrpc": "2.0", "error": {"code": -32602, "message": "Invalid params", "data": "Wrong number of arguments"}, "id": 1},
        {"jsonrpc": "2.0", "result": [], "id": 2}]))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("kanboard").fetch("overdue", APP, {}, _ctx())
    assert caught.value.code == "rpc_error" and "Wrong number of arguments" in caught.value.message


@respx.mock
async def test_the_connection_test_names_the_version_and_counts_projects() -> None:
    seen = _server(refuse=("getMyProjects",))
    assert await get_adapter("kanboard").test(APP, _ctx()) == "Kanboard 1.2.58 answers; 3 projects."
    assert [call["method"] for call in seen[0]] == ["getVersion", "getAllProjects", "getMyProjects"]
    _server(refuse=("getAllProjects",))
    assert await get_adapter("kanboard").test(USER, _ctx()) == "Kanboard 1.2.58 answers; 1 projects."
    _server(refuse=("getAllProjects", "getMyProjects"))
    with pytest.raises(AuthFailed):
        await get_adapter("kanboard").test(USER, _ctx())


@pytest.mark.parametrize(("kind", "options"), [("overview", {}), ("overdue", {}), ("board", {"project": "2"})])
def test_every_card_has_a_demo(kind: str, options: dict[str, Any]) -> None:
    data = get_adapter("kanboard").demo(kind, options, 3)
    assert data.items or data.primary
    assert data.status in ("ok", "warn", "bad")


def test_a_task_without_a_due_date_is_never_overdue() -> None:
    from app.adapters.kanboard import _overdue

    data = _overdue([{"id": 1, "title": "No date", "date_due": 0}, {"id": 2, "title": "Late", "date_due": "1000"}], False, 10, 2000.0,
                    {"url": "http://kanboard.local"})
    assert [row["title"] for row in data.items] == ["Late"]


@respx.mock
async def test_a_project_named_with_other_digits_is_looked_up_by_name() -> None:
    seen = _server()
    await get_adapter("kanboard").fetch("board", APP, {"project": "²"}, _ctx())
    assert all(call["method"] != "getProjectById" for batch in seen for call in batch)
