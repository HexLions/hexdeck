"""HAProxy: frontends, backends and servers from its statistics page, as CSV.

HAProxy's stats page (``stats enable`` and ``stats uri`` in a ``listen`` or
``frontend`` section) gives the same table as CSV when ``;csv`` is put after
its address: ``/stats;csv``. One line per frontend, server and backend, the
first line the column names after ``# ``. Read-only; the admin forms of the
page are never used.

⚠️ The address asked for is the stats page itself, the one opened in a browser
(``http://haproxy:8404/stats``), not a frontend: ``;csv`` is appended to it. A
``stats auth`` user and password go as Basic; a wrong one answers 401 with the
realm "HAProxy Statistics".

⚠️ ``status`` is a word, and not only UP or DOWN: ``MAINT`` (put in
maintenance by hand), ``MAINT(via)`` (tracking one that is), ``DRAIN``
(taking no new sessions), ``NOLB``, ``no check`` for a server without health
checks, and ``UP 1/3`` or ``DOWN 1/2`` while a check is going from one to the
other. Only the first word counts here.

⚠️ The counters (sessions, requests, responses by class) run from HAProxy's
start or its last reload; ``rate`` and ``req_rate`` are per second over the
last second. ``lastchg`` is how many seconds ago the status changed.

⚠️ A backup server that is down is not an outage while the others serve; it
is amber, not red. A backend is red when HAProxy says it is DOWN, because then
nothing answers behind it.

Checked against HAProxy 3.0.11 (Debian 13) running locally on 2026-11-29, with
a frontend routing to two backends, one with two healthy servers of which one
was put in maintenance, one whose server and backup server were unreachable,
and a wrong stats password.
"""

from __future__ import annotations

import csv
import io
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

HINT = "The address of HAProxy's stats page as it opens in a browser, such as http://haproxy:8404/stats (stats uri)."

#: The first word of ``status`` and the colour a server row takes for it.
SERVER_STATES = {"UP": "ok", "OPEN": "ok", "DOWN": "bad", "MAINT": "unknown", "DRAIN": "warn", "NOLB": "warn", "no": "ok"}
#: How the first word reads on the card.
STATE_WORDS = {"UP": "Up", "OPEN": "Open", "DOWN": "Down", "MAINT": "Maintenance", "DRAIN": "Draining", "NOLB": "No new sessions",
               "no": "Up, not checked"}


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _state(row: dict[str, str]) -> str:
    """The first word of the status: ``UP 1/3`` is UP, ``MAINT(via)`` is MAINT."""
    word = str(row.get("status") or "").strip().split(" ", 1)[0]
    return word.split("(", 1)[0]


def parse(text: str) -> list[dict[str, str]]:
    """The rows of ``/stats;csv``, each keyed by the column names of its first line."""
    lines = text.lstrip().splitlines()
    if not lines or not lines[0].startswith("# pxname,svname,"):
        raise AdapterError("This is not HAProxy's statistics page.", code="not_haproxy", hint=HINT)
    header = lines[0][2:].split(",")
    return [dict(zip(header, values, strict=False)) for values in csv.reader(io.StringIO("\n".join(lines[1:]))) if values]


