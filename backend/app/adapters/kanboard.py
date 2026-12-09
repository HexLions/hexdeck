"""Kanboard: open and overdue tasks, and the columns of one project's board.

Kanboard's JSON-RPC 2.0 API, read-only: ``getVersion``, ``getAllProjects``,
``getAllTasks``, ``getOverdueTasks``, ``getBoard``, ``getProjectById``,
``getProjectByName`` and ``getOverdueTasksByProject``, plus ``getMyProjects``
and ``getMyOverdueTasks`` for a user who is not an administrator. Nothing is
created, moved or closed.

Written from Kanboard's source at v1.2.58 (``jsonrpc.php``,
``app/Api/Procedure/{App,Me,Project,Task,Board}Procedure.php``,
``app/Api/Middleware/AuthenticationMiddleware.php``,
``app/Api/Authorization/*.php``, ``app/ServiceProvider/AuthenticationProvider.php``,
``app/Formatter/Board*Formatter.php``, ``app/Model/TaskFinderModel.php`` and
``libs/jsonrpc/src/JsonRPC/``) and its API documentation. Not yet run against
an instance.

⚠️ Always a POST to ``/jsonrpc.php`` with a JSON body; nothing is read with a
GET, so HexDeck's response cache (which keeps GETs) does not apply. Every card
sends one JSON-RPC batch, a list of requests, and gets a list of answers
(``libs/jsonrpc/.../Request/BatchRequestParser.php``). A list of one is still a
batch. The overview and the board card make a second request when they need a
number the first one could not know the address of (the open tasks of each
project; a project given by name).

⚠️ Credentials are HTTP Basic: the user ``jsonrpc`` with the application API
token (the one on Kanboard's settings page), or a user name with that user's
personal access token (a password works too, except for a user with two-factor
authentication, who must use the token). Wrong credentials answer **HTTP 401**
with a body of ``{"error": {"code": 401, "message": "Unauthorized"}}`` and the
header ``WWW-Authenticate: Basic realm="JsonRPC"``, in a batch too: bad
credentials fail the whole call, they are not an item of it. A user who is
locked after too many failed logins gets the same 401. A server that strips the
``Authorization`` header before PHP sees it (some FastCGI set-ups) answers 401
to the right token as well; Kanboard's own remedy is the setting
``API_AUTHENTICATION_HEADER`` with another header, which this card does not send.

⚠️ What is refused is refused per item. A procedure the user may not call, or a
project it is not a member of, answers ``{"error": {"code": 403, "message":
"Forbidden"}}`` for that item inside a batch (HTTP 200), and HTTP 403 when it is
the only call outside a batch. ``getAllProjects`` and ``getOverdueTasks`` are for
application administrators and for the application token only; the ``getMy*``
ones are for users only and refuse the application token. So the cards ask for
both families in one batch and use the one that answered: with the application
token or an administrator the whole instance, with any other user the projects
it belongs to and the overdue tasks **assigned to it**.

⚠️ ``getAllTasks`` and ``getBoard`` can return a project's tasks in full, with
their descriptions. The overview asks ``getAllTasks`` once per active project to
count the open ones, up to ``PROJECT_LIMIT`` (40) projects, and says when it stopped.

⚠️ ``getBoard`` answers ``[]`` for a project that has no swimlane or no column and,
with the application token, for an id that does not exist (the check for
membership is skipped without a user). So the project is read first with
``getProjectById`` (``null`` or ``false`` when it is not there). The count of a
column is ``nb_open_tasks`` of every swimlane's copy of it: all swimlanes
together, open tasks only.

⚠️ ``getProjectByName`` answers ``false`` for a name nobody has and for one the
user may not read, alike. A project id given as digits is tried as an id first,
then as a name, so a project called ``2024`` can still be reached.

⚠️ Ids and counts come back as strings from some databases and as numbers from
others (``"1"``, ``"0"``), and ``date_due`` is seconds since the epoch, often as
a string. Everything is read through ``_int``.

⚠️ A task is overdue when ``date_due`` is not 0 and is before now; a task
without a due date has 0. Closed tasks and tasks in a disabled project are not
in the list.
"""

from __future__ import annotations

import time
from typing import Any

from .base import (
    Adapter,
    AdapterError,
    AuthFailed,
    Context,
    Field,
    WidgetData,
    WidgetType,
    base_url,
    duration_short,
    measured,
)

HINT = "The address of Kanboard as it opens in a browser, such as http://kanboard:8080. The API is at /jsonrpc.php under it."
TOKEN_HINT = ("The application API token from Kanboard's settings page, with the user jsonrpc; or a user name with that "
              "user's personal access token.")
