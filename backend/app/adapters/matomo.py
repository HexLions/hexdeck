"""Matomo: the visits of one website, and its most viewed pages today.

Matomo's Reporting API, read-only, as one POST to ``/index.php`` with
``module=API``: ``VisitsSummary.get`` for the visits, visitors, actions and
bounces of a day and of a month, ``Live.getCounters`` for the visitors of the
last 30 minutes (``lastMinutes`` takes 1 to 2880), ``Actions.getPageUrls`` for the
pages, and ``API.getBulkRequest`` to ask for the first three in one call.

Written from Matomo's source at 6.0.1 (``plugins/API/API.php``,
``core/API/Request.php``, ``core/API/ResponseBuilder.php``,
``core/API/DataTablePostProcessor.php``, ``core/Access.php``,
``plugins/VisitsSummary/API.php``, ``plugins/Live/API.php``,
``plugins/Actions/API.php``, ``plugins/UsersManager/Model.php``). Not yet run
against an instance.

⚠️ The token is ``token_auth`` and goes in the **POST body**, never in the URL.
Matomo reads ``$_GET + $_POST`` alike, but a token created with "Only allow
secure requests" is refused unless it arrives by POST or in a header
(``UsersManager/Model.php``: ``secure_only``), and an address in the URL ends up
in every proxy log. ``module=API`` and ``format=JSON`` are not secret and stay in
the URL. The token needs ``view`` access to the site; a super user token works too.

⚠️ **A refusal is an error object, and since 6.0 it carries HTTP 401.**
``NoAccessException`` is an ``HttpCodeException`` with code 401, and
``ResponseBuilder`` sets that status for an API request, with the body
``{"result":"error","message":"..."}``. Older versions answered 200 with the same
body, so both are read. Inside ``API.getBulkRequest`` a failing request is an
element of the answer carrying that object, with no status of its own.

⚠️ **A wrong token is not told apart from a missing right.** A token Matomo does
not know leaves the request anonymous (``Request::forceReloadAuthUsingTokenAuth``
only restores the ambient access), and the anonymous user then meets the same
message as a real user without access: "You can't access this resource as it
requires 'view' access for the website id = N." So a refusal says both, and the
hint names the token and the site.

⚠️ ``format_metrics`` is sent as ``0``. Without it the percentages come as text
("45%") or as a quotient depending on the version and the setting
(``DataTablePostProcessor::applyMetricsFormatting``), and ``bounce_rate`` is a
quotient between 0 and 1. A text value is still read as a percentage.

⚠️ **Unique visitors may be missing.** ``VisitsSummary.get`` leaves
``nb_uniq_visitors`` out of a period for which ``enable_processing_unique_visitors_<period>``
is off (``SettingsPiwik::isUniqueVisitorsEnabled``). Day, week and month are on in
``global.ini.php``, year and range off. A missing figure shows as a dash, not as a
zero.

⚠️ **"Today" is the website's own day.** Matomo works out ``date=today`` in the time
zone set for the site, not in the server's, and the day's report is built from the
archives: with browser-triggered archiving off (``browser_archiving_disabled_enforce``,
or the setting in the admin), the numbers are as old as the last run of
``core:archive``. ``Live.getCounters`` reads the visit log directly and is always current.

⚠️ ``Actions.getPageUrls`` is a tree: without ``flat=1`` the top level holds folders
whose pages sit in sub-tables. The card asks for ``flat=1``, which makes every label
a full path starting with ``/``, sorted by ``nb_hits`` and cut by ``filter_limit``. The
row for the site root is ``/``.

⚠️ ``Live.getCounters`` rounds its numbers when the site enforces data rounding
(``DataRounding::roundCount``, the privacy mode some regions require), and the
plugin may be switched off, which leaves its element of the bulk answer an error
object; the overview then shows a dash for it and carries on.

⚠️ ``ctx.request`` keeps answers only for a GET, and the Reporting API is a POST
here, so nothing is cached: the cards' refresh interval is what spares Matomo.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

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

HINT = "The address of Matomo itself, such as https://matomo.example.com, with its folder if it lives in one."
TOKEN_HINT = ("Check the token (Personal > Security > Create new token) and that its user has view access "
              "to the website with this ID.")
ONLINE_MINUTES = 30


def _num(value: Any) -> float | None:
    """A figure, or ``None`` for what is missing or no number. Never a zero for an unknown."""
    if isinstance(value, bool) or value is None or value == "":
        return None
    try:
        return float(str(value).strip().rstrip("%"))
    except ValueError:
        return None


def _count(value: Any) -> int | None:
    number = _num(value)
    return None if number is None else int(round(number))


def _shown(value: int | None) -> int | str:
    return "–" if value is None else value


def _percent(value: Any) -> float | None:
    """A share between 0 and 100 from a quotient (0.45) or from text ("45%")."""
    number = _num(value)
    if number is None:
        return None
    if isinstance(value, str) and value.strip().endswith("%"):
        return round(number, 1)
    return round(number * 100, 1)


def _row(answer: Any) -> dict[str, Any]:
    """One report row: Matomo answers an object, or a list of rows, or an empty list."""
    if isinstance(answer, dict):
        return answer
    if isinstance(answer, list) and answer and isinstance(answer[0], dict):
        return answer[0]
    return {}


def _is_error(answer: Any) -> bool:
    return isinstance(answer, dict) and answer.get("result") == "error"


def _message(answer: Any) -> str:
    text = " ".join(str(answer.get("message") or "").split()) if isinstance(answer, dict) else ""
    return text if len(text) <= 200 else text[:199] + "…"


def _is_access(text: str) -> bool:
    lowered = text.lower()
    return "can't access" in lowered or "cannot access" in lowered or "token_auth" in lowered


def _site_id(config: dict[str, Any], options: dict[str, Any]) -> int:
    for raw in (options.get("site_id"), config.get("site_id")):
        number = _num(raw)
        if number is not None and number >= 1:
            return int(number)
    raise AdapterError("This card needs the ID of a Matomo website.", code="bad_param",
                       hint="It is the number in the website's address in Matomo (idSite=1), or under Administration > Websites.")


def _bulk(*requests: dict[str, Any]) -> dict[str, str]:
    """The form fields of an ``API.getBulkRequest``: ``urls[0]``, ``urls[1]``, each a query string."""
    fields = {"method": "API.getBulkRequest"}
    for index, request in enumerate(requests):
        fields[f"urls[{index}]"] = urlencode(request)
    return fields


class MatomoAdapter(Adapter):
    kind = "matomo"
    label = "Matomo"
    category = "monitoring"
    description = "Matomo web analytics: the visits and visitors of one website today and this month, who is on it now, and its top pages."
    icon = "matomo"
    beta = True
    docs_url = "https://developer.matomo.org/api-reference/reporting-api"
    keywords = ("analytics", "web analytics", "visitors", "piwik")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="https://matomo.example.com", help=HINT),
        Field("token", "Token", type="password", required=True, secret=True,
              help="A token_auth from Personal > Security > Create new token. View access to the website is enough."),
        Field("site_id", "Website ID", type="number", required=True, default=1,
              help="The idSite of the website, from Administration > Websites > Manage."),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview",
                   description="Visits and visitors today and this month, the actions and the bounce rate of today, and the visitors of the last 30 minutes.",
                   renderer="value", default_size=(3, 2), refresh_seconds=60, metrics=("visits", "online"),
                   options=(Field("site_id", "Website ID", type="number",
                                  help="Empty means the website of the connection."),)),
        WidgetType(kind="pages", label="Top pages",
                   description="The pages with the most views today, with their visits, bounce rate and time on page.",
                   renderer="list", default_size=(3, 3), refresh_seconds=120,
                   options=(Field("site_id", "Website ID", type="number", help="Empty means the website of the connection."),
                            Field("limit", "Entries", type="number", default=10))),
    )

    async def _call(self, config: dict[str, Any], ctx: Context, fields: dict[str, str]) -> Any:
        """One POST to the Reporting API. The token is in the body; a refusal becomes ``AuthFailed``."""
        token = str(config.get("token") or "").strip()
        if not token:
            raise AuthFailed("Matomo needs a token.", hint=TOKEN_HINT)
        response = await ctx.request(
            "POST", f"{base_url(config)}/index.php", params={"module": "API", "format": "JSON"},
            data={**fields, "token_auth": token, "format_metrics": "0"},
            headers={"Accept": "application/json"}, verify=not config.get("insecure"), auth_errors=False,
        )
        try:
            answer = response.json()
        except ValueError as failure:
            if response.status_code in (401, 403):
                raise AuthFailed("Matomo refused the request.", hint=TOKEN_HINT, status=response.status_code) from failure
            code = "http_error" if response.status_code >= 400 else "not_json"
            raise AdapterError(
                f"Matomo answered with HTTP {response.status_code}." if code == "http_error" else "This address did not answer with JSON.",
                code=code, hint=HINT) from failure
        if response.status_code in (401, 403) and not _is_error(answer):
            raise AuthFailed("Matomo refused the request.", hint=TOKEN_HINT, status=response.status_code)
        if _is_error(answer):
            text = _message(answer)
            if response.status_code in (401, 403) or _is_access(text):
                raise AuthFailed("Matomo refused the token or the website." if not text else f"Matomo: {text}",
                                 hint=TOKEN_HINT, status=response.status_code if response.status_code in (401, 403) else None)
            raise AdapterError(f"Matomo: {text}" if text else "Matomo reported an error.", code="matomo_error", hint=HINT)
        if response.status_code >= 400:
            raise AdapterError(f"Matomo answered with HTTP {response.status_code}.", code="http_error", hint=HINT)
        return answer

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        site = _site_id(config, {})
        answer = await self._call(config, ctx, _bulk(
            {"method": "API.getMatomoVersion"},
            {"method": "SitesManager.getSiteFromId", "idSite": site},
        ))
        if not isinstance(answer, list) or len(answer) != 2:
            raise AdapterError("This address answers, but not the way Matomo's API does.", code="not_matomo", hint=HINT)
        for part in answer:
            if _is_error(part):
                text = _message(part)
                if _is_access(text):
                    raise AuthFailed(f"Matomo: {text}", hint=TOKEN_HINT)
                raise AdapterError(f"Matomo: {text}" if text else "Matomo reported an error.", code="matomo_error", hint=HINT)
        version = answer[0].get("value") if isinstance(answer[0], dict) else answer[0]
        name = str(_row(answer[1]).get("name") or "").strip()
        return f"Matomo {version or ''} answers; website {site}" + (f" is {name}." if name else ".")

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        site = _site_id(config, options)
        if widget_kind == "pages":
            limit = max(1, min(50, _count(options.get("limit")) or 10))
            rows = await self._call(config, ctx, {
                "method": "Actions.getPageUrls", "idSite": str(site), "period": "day", "date": "today", "flat": "1",
                "filter_limit": str(limit), "filter_sort_column": "nb_hits", "filter_sort_order": "desc",
            })
            return _pages([one for one in rows if isinstance(one, dict)] if isinstance(rows, list) else [])
        answer = await self._call(config, ctx, _bulk(
            {"method": "VisitsSummary.get", "idSite": site, "period": "day", "date": "today"},
            {"method": "VisitsSummary.get", "idSite": site, "period": "month", "date": "today"},
            {"method": "Live.getCounters", "idSite": site, "lastMinutes": ONLINE_MINUTES},
        ))
        if not isinstance(answer, list) or len(answer) != 3:
            raise AdapterError("This address answers, but not the way Matomo's API does.", code="not_matomo", hint=HINT)
        day, month, live = answer
        for part in (day, month):
            if _is_error(part):
                text = _message(part)
                if _is_access(text):
                    raise AuthFailed(f"Matomo: {text}", hint=TOKEN_HINT)
                raise AdapterError(f"Matomo: {text}" if text else "Matomo reported an error.", code="matomo_error", hint=HINT)
        # The live counters are the one part allowed to fail: the plugin can be off.
        return _overview(_row(day), _row(month), None if _is_error(live) else _row(live))

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        if widget_kind == "pages":
            # Page paths as Matomo writes them in ``label``; a path is no text to translate.
            pages = [("/", 412 + tick, 301, 0.38, 54), ("/blog/self-hosting-a-dashboard", 188, 160, 0.71, 212),
                     ("/docs/install", 143, 97, 0.22, 130), ("/pricing", 96, 90, 0.55, 41), ("/contact", 31, 30, 0.8, 18)]
            return _pages([dict(zip(("label", "nb_hits", "nb_visits", "bounce_rate", "avg_time_on_page"), row, strict=True)) for row in pages])
        return _overview(
            {"nb_visits": 342 + tick, "nb_uniq_visitors": 281, "nb_actions": 1204, "bounce_count": 131, "nb_users": 0},
            {"nb_visits": 9120, "nb_uniq_visitors": 6840, "nb_actions": 30511},
            {"visits": 7 + tick % 3, "actions": 21, "visitors": 6 + tick % 3, "visitsConverted": 0},
        )


ADAPTER = MatomoAdapter()


def _overview(day: dict[str, Any], month: dict[str, Any], live: dict[str, Any] | None) -> WidgetData:
    """Visits first; the rest as chips. A figure Matomo did not send is a dash, not a zero."""
    visits = _count(day.get("nb_visits"))
    bounces = _count(day.get("bounce_count"))
    bounce = round(100 * bounces / visits, 1) if visits and bounces is not None else _percent(day.get("bounce_rate"))
    online = None if live is None else _count(live.get("visitors"))
    if visits is None and not day:
        # An empty report: no visit was archived for today yet.
        visits = 0
    return WidgetData(
        status="ok",
        primary={"label": "Visits today", "value": _shown(visits)},
        secondary=[
            {"label": "Online now", "value": _shown(online)},
            {"label": "Visitors today", "value": _shown(_count(day.get("nb_uniq_visitors")))},
            {"label": "Actions today", "value": _shown(_count(day.get("nb_actions")))},
            {"label": "Bounce rate", "value": "–" if bounce is None else bounce, "unit": "" if bounce is None else "%"},
            {"label": "Visits this month", "value": _shown(_count(month.get("nb_visits")))},
            {"label": "Visitors this month", "value": _shown(_count(month.get("nb_uniq_visitors")))},
        ],
        metrics=measured({"visits": None if visits is None else float(visits), "online": None if online is None else float(online)}),
    )


def _pages(rows: list[dict[str, Any]]) -> WidgetData:
    """The most viewed pages, by views. The subtitle carries visits, bounce rate and time on the page."""
    items = []
    for row in rows:
        label = str(row.get("label") or "").strip()
        if not label:
            continue
        bounce = _percent(row.get("bounce_rate"))
        spent = _num(row.get("avg_time_on_page"))
        visits = _count(row.get("nb_visits"))
        parts = [
            "" if visits is None else ("1 visit" if visits == 1 else f"{visits} visits"),
            "" if bounce is None else f"{bounce:g}% bounce",
            "" if not spent else f"{duration_short(spent)} on the page",
        ]
        items.append({
            "id": label,
            "title": label if len(label) <= 90 else label[:89] + "…",
            "subtitle": " · ".join(part for part in parts if part),
            "value": _count(row.get("nb_hits")),
            "status": "unknown",
        })
    return WidgetData(status="ok" if items else "unknown", items=items, meta={"empty": "No page was viewed today yet."})
