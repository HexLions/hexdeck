"""Snipe-IT: assets by state, assets due for an audit, and stock running low.

Snipe-IT's REST API under ``/api/v1``, read-only. The cards use
``/statuslabels`` (every status label with the number of assets that carry it
and its type), ``/hardware`` with ``limit=1`` for the counts of deployed and
ready-to-deploy assets (the answer's ``total``), ``/hardware/audit/overdue``
and ``/hardware/audit/due`` for the audits, and ``/low-stock``, the same list
the alert bell of the web interface shows. ``/version`` tests the connection.

Written from Snipe-IT's source at v8.8.6 (routes/api.php,
app/Http/Controllers/Api/AssetsController.php, StatuslabelsController.php,
LowStockController.php, app/Http/Transformers/AssetsTransformer.php,
LowStockTransformer.php, app/Http/Middleware/EnforceApiUserAgent.php,
app/Exceptions/Handler.php, app/Helpers/Helper.php). Not yet run against an
instance.

⚠️ The token is a personal access token (a user's profile, "API Tokens") sent
as ``Authorization: Bearer``. ``Accept: application/json`` is not optional:
without it Laravel treats the request as a browser's, and a missing or wrong
token is answered with a 302 to ``/login`` (an HTML page) instead of a 401.

⚠️ Not every error is an HTTP error. A 404 for an id, a validation failure and
a bare failed lookup come back as **200** with ``{"status": "error",
"messages": ...}``. The cards only list, so they should rarely meet one, but
every answer is checked for it. A 401 is ``{"error": "Unauthorized."}``; a
user who may not see the thing asked for gets 403.

⚠️ A 403 has more than one cause, and the body does not always say which: the
token's user lacks the right to view assets (or status labels), the
administrator has switched on two-factor sign-in and the user has not enrolled
(the API refuses their token), or User-Agent blocking is on and refuses the
client (that one is JSON with ``payload.user_agent``). The hint names all
three.

⚠️ Every list answers ``{"total": n, "rows": [...]}`` and caps ``limit`` at
``MAX_RESULTS`` (500 unless the administrator changed it). ``limit=1`` is how
the counts are read; the rows are never paged through. The API is throttled
(``API_THROTTLE_PER_MINUTE``, 120 by default) and answers 429 beyond it.

⚠️ "Ready to deploy" and "deployed" are not status labels. Ready to deploy is
an asset with a deployable label **and nobody it is checked out to**;
deployed is any asset that is checked out (``assigned_to`` set), whatever its
label. That is why they are counted with ``/hardware?status=RTD`` and
``?status=Deployed`` and not summed from the labels. Pending, archived and
undeployable are the sums of ``assets_count`` over the labels of that
``type`` (``deployable``, ``pending``, ``archived`` or ``undeployable``). The
total is every asset that has a label, archived ones included.

⚠️ A name or a tag in an answer is HTML-escaped by Snipe-IT (``e()``), so
``R&D`` arrives as ``R&amp;D``; the cards unescape what they show.

⚠️ Audit dates exist only for assets that have an audit schedule: Snipe-IT sets
``next_audit_date`` when an asset is audited with an interval or when the model
or the settings give one. An empty audit card therefore means either that
nothing is due or that no audits are scheduled. "Due" is within the number of
days of the setting "Audit warning days"; "overdue" is earlier than today on
the server. Archived assets are left out by both.

⚠️ ``/low-stock`` collects consumables, accessories, components, asset models
(available assets against their minimum) and licenses (free seats against
their minimum) with the site-wide alert threshold added. ``remaining`` can be
below zero. Licenses and models are in it only when they have a minimum above
zero.
"""

from __future__ import annotations

import asyncio
from html import unescape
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
    measured,
)

HINT = "The address of Snipe-IT itself, such as https://snipeit.example.com (without /api/v1)."
TOKEN_HINT = (
    "A personal access token from the user's profile (API Tokens). The user must be allowed to view assets and status labels, "
    "and when Snipe-IT demands two-factor sign-in the user must have enrolled."
)
#: How a row of ``/low-stock`` names what it is.
KINDS = {"consumable": "Consumable", "accessory": "Accessory", "component": "Component", "model": "Asset model", "license": "License"}


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _text(value: Any) -> str:
    """What Snipe-IT escaped with ``e()``, as it was typed."""
    return unescape(str(value or "")).strip()


def _messages(answer: dict[str, Any]) -> str:
    said = answer.get("messages")
    if isinstance(said, dict):
        said = "; ".join(f"{key}: {value[0] if isinstance(value, list) and value else value}" for key, value in said.items())
    return _text(said)[:160]


def _rows(answer: Any) -> list[dict[str, Any]]:
    rows = answer.get("rows") if isinstance(answer, dict) else None
    return [row for row in rows or [] if isinstance(row, dict)]