#: How many active projects the overview counts open tasks in.
PROJECT_LIMIT = 40
#: Overdue by more than this many seconds is red, not amber.
WEEK = 7 * 86400


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def endpoint(config: dict[str, Any]) -> str:
    """``/jsonrpc.php`` under the configured address, whether or not the address already ends in it."""
    base = base_url(config)
    if base.lower().endswith("/jsonrpc.php"):
        base = base[: -len("/jsonrpc.php")]
    return f"{base}/jsonrpc.php"


def _link(config: dict[str, Any], project_id: int = 0) -> str:
    """The page of a project's board, or the dashboard. By controller and action, which work with or without URL rewriting."""
    base = endpoint(config)[: -len("/jsonrpc.php")]
    if project_id:
        return f"{base}/?controller=BoardViewController&action=show&project_id={project_id}"
    return base


class Failed(Exception):
    """One item of a batch that Kanboard answered with an error."""

    def __init__(self, code: int, message: str, data: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


class KanboardAdapter(Adapter):
    kind = "kanboard"
    label = "Kanboard"
    category = "other"
    description = "Kanboard: how many tasks are open and overdue, which tasks are late and for how long, and the columns of one project's board."
    icon = "kanboard"
    beta = True
    docs_url = "https://docs.kanboard.org/v1/api/"
    keywords = ("kanban", "project management", "tasks")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="http://kanboard:8080", help=HINT),
        Field("username", "User", default="jsonrpc", required=True,
              help="jsonrpc for the application API token, or a Kanboard user name for that user's personal access token."),
        Field("token", "API token", type="password", secret=True, required=True, help=TOKEN_HINT),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="Open tasks, overdue tasks and projects.",
                   renderer="value", default_size=(3, 2), refresh_seconds=300, metrics=("open", "overdue")),
        WidgetType(kind="overdue", label="Overdue tasks", description="The tasks past their due date, with their project and how long they are overdue; the longest first.",
                   renderer="list", default_size=(3, 3), refresh_seconds=60,
                   options=(Field("limit", "Entries", type="number", default=10),)),
        WidgetType(kind="board", label="Board", description="One project's board: its columns with the open tasks in each and the limit set on them.",
                   renderer="list", default_size=(3, 3), refresh_seconds=60,
                   options=(Field("project", "Project", required=True, placeholder="1 or Website",
                                  help="The id of the project, or its name exactly as Kanboard has it."),)),
    )

    def default_link(self, config: dict[str, Any]) -> str:
        return _link(config)

    # -- the wire ----------------------------------------------------------

    async def _batch(self, config: dict[str, Any], ctx: Context, calls: list[tuple[str, list[Any]]]) -> list[Any | Failed]:
        """One JSON-RPC batch. The answer of each call, in order: its result, or a :class:`Failed`.

        Bad credentials, a missing file and a page that is not Kanboard fail the whole call and raise.
        """
        body = [{"jsonrpc": "2.0", "method": method, "params": params, "id": index} for index, (method, params) in enumerate(calls, 1)]
        auth = (_text(config.get("username")) or "jsonrpc", str(config.get("token") or ""))
        response = await ctx.request("POST", endpoint(config), json_body=body, auth=auth, verify=not config.get("insecure"), auth_errors=False)
        if response.status_code in (401, 403):
            raise AuthFailed("Kanboard refused the user or the API token." if auth[0] != "jsonrpc" else "Kanboard refused the application API token.",
                             hint=TOKEN_HINT)
        if response.status_code >= 400:
            raise AdapterError(f"Kanboard answered with HTTP {response.status_code}.", code="http_error", hint=HINT)
        try:
            answer = response.json()
        except ValueError as failure:
            raise AdapterError("Kanboard did not answer with JSON.", code="not_json",
                               hint="The address probably points at a login page or a proxy; the API is at /jsonrpc.php.") from failure
        if isinstance(answer, dict):
            # A whole-call error: a body that was not JSON-RPC (-32700, -32600). Credentials never get here, they are HTTP 401.
            error = answer.get("error") if isinstance(answer.get("error"), dict) else {}
            raise AdapterError(f"Kanboard answered with an error: {_text(error.get('message')) or 'unknown'}.", code="rpc_error", hint=HINT)
        if not isinstance(answer, list):
            raise AdapterError("This is not Kanboard's JSON-RPC API.", code="not_kanboard", hint=HINT)
        by_id = {one.get("id"): one for one in answer if isinstance(one, dict)}
        out: list[Any | Failed] = []
        for index in range(1, len(calls) + 1):
            one = by_id.get(index)
            if one is None:
                raise AdapterError("Kanboard left a call of the batch unanswered.", code="no_answer", hint=HINT)
            error = one.get("error")
            if isinstance(error, dict):
                out.append(Failed(_int(error.get("code")), _text(error.get("message")), _text(error.get("data"))))
            else:
                out.append(one.get("result"))
        return out

    @staticmethod
    def _need(value: Any | Failed, what: str) -> Any:
        """The result of a call that has to have worked; a refusal or a fault becomes an error with its reason."""
        if not isinstance(value, Failed):
            return value
        if value.code == 403:
            raise AdapterError(f"This user may not read {what} in Kanboard.", code="forbidden",
                               hint="An application administrator, or a member of the project, may.")
        raise AdapterError(f"Kanboard could not give {what}: {value.message}{f' ({value.data})' if value.data else ''}.",
                           code="rpc_error", hint=HINT)

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        version, projects, mine = await self._batch(config, ctx, [("getVersion", []), ("getAllProjects", []), ("getMyProjects", [])])
        version = _text(self._need(version, "its version")).removeprefix("v")
        if isinstance(projects, Failed) and isinstance(mine, Failed):
            raise AuthFailed("Kanboard answers, but this user may list no projects.", hint=TOKEN_HINT)
        listed = projects if not isinstance(projects, Failed) else mine
        count = len(listed) if isinstance(listed, list) else 0
        return f"Kanboard {version or '?'} answers; {count} projects."

    # -- the data ----------------------------------------------------------

    async def _scope(self, config: dict[str, Any], ctx: Context) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
        """The active projects and the overdue tasks this user may see, and whether the tasks are only its own.

        Both families are asked in one batch and the one that answered is used (see the module's refusals paragraph).
        """
        username = _text(config.get("username")) or "jsonrpc"
        calls: list[tuple[str, list[Any]]] = [("getAllProjects", []), ("getOverdueTasks", [])]
        if username != "jsonrpc":
            calls += [("getMyProjects", []), ("getMyOverdueTasks", [])]
        answers = await self._batch(config, ctx, calls)
        projects, overdue = answers[0], answers[1]
        mine = False
        if isinstance(overdue, Failed) and len(answers) == 4:
            overdue, mine = answers[3], True
        if isinstance(projects, Failed) and len(answers) == 4:
            projects = answers[2]
        projects = self._need(projects, "the projects")
        overdue = self._need(overdue, "the overdue tasks")
        return ([one for one in projects or [] if isinstance(one, dict) and _int(one.get("is_active", 1))],
                [one for one in overdue or [] if isinstance(one, dict)], mine)

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        if widget_kind == "board":
            return await self._board(config, options, ctx)
        projects, overdue, mine = await self._scope(config, ctx)
        if widget_kind == "overdue":
            return _overdue(overdue, mine, max(1, min(100, _int(options.get("limit")) or 10)), time.time(), config)
        counted = projects[:PROJECT_LIMIT]
        calls: list[tuple[str, list[Any]]] = [("getAllTasks", [_int(one.get("id"))]) for one in counted]
        answers = await self._batch(config, ctx, calls) if calls else []
        open_tasks = 0
        for answer in answers:
            # A project the user lost access to between the two calls is skipped, not fatal.
            if isinstance(answer, list):
                open_tasks += len(answer)
        return _overview(open_tasks, len(overdue), len(projects), len(projects) > PROJECT_LIMIT, mine)

    async def _find(self, config: dict[str, Any], ctx: Context, wanted: str) -> tuple[dict[str, Any], list[Any], list[Any]]:
        """The project, its board and its overdue tasks. One batch for an id, two for a name."""
        project_id = 0
        if wanted.isdecimal() and wanted.isascii():
            project_id = int(wanted)
            project, board, late = await self._batch(config, ctx, [("getProjectById", [project_id]), ("getBoard", [project_id]),
                                                                   ("getOverdueTasksByProject", [project_id])])
            found = self._need(project, f"project {wanted}")
            if found:
                return found, self._need(board, "the board") or [], self._need(late, "the overdue tasks") or []
        (project,) = await self._batch(config, ctx, [("getProjectByName", [wanted])])
        found = self._need(project, f"project {wanted}")
        if not isinstance(found, dict) or not found.get("id"):
            raise AdapterError(f"Kanboard has no project {wanted!r}, or this user may not read it.", code="no_project",
                               hint="The id of the project, or its name exactly as Kanboard has it.")
        project_id = _int(found.get("id"))
        board, late = await self._batch(config, ctx, [("getBoard", [project_id]), ("getOverdueTasksByProject", [project_id])])
        return found, self._need(board, "the board") or [], self._need(late, "the overdue tasks") or []

    async def _board(self, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        wanted = _text(options.get("project"))
        if not wanted:
            raise AdapterError("This card needs a project.", code="no_project", hint="The id of the project, or its name exactly as Kanboard has it.")
        project, board, late = await self._find(config, ctx, wanted)
        return _board(project, board, late, config)

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        now = time.time()
        late = _demo_overdue(now)
        if widget_kind == "overdue":
            return _overdue(late, False, max(1, min(100, _int(options.get("limit")) or 10)), now, {"url": "http://kanboard.local"})
        if widget_kind == "board":
            board = [{"id": 1, "columns": [
                {"id": 1, "title": "Backlog", "nb_open_tasks": 12, "task_limit": 0},
                {"id": 2, "title": "Ready", "nb_open_tasks": 4, "task_limit": 5},
                {"id": 3, "title": "Work in progress", "nb_open_tasks": 3 + tick % 4, "task_limit": 4},
                {"id": 4, "title": "Done", "nb_open_tasks": 9, "task_limit": 0},
            ]}]
            return _board({"id": 2, "name": "Website relaunch"}, board, late[:2], {"url": "http://kanboard.local"})
        return _overview(68 + tick % 3, len(late), 6, False, False)


ADAPTER = KanboardAdapter()


def _demo_overdue(now: float) -> list[dict[str, Any]]:
    moment = int(now)
    return [
        {"id": 41, "title": "Renew the TLS certificate", "date_due": moment - 9 * 86400, "project_id": 2, "project_name": "Website relaunch",
         "assignee_name": "Maria Rossi", "assignee_username": "maria"},
        {"id": 57, "title": "Send the invoice", "date_due": moment - 3 * 86400 - 3600, "project_id": 3, "project_name": "Office",
         "assignee_name": "", "assignee_username": ""},
        {"id": 63, "title": "Review the pull request", "date_due": moment - 5 * 3600, "project_id": 2, "project_name": "Website relaunch",
         "assignee_name": "", "assignee_username": "jan"},
    ]


def _overview(open_tasks: int, overdue: int, projects: int, cut: bool, mine: bool) -> WidgetData:
    notes = []
    if mine:
        notes.append("This user is not an administrator: only the overdue tasks assigned to it are counted.")
    if cut:
        notes.append("Open tasks are counted in a limited number of projects only.")
    return WidgetData(
        status="warn" if overdue else "ok",
        primary={"label": "Open tasks", "value": open_tasks, "metric": "open"},
        secondary=[
            {"label": "Overdue", "value": overdue, "metric": "overdue"},
            {"label": "Projects", "value": projects},
        ],
        metrics=measured({"open": open_tasks, "overdue": overdue}),
        meta={"notice": " ".join(notes)} if notes else {},
    )


def _overdue(tasks: list[dict[str, Any]], mine: bool, limit: int, now: float, config: dict[str, Any]) -> WidgetData:
    rows = []
    # A task without a due date (0) is never overdue, whatever a list hands out.
    for task in sorted((one for one in tasks if _int(one.get("date_due")) > 0), key=lambda one: _int(one.get("date_due"))):
        late = max(0, int(now) - _int(task.get("date_due")))
        who = _text(task.get("assignee_name")) or _text(task.get("assignee_username"))
        rows.append({
            "id": str(task.get("id")),
            "title": _text(task.get("title")) or f"#{task.get('id')}",
            "subtitle": " · ".join(part for part in (_text(task.get("project_name")), who) if part),
            "value": f"{duration_short(late)} overdue",
            "status": "bad" if late > WEEK else "warn",
            "url": f"{endpoint(config)[: -len('/jsonrpc.php')]}/?controller=TaskViewController&action=show&task_id={_int(task.get('id'))}",
        })
    status = "bad" if any(row["status"] == "bad" for row in rows) else "warn" if rows else "ok"
    return WidgetData(
        status=status, items=rows[:limit],
        secondary=[{"label": "Overdue", "value": len(rows)}],
        meta={"empty": "Nothing is overdue.",
              **({"notice": "This user is not an administrator: only the tasks assigned to it are listed."} if mine else {})},
    )


def _board(project: dict[str, Any], board: list[Any], late: list[Any], config: dict[str, Any]) -> WidgetData:
    """The columns with their open tasks. The count of a column is the same in every swimlane's copy of it, so the first one is read."""
    swimlanes = [one for one in board if isinstance(one, dict)]
    columns = [one for one in (swimlanes[0].get("columns") if swimlanes else None) or [] if isinstance(one, dict)]
    rows = []
    total = 0
    for column in columns:
        count = _int(column.get("nb_open_tasks"))
        limit = _int(column.get("task_limit"))
        total += count
        rows.append({
            "id": str(column.get("id")),
            "title": _text(column.get("title")) or "?",
            "subtitle": f"Limit {limit}" if limit else "",
            "value": count,
            "status": "bad" if limit and count > limit else "ok",
        })
    worst = "bad" if any(row["status"] == "bad" for row in rows) else "warn" if any(row["status"] == "warn" for row in rows) else "ok"
    secondary = [{"label": "Open tasks", "value": total}, {"label": "Overdue", "value": len(late)}]
    return WidgetData(
        status=worst if rows else "unknown", items=rows, secondary=secondary,
        link=_link(config, _int(project.get("id"))),
        meta={"empty": "This project has no column or no swimlane."},
    )