class HaproxyAdapter(Adapter):
    kind = "haproxy"
    label = "HAProxy"
    category = "network"
    description = "HAProxy from its statistics page: sessions and requests, which backends answer, and every server with its health check."
    icon = "haproxy"
    beta = True
    docs_url = "https://docs.haproxy.org/3.0/management.html#9.1"
    keywords = ("load balancer", "reverse proxy")
    fields = (
        Field("url", "Stats page", type="url", required=True, placeholder="http://haproxy:8404/stats", help=HINT),
        Field("username", "Username", help="The user of stats auth, if the page asks for one."),
        Field("password", "Password", type="password", secret=True),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="Sessions now, requests per second, how many backends answer, the servers down and the 5xx answers since the start.",
                   renderer="value", default_size=(3, 2), refresh_seconds=30, metrics=("sessions", "requests")),
        WidgetType(kind="backends", label="Backends", description="Every backend with how many of its servers are up, its sessions and its 5xx answers; down ones first.",
                   renderer="list", default_size=(3, 3), refresh_seconds=30),
        WidgetType(kind="servers", label="Servers", description="Every server with its state, its last health check and since when; those not up first.",
                   renderer="list", default_size=(3, 3), refresh_seconds=30,
                   options=(Field("only_trouble", "Only servers that are not up", type="bool", default=False),
                            Field("limit", "Entries", type="number", default=12))),
    )

    async def _rows(self, config: dict[str, Any], ctx: Context, cache: float = 10) -> list[dict[str, str]]:
        auth = (str(config.get("username")), str(config.get("password") or "")) if config.get("username") else None
        response = await ctx.request("GET", f"{base_url(config)};csv", auth=auth, verify=not config.get("insecure"),
                                     cache_seconds=cache, auth_errors=False)
        if response.status_code in (401, 403):
            raise AuthFailed("HAProxy refused the stats user or password." if auth else "HAProxy's stats page asks for a user and password.",
                             hint="The user and password of stats auth in HAProxy's configuration.")
        if response.status_code >= 400:
            raise AdapterError(f"HAProxy answered with HTTP {response.status_code}.", code="http_error", hint=HINT)
        return parse(response.text)

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        rows = await self._rows(config, ctx, cache=0)
        frontends = sum(1 for row in rows if row.get("svname") == "FRONTEND")
        backends = sum(1 for row in rows if row.get("svname") == "BACKEND")
        return f"HAProxy answers, with {frontends} frontends and {backends} backends."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        rows = await self._rows(config, ctx)
        if widget_kind == "backends":
            return _backends(rows)
        if widget_kind == "servers":
            return _servers(rows, options)
        return _overview(rows)

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        def row(px: str, sv: str, status: str, **values: Any) -> dict[str, str]:
            return {"pxname": px, "svname": sv, "status": status, **{key: str(value) for key, value in values.items()}}

        rows = [
            row("https-in", "FRONTEND", "OPEN", scur=42 + tick % 7, req_rate=18 + tick % 5),
            row("web", "nginx-1", "UP", scur=21, check_status="L7OK", lastchg=86_400 * 3, act=1),
            row("web", "nginx-2", "UP", scur=19, check_status="L7OK", lastchg=86_400 * 3, act=1),
            row("web", "BACKEND", "UP", scur=40, hrsp_5xx=3),
            row("api", "api-1", "UP", scur=2, check_status="L7OK", lastchg=7_200, act=1),
            row("api", "api-2", "DOWN", check_status="L4TOUT", check_desc="Layer4 timeout", lastchg=540, act=1),
            row("api", "BACKEND", "UP", scur=2, hrsp_5xx=17),
            row("legacy", "old-1", "MAINT", lastchg=86_400 * 12, act=1),
            row("legacy", "BACKEND", "DOWN"),
        ]
        if widget_kind == "backends":
            return _backends(rows)
        if widget_kind == "servers":
            return _servers(rows, options)
        return _overview(rows)


ADAPTER = HaproxyAdapter()