class SnipeitAdapter(Adapter):
    kind = "snipeit"
    label = "Snipe-IT"
    category = "other"
    description = "Snipe-IT's asset inventory: assets by state, the assets due or overdue for an audit, and the stock running low."
    icon = "lucide:laptop"
    beta = True
    docs_url = "https://snipe-it.readme.io/reference/api-overview"
    keywords = ("IT asset management", "inventory", "assets", "licenses")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="https://snipeit.example.com", help=HINT),
        Field("token", "API token", type="password", secret=True, required=True, help=TOKEN_HINT),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="Assets in all, and how many are deployed, ready to deploy, pending, archived and undeployable.",
                   renderer="value", default_size=(3, 2), refresh_seconds=300, metrics=("assets", "deployed", "ready")),
        WidgetType(kind="audits", label="Audits", description="The assets overdue or due for an audit, the most overdue first.",
                   renderer="list", default_size=(3, 3), refresh_seconds=300,
                   options=(Field("limit", "Entries", type="number", default=10),)),
        WidgetType(kind="lowstock", label="Running low", description="Consumables, accessories, components, asset models and licenses below their minimum, the emptiest first, with what is left against the minimum.",
                   renderer="list", default_size=(3, 3), refresh_seconds=300,
                   options=(Field("limit", "Entries", type="number", default=10),)),
    )

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, params: dict[str, Any] | None = None, cache: float = 60) -> Any:
        address = base_url(config)
        if address.endswith("/api/v1"):
            address = address[: -len("/api/v1")]
        headers = {"Accept": "application/json", "Authorization": f"Bearer {config.get('token') or ''}"}
        response = await ctx.request("GET", f"{address}/api/v1{path}", headers=headers, params=params, verify=not config.get("insecure"),
                                     cache_seconds=cache, auth_errors=False)
        status = response.status_code
        if status == 401:
            raise AuthFailed("Snipe-IT does not accept this token.", hint=TOKEN_HINT)
        if status == 429:
            raise AdapterError("Snipe-IT's API limit was reached.", code="rate_limited",
                               hint="The API allows API_THROTTLE_PER_MINUTE requests a minute, 120 unless the administrator changed it. Give the cards a longer refresh.")
        try:
            answer = response.json()
        except ValueError as failure:
            if status < 400:
                raise AdapterError("Snipe-IT did not answer with JSON.", code="not_json", hint=HINT) from failure
            answer = None
        if status == 403:
            if isinstance(answer, dict) and isinstance(answer.get("payload"), dict) and "user_agent" in answer["payload"]:
                raise AdapterError("Snipe-IT refuses this client's User-Agent.", code="user_agent_blocked",
                                   hint="Settings > General has User-Agent blocking on. Allow HexDeck's, or switch the blocking off.")
            raise AuthFailed("Snipe-IT refused this token's user.", hint=TOKEN_HINT)
        if status == 404 and path == "/low-stock":
            raise AdapterError("This Snipe-IT has no low-stock list.", code="not_supported", hint="The list is there in Snipe-IT 8.8.6; update Snipe-IT.")
        if status >= 400:
            detail = _messages(answer) if isinstance(answer, dict) else ""
            raise AdapterError(f"Snipe-IT answered with HTTP {status}" + (f": {detail}" if detail else "."), code="http_error", hint=HINT)
        # ⚠️ An error that is HTTP 200.
        if isinstance(answer, dict) and answer.get("status") == "error":
            raise AdapterError(f"Snipe-IT said: {_messages(answer) or 'an error'}.", code="snipeit_error", hint=HINT)
        return answer

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        version = await self._get(config, ctx, "/version", cache=0)
        assets = await self._get(config, ctx, "/hardware", {"limit": 1}, cache=0)
        name = str(version.get("version") or "") if isinstance(version, dict) else ""
        total = _int(assets.get("total")) if isinstance(assets, dict) else 0
        return f"Snipe-IT {name + ' ' if name else ''}answers; {total} assets."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        limit = max(1, min(50, _int(options.get("limit")) or 10))
        if widget_kind == "audits":
            params = {"limit": limit, "sort": "next_audit_date", "order": "asc"}
            overdue, due = await asyncio.gather(self._get(config, ctx, "/hardware/audit/overdue", params),
                                                self._get(config, ctx, "/hardware/audit/due", params))
            return _audits(overdue, due, limit)
        if widget_kind == "lowstock":
            return _lowstock(await self._get(config, ctx, "/low-stock", {"limit": limit, "sort": "remaining", "order": "asc"}))
        labels, deployed, ready = await asyncio.gather(
            self._get(config, ctx, "/statuslabels", {"limit": 500}),
            self._get(config, ctx, "/hardware", {"status": "Deployed", "limit": 1}),
            self._get(config, ctx, "/hardware", {"status": "RTD", "limit": 1}),
        )
        return _overview(labels, _int(deployed.get("total") if isinstance(deployed, dict) else 0),
                         _int(ready.get("total") if isinstance(ready, dict) else 0))

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        def asset(name: str, tag: str, model: str, when: str, holder: str = "") -> dict[str, Any]:
            return {"name": name, "asset_tag": tag, "model": {"name": model}, "next_audit_date": {"date": when},
                    "assigned_to": {"name": holder} if holder else None}

        if widget_kind == "audits":
            overdue = {"total": 2, "rows": [asset("Reception laptop", "A-0042", "ThinkPad T14", "2026-11-02", "Front desk"),
                                           asset("Warehouse scanner", "A-0107", "Zebra TC21", "2026-11-30")]}
            due = {"total": 1, "rows": [asset("Meeting room display", "A-0230", "Samsung QM55", "2026-12-18")]}
            return _audits(overdue, due, _int(options.get("limit")) or 10)
        if widget_kind == "lowstock":
            def row(name: str, kind: str, remaining: int, minimum: int) -> dict[str, Any]:
                return {"item": {"name": name, "type": kind}, "remaining": remaining, "min_amt": minimum, "percent": 0}

            return _lowstock({"total": 3, "rows": [row("Toner cartridge", "consumable", 0, 2),
                                                   row("USB-C cable", "accessory", 3 + tick % 2, 5),
                                                   row("Office licenses", "license", 4, 5)]})
        labels = {"rows": [{"type": "deployable", "assets_count": 212}, {"type": "pending", "assets_count": 9},
                           {"type": "archived", "assets_count": 41}, {"type": "undeployable", "assets_count": 6}]}
        return _overview(labels, 168 + tick % 3, 44)


