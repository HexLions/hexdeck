"""Plausible Analytics: how many people are on a site now, today's numbers and the top pages.

Plausible's Stats API, read-only, with a Stats API key as ``Authorization:
Bearer``. Three calls in all: ``POST /api/v2/query`` for the day's numbers
(``date_range: "day"``, the metrics ``visitors``, ``pageviews``, ``bounce_rate``
and ``visit_duration``), the same with the dimension ``event:page`` for the top
pages, and ``GET /api/v1/stats/realtime/visitors?site_id=`` for the visitors of
the last five minutes. An overview makes two of them, the top pages one.

Written from Plausible's source at v3.2.2 (``lib/plausible_web/router.ex``,
``plugs/authorize_public_api.ex``, ``controllers/api/helpers.ex``,
``external_query_api_controller.ex``, ``external_stats_controller.ex``,
``lib/plausible/stats/sql/fragments.ex``) and the docs repository's
``docs/stats-api.md`` and ``stats-api-v1.md``. Not yet run against an instance.

⚠️ The key is a **Stats API** key, made under Settings, API keys. Every error is
``{"error": "..."}``. A key that is wrong, a site that does not exist and a site
the key's team does not own all answer the same 401 ("Invalid API key or site
ID"): the card cannot tell them apart, and says so. A key sent as anything but
``Bearer <key>`` is a 401 "Missing API key". A key belongs to one team, and the
site must be one of that team's: a site where the key's owner is only a guest
is refused.

⚠️ ``site_id`` is the domain exactly as it was added to Plausible (or the one
it was renamed from). It travels in the JSON body for the v2 query and as a
query parameter for the realtime call, never in the path.

⚠️ 402 is a locked site or an account without the Stats API in its plan, not a
wrong key. 429 is the hourly limit: 600 requests an hour for a team on Plausible
Business, counted in the clock hour and shared by every key of the team,
effectively none on the Community Edition (1,000,000). The overview costs two
requests per refresh, so it refreshes once a minute; with several cards on the
same cloud site that is still far below the limit.

⚠️ ``"day"`` is the current day **in the site's own time zone**, not UTC.
``visitors`` of the day is not the sum of visitors of the pages: one visitor who
opens three pages counts once in the day and once in each page. A quiet site is
not an error: ``bounce_rate`` and ``visit_duration`` come back as 0, not null,
and a breakdown comes back with no rows. ``visit_duration`` is seconds.

⚠️ The realtime call answers a bare number (``21``), not an object: a visitor
is anybody with a pageview in the last five minutes.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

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

HINT = "The address of Plausible: https://plausible.io, or your own installation, such as http://plausible.local:8000."
KEY_HINT = ("A Stats API key from Settings, API keys, made for the team that owns the site. "
            "Plausible answers the same for a wrong key and for a site the key cannot read.")


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _whole(value: Any) -> int | None:
    number = _number(value)
    return None if number is None else int(round(number))


class PlausibleAdapter(Adapter):
    kind = "plausible"
    label = "Plausible"
    category = "monitoring"
    description = "Plausible Analytics for one site: visitors now, visitors, pageviews, bounce rate and visit duration today, and the top pages."
    icon = "plausible"
    beta = True
    docs_url = "https://plausible.io/docs/stats-api"
    keywords = ("analytics", "web statistics", "visitors", "Plausible Community Edition")
    fields = (
        Field("url", "URL", type="url", required=True, default="https://plausible.io", placeholder="https://plausible.io", help=HINT),
        Field("api_key", "Stats API key", type="password", required=True, secret=True, help=KEY_HINT),
        Field("site_id", "Site", required=True, placeholder="example.com",
              help="The domain of the site as it was added to Plausible. A card can name another site of the same team."),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview",
                   description="Visitors now, and today's visitors, pageviews, bounce rate and visit duration.",
                   renderer="value", default_size=(3, 2), refresh_seconds=60, metrics=("now", "visitors"),
                   options=(Field("site_id", "Site", placeholder="example.com",
                                  help="Leave empty for the site of the connection."),)),
        WidgetType(kind="pages", label="Top pages",
                   description="The pages with the most visitors today.",
                   renderer="list", default_size=(3, 3), refresh_seconds=60, bars=True,
                   options=(Field("site_id", "Site", placeholder="example.com",
                                  help="Leave empty for the site of the connection."),
                            Field("limit", "Entries", type="number", default=10))),
    )

    def default_link(self, config: dict[str, Any]) -> str:
        site = str(config.get("site_id") or "").strip()
        return f"{base_url(config)}/{quote(site, safe='')}" if site else base_url(config)

    @staticmethod
    def _site(config: dict[str, Any], options: dict[str, Any]) -> str:
        site = str(options.get("site_id") or config.get("site_id") or "").strip()
        if not site:
            raise AdapterError("No site is named.", code="no_site", hint="Fill in the domain of the site in the connection.")
        return site

    async def _call(self, config: dict[str, Any], ctx: Context, method: str, path: str, *, body: Any = None,
                    params: dict[str, Any] | None = None, cache: float = 0) -> Any:
        if not config.get("api_key"):
            raise AuthFailed("No Stats API key is set.", hint=KEY_HINT)
        headers = {"Authorization": f"Bearer {config['api_key']}", "Accept": "application/json"}
        response = await ctx.request(method, f"{base_url(config)}{path}", headers=headers, params=params, json_body=body,
                                     verify=not config.get("insecure"), cache_seconds=cache, auth_errors=False)
        message = ""
        try:
            error = response.json()
            message = str(error.get("error") or "") if isinstance(error, dict) else ""
        except ValueError:
            error = None
        if response.status_code in (401, 403):
            raise AuthFailed("Plausible refused the key or the site.", hint=KEY_HINT, status=response.status_code)
        if response.status_code == 402:
            raise AdapterError(message or "Plausible says the account or the site has no access to the Stats API.", code="payment_required",
                               hint="The site is locked, or the plan of the team that owns the key does not include the Stats API.")
        if response.status_code == 429:
            raise AdapterError(message or "Plausible's hourly limit for this key is used up.", code="rate_limited",
                               hint="The limit counts the clock hour and starts again at the top of it. Fewer cards on the same key, or a bigger plan.")
        if response.status_code >= 400:
            raise AdapterError(f"Plausible answered with HTTP {response.status_code}" + (f": {message[:160]}" if message else "."),
                               code="http_error", hint=HINT)
        if error is None:
            raise AdapterError("Plausible did not answer with JSON.", code="not_json", hint=HINT)
        return error

    async def _query(self, config: dict[str, Any], ctx: Context, site: str, metrics: list[str], *,
                     dimensions: list[str] | None = None, limit: int | None = None) -> list[dict[str, Any]]:
        body: dict[str, Any] = {"site_id": site, "metrics": metrics, "date_range": "day"}
        if dimensions:
            body["dimensions"] = dimensions
            body["order_by"] = [[metrics[0], "desc"]]
        if limit:
            body["pagination"] = {"limit": limit, "offset": 0}
        answer = await self._call(config, ctx, "POST", "/api/v2/query", body=body)
        results = answer.get("results") if isinstance(answer, dict) else None
        if not isinstance(results, list):
            raise AdapterError("Plausible answered, but not with a result.", code="bad_answer", hint=HINT)
        return [row for row in results if isinstance(row, dict)]

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        site = self._site(config, {})
        rows = await self._query(config, ctx, site, ["visitors"])
        metrics = (rows or [{}])[0].get("metrics")
        visitors = _whole(metrics[0]) if isinstance(metrics, list) and metrics else None
        if visitors is None:
            return f"Plausible answers for {site}, with no figure for today yet."
        return f"Plausible answers for {site}: {visitors} visitors today."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        site = self._site(config, options)
        link = self.default_link({**config, "site_id": site})
        if widget_kind == "pages":
            limit = max(1, min(50, _whole(options.get("limit")) or 10))
            rows = await self._query(config, ctx, site, ["visitors", "pageviews"], dimensions=["event:page"], limit=limit)
            return _pages(rows, link)
        rows = await self._query(config, ctx, site, ["visitors", "pageviews", "bounce_rate", "visit_duration"])
        now = await self._call(config, ctx, "GET", "/api/v1/stats/realtime/visitors", params={"site_id": site}, cache=20)
        if _whole(now) is None:
            raise AdapterError("Plausible did not answer with a number of visitors.", code="bad_answer", hint=HINT)
        return _overview(rows, _whole(now), link)

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        link = "https://plausible.io/example.com"
        if widget_kind == "pages":
            paths = [("/", 412, 530), ("/blog/self-hosting-notes", 203, 231), ("/projects", 118, 160), ("/about", 64, 66), ("/contact", 21, 22)]
            return _pages([{"dimensions": [path], "metrics": [visitors, views]} for path, visitors, views in paths], link)
        return _overview([{"dimensions": [], "metrics": [588 + tick, 1009 + tick * 2, 61, 94]}], 7 + tick % 4, link)


ADAPTER = PlausibleAdapter()


def _metrics(rows: list[dict[str, Any]]) -> list[Any]:
    metrics = rows[0].get("metrics") if rows else None
    return list(metrics) if isinstance(metrics, list) else []


def _overview(rows: list[dict[str, Any]], now: int | None, link: str) -> WidgetData:
    """Visitors now as the big number; the day's four numbers under it.

    A site with no traffic yet today answers zeros, so zeros are shown, not dashes.
    """
    values = _metrics(rows) + [None] * 4
    visitors, views, bounce, duration = _whole(values[0]), _whole(values[1]), _number(values[2]), _number(values[3])
    return WidgetData(
        primary={"label": "Visitors now", "value": now, "metric": "now"},
        secondary=[
            {"label": "Visitors today", "value": visitors, "metric": "visitors"},
            {"label": "Pageviews", "value": views},
            {"label": "Bounce rate", "value": None if bounce is None else f"{bounce:.0f}%"},
            {"label": "Visit duration", "value": duration_short(duration) if duration is not None else None},
        ],
        metrics=measured({"now": None if now is None else float(now), "visitors": None if visitors is None else float(visitors)}),
        link=link,
    )


def _pages(rows: list[dict[str, Any]], link: str) -> WidgetData:
    """One row per page, most visitors first: the path, its pageviews and its visitors."""
    items = []
    for row in rows:
        dimensions = row.get("dimensions")
        metrics = row.get("metrics")
        if not isinstance(dimensions, list) or not dimensions or not isinstance(metrics, list) or len(metrics) < 2:
            continue
        path = str(dimensions[0] or "/")
        visitors, views = _whole(metrics[0]), _whole(metrics[1])
        items.append({
            "id": path,
            "title": path,
            "subtitle": ("1 pageview" if views == 1 else f"{views} pageviews") if views is not None else "",
            "value": visitors,
        })
    return WidgetData(items=items, link=link, meta={"empty": "No page has been visited today."})