def _servers_of(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [row for row in rows if row.get("svname") not in ("FRONTEND", "BACKEND")]


def _overview(rows: list[dict[str, str]]) -> WidgetData:
    """Sessions and requests over the frontends, backends that answer, servers down, 5xx over the backends.

    The stats page's own ``listen`` section is a frontend and a backend too, and is counted like any other.
    """
    frontends = [row for row in rows if row.get("svname") == "FRONTEND"]
    backends = [row for row in rows if row.get("svname") == "BACKEND"]
    sessions = sum(_int(row.get("scur")) for row in frontends)
    requests = sum(_int(row.get("req_rate")) for row in frontends)
    up = sum(1 for row in backends if _state(row) == "UP")
    down_servers = sum(1 for row in _servers_of(rows) if _state(row) == "DOWN")
    errors = sum(_int(row.get("hrsp_5xx")) for row in backends)
    any_backend_down = any(_state(row) == "DOWN" for row in backends)
    return WidgetData(
        status="bad" if any_backend_down else "warn" if down_servers else "ok",
        primary={"label": "Sessions", "value": sessions, "metric": "sessions"},
        secondary=[
            {"label": "Requests/s", "value": requests, "metric": "requests"},
            {"label": "Backends up", "value": f"{up}/{len(backends)}"},
            {"label": "Servers down", "value": down_servers},
            {"label": "5xx", "value": errors},
        ],
        metrics=measured({"sessions": sessions, "requests": requests}),
    )


def _backends(rows: list[dict[str, str]]) -> WidgetData:
    """Each backend with its servers up out of all, its sessions now and its 5xx since the start."""
    servers: dict[str, list[dict[str, str]]] = {}
    for row in _servers_of(rows):
        servers.setdefault(str(row.get("pxname")), []).append(row)
    items = []
    for row in rows:
        if row.get("svname") != "BACKEND":
            continue
        name = str(row.get("pxname") or "?")
        # A server put in maintenance by hand is left out of the count: it is not missing, it was taken away.
        own = [one for one in servers.get(name, []) if _state(one) != "MAINT"]
        up = sum(1 for one in own if _state(one) in ("UP", "no", "DRAIN", "NOLB"))
        state = _state(row)
        errors = _int(row.get("hrsp_5xx"))
        parts = [f"{up}/{len(own)} servers up" if own else "", f"{_int(row.get('scur'))} sessions"]
        if errors:
            parts.append(f"{errors} 5xx")
        items.append({
            "id": name,
            "title": name,
            "subtitle": " · ".join(part for part in parts if part),
            "value": STATE_WORDS.get(state, state or "?"),
            "status": "bad" if state == "DOWN" else "warn" if up < len(own) else "ok",
        })
    order = {"bad": 0, "warn": 1, "ok": 2}
    items.sort(key=lambda item: (order.get(item["status"], 3), item["title"].lower()))
    worst = "bad" if any(item["status"] == "bad" for item in items) else "warn" if any(item["status"] == "warn" for item in items) else "ok"
    return WidgetData(status=worst if items else "unknown", items=items, meta={"empty": "HAProxy has no backend."})


def _servers(rows: list[dict[str, str]], options: dict[str, Any]) -> WidgetData:
    """Each server with its state, its last health check and how long it has been so; not up first.

    A down backup server (``bck`` 1) is amber: the others serve meanwhile. A server in maintenance is grey, because
    somebody put it there.
    """
    items = []
    for row in _servers_of(rows):
        state = _state(row)
        colour = SERVER_STATES.get(state, "unknown")
        backup = row.get("bck") == "1"
        if colour == "bad" and backup:
            colour = "warn"
        if options.get("only_trouble") and colour == "ok":
            continue
        check = str(row.get("check_desc") or row.get("check_status") or "")
        since = duration_short(_int(row.get("lastchg"))) if row.get("lastchg") not in (None, "") else ""
        items.append({
            "id": f"{row.get('pxname')}/{row.get('svname')}",
            "title": str(row.get("svname") or "?"),
            "subtitle": " · ".join(part for part in (str(row.get("pxname") or ""), "backup" if backup else "", check if state != "MAINT" else "") if part),
            "value": " · ".join(part for part in (STATE_WORDS.get(state, state or "?"), since) if part),
            "status": colour,
        })
    order = {"bad": 0, "warn": 1, "unknown": 2, "ok": 3}
    items.sort(key=lambda item: (order.get(item["status"], 4), item["id"].lower()))
    limit = max(1, min(100, _int(options.get("limit")) or 12))
    worst = "bad" if any(item["status"] == "bad" for item in items) else "warn" if any(item["status"] == "warn" for item in items) else "ok"
    return WidgetData(status=worst, items=items[:limit],
                      secondary=[{"label": "Servers", "value": len(_servers_of(rows))}],
                      meta={"empty": "Every server is up." if options.get("only_trouble") else "HAProxy has no server."})