ADAPTER = SnipeitAdapter()


def _overview(labels: Any, deployed: int, ready: int) -> WidgetData:
    """Assets in all, by the sums over the status labels' types, with deployed and ready counted at the source."""
    by_type: dict[str, int] = {}
    total = 0
    for row in _rows(labels):
        count = _int(row.get("assets_count"))
        total += count
        kind = str(row.get("type") or "")
        by_type[kind] = by_type.get(kind, 0) + count
    return WidgetData(
        status="ok" if total else "unknown",
        primary={"label": "Assets", "value": total, "metric": "assets"},
        secondary=[
            {"label": "Deployed", "value": deployed, "metric": "deployed"},
            {"label": "Ready to deploy", "value": ready, "metric": "ready"},
            {"label": "Pending", "value": by_type.get("pending", 0)},
            {"label": "Archived", "value": by_type.get("archived", 0)},
            {"label": "Undeployable", "value": by_type.get("undeployable", 0)},
        ],
        metrics=measured({"assets": total, "deployed": deployed, "ready": ready}),
    )


def _audit_item(row: dict[str, Any], overdue: bool) -> dict[str, Any]:
    model = row.get("model") if isinstance(row.get("model"), dict) else {}
    holder = row.get("assigned_to") if isinstance(row.get("assigned_to"), dict) else {}
    location = row.get("location") if isinstance(row.get("location"), dict) else {}
    date = row.get("next_audit_date") if isinstance(row.get("next_audit_date"), dict) else {}
    tag = _text(row.get("asset_tag"))
    return {
        "id": str(row.get("id") or tag),
        "title": _text(row.get("name")) or tag or "?",
        "subtitle": " · ".join(part for part in (tag if _text(row.get("name")) else "", _text(model.get("name")),
                                                 _text(holder.get("name")) or _text(location.get("name"))) if part),
        "value": str(date.get("date") or ""),
        "status": "bad" if overdue else "warn",
    }


def _audits(overdue: Any, due: Any, limit: int) -> WidgetData:
    """The overdue first (the endpoint sorts the oldest date first), then those that are due, up to ``limit``."""
    late = _rows(overdue)
    soon = _rows(due)
    late_total = _int(overdue.get("total")) if isinstance(overdue, dict) else len(late)
    soon_total = _int(due.get("total")) if isinstance(due, dict) else len(soon)
    items = [_audit_item(row, True) for row in late] + [_audit_item(row, False) for row in soon]
    return WidgetData(
        status="bad" if late_total else "warn" if soon_total else "ok",
        items=items[:limit],
        secondary=[{"label": "Overdue", "value": late_total}, {"label": "Due", "value": soon_total}],
        meta={"empty": "No asset is due for an audit."},
    )


def _lowstock(answer: Any) -> WidgetData:
    items = []
    for row in _rows(answer):
        item = row.get("item") if isinstance(row.get("item"), dict) else {}
        kind = str(item.get("type") or "")
        remaining = _int(row.get("remaining"))
        items.append({
            "id": str(row.get("id") or f"{kind}-{item.get('id')}"),
            "title": _text(item.get("name")) or "?",
            "subtitle": KINDS.get(kind, kind.capitalize()),
            # What is left against the minimum, as numbers: no sentence to put into four languages.
            "value": f"{remaining} / {_int(row.get('min_amt'))}",
            "status": "bad" if remaining <= 0 else "warn",
        })
    total = _int(answer.get("total")) if isinstance(answer, dict) else len(items)
    return WidgetData(
        status="bad" if any(item["status"] == "bad" for item in items) else "warn" if items else "ok",
        items=items,
        secondary=[{"label": "Running low", "value": total}],
        meta={"empty": "Nothing is running low."},
    )
