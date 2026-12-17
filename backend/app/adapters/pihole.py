"""Pi-hole v6 API: queries, blocking and a pause button.

The app password (or the web password) buys a session at ``POST /api/auth``;
its ``sid`` goes in a ``sid`` header on every call. Read in FTL's source at
v6.9 (``src/api/auth.c``, ``src/config/password.c``, ``src/api/config.c``):

⚠️ **Sessions are seats.** FTL keeps at most ``webserver.api.max_sessions``
(16 by default), each valid for ``webserver.session.timeout`` (30 minutes)
after its last use. A login while all are taken answers 429
``api_seats_exceeded``, whatever the password. Every Test press and every save
of the connection opened a session and left it behind, so a few attempts at a
new password filled the seats and the right password then read as "rejected".
A session is now handed back with ``DELETE /api/auth`` when its context ends.

⚠️ **Changing settings logs everybody out.** A new app password (or any setting
that invalidates sessions) deletes every session. A card that kept its ``sid``
then got 401 on every read; the 401 was turned into "rejected credentials"
before the re-login could happen, until the connection was saved again. A 401
on a read now logs in once more.

⚠️ Too many wrong passwords answer 429 ``rate_limiting``. With two-factor
authentication on, the web password needs a TOTP code and is refused; the app
password does not (``APPPASSWORD_CORRECT`` skips the TOTP check).
"""

from __future__ import annotations

from typing import Any

from . import demo as fake
from .base import (
    Action,
    Adapter,
    AdapterError,
    AuthFailed,
    Context,
    Field,
    WidgetData,
    WidgetType,
    base_url,
    ring_of,
)


class PiholeAdapter(Adapter):
    kind = "pihole"
    label = "Pi-hole"
    category = "network"
    description = "Queries, blocked share, top domains, and blocking on or off."
    icon = "pi-hole"
    #: Seen against a live Pi-hole v6.4.3 (06.09.2026).
    beta = False
    docs_url = "https://docs.pi-hole.net/api/"
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="http://pi.hole"),
        Field("password", "App password", type="password", secret=True, required=True, help="Settings > Web interface / API > App password (Pi-hole v6)."),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="summary", label="Blocking", description="Blocked share, queries, clients and a pause button.", renderer="gauge", default_size=(2, 2), refresh_seconds=30, ring=True, metrics=("blocked_percent", "queries")),
        WidgetType(kind="top", bars=True, label="Top blocked", description="The domains blocked most often today.", renderer="list", default_size=(3, 3), refresh_seconds=120, options=(Field("limit", "Entries", type="number", default=8),)),
    )

    async def _session(self, config: dict[str, Any], ctx: Context, force: bool = False) -> str:
        sid = ctx.cache.get("pihole_sid")
        if sid and not force:
            return sid
        ctx.cache.pop("pihole_sid", None)
        response = await ctx.request("POST", f"{base_url(config)}/api/auth", json_body={"password": config.get("password", "")},
                                     verify=not config.get("insecure"), auth_errors=False)
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        payload = payload if isinstance(payload, dict) else {}
        error = payload.get("error") if isinstance(payload.get("error"), dict) else {}
        if response.status_code == 429 and error.get("key") == "api_seats_exceeded":
            raise AdapterError("Pi-hole has no free API session left.", code="api_seats_exceeded",
                               hint="Pi-hole keeps 16 sessions for 30 minutes each. Wait, end old ones under Settings > Web interface / API, "
                                    "or raise webserver.api.max_sessions.")
        if response.status_code == 429:
            raise AdapterError("Pi-hole refuses logins for a moment after too many wrong passwords.", code="rate_limited",
                               hint="Wait a minute, then check the app password.")
        session = payload.get("session") if isinstance(payload.get("session"), dict) else {}
        if response.status_code >= 500 or (response.status_code < 400 and not payload):
            raise AdapterError(f"Pi-hole answered with HTTP {response.status_code}.", code="http_error",
                               hint="The address of Pi-hole's web interface, such as http://pi.hole.")
        if response.status_code >= 400 or not session.get("valid"):
            raise AuthFailed("Pi-hole rejected the app password.",
                             hint="Paste the app password shown in Settings > Web interface / API and press \"Enable new app password\" there: "
                                  "until then Pi-hole keeps the old one. With two-factor sign-in on, only the app password works.")
        ctx.cache["pihole_sid"] = str(session.get("sid") or "")
        return ctx.cache["pihole_sid"]

    async def close(self, config: dict[str, Any], ctx: Context) -> None:
        """Hand the session back, so it does not hold one of Pi-hole's seats for half an hour."""
        sid = ctx.cache.pop("pihole_sid", None)
        if sid:
            await ctx.request("DELETE", f"{base_url(config)}/api/auth", headers={"sid": sid}, verify=not config.get("insecure"),
                              auth_errors=False, timeout=3)

    async def _call(self, config: dict[str, Any], ctx: Context, method: str, path: str, cache: float = 0,
                    json_body: dict[str, Any] | None = None) -> Any:
        """One call with the session, logging in once more when Pi-hole has ended it (401)."""
        for attempt in (0, 1):
            sid = await self._session(config, ctx, force=attempt == 1)
            response = await ctx.request(method, f"{base_url(config)}/api{path}", headers={"sid": sid}, json_body=json_body,
                                         verify=not config.get("insecure"), cache_seconds=cache, auth_errors=False)
            if response.status_code == 401 and attempt == 0:
                continue
            if response.status_code in (401, 403):
                raise AuthFailed("Pi-hole refused the session.", hint="Check the app password in this connection.")
            if response.status_code >= 400:
                raise AdapterError(f"Pi-hole answered with HTTP {response.status_code}.", code="http_error")
            try:
                return response.json() if response.content else {}
            except ValueError as failure:
                raise AdapterError("Pi-hole did not answer with JSON.", code="not_json",
                                   hint="The address of Pi-hole's web interface, such as http://pi.hole.") from failure
        return {}

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, cache: float = 10) -> Any:
        answer = await self._call(config, ctx, "GET", path, cache=cache)
        return answer if isinstance(answer, dict) else {}

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        info = await self._get(config, ctx, "/info/version", cache=0)
        core = ((info.get("version") or {}).get("core") or {}).get("local", {}).get("version", "?")
        return f"Pi-hole {core} answers."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        if widget_kind == "top":
            payload = await self._get(config, ctx, f"/stats/top_domains?blocked=true&count={int(options.get('limit') or 8)}", cache=60)
            items = [{"title": d.get("domain", "?"), "value": d.get("count", 0), "status": "bad"} for d in payload.get("domains") or []]
            return WidgetData(items=items)
        summary = await self._get(config, ctx, "/stats/summary")
        blocking = await self._get(config, ctx, "/dns/blocking", cache=5)
        queries = summary.get("queries") or {}
        total = float(queries.get("total") or 0)
        blocked = float(queries.get("blocked") or 0)
        share = round(float(queries.get("percent_blocked") or (100 * blocked / total if total else 0)), 1)
        enabled = blocking.get("blocking") == "enabled"
        return WidgetData(
            status="ok" if enabled else "warn",
            primary={"label": "Blocked today" if enabled else "Blocking paused", "value": share, "unit": "%"},
            secondary=[{"label": "Queries", "value": int(total)}, {"label": "Blocked", "value": int(blocked)}, {"label": "Clients", "value": (summary.get("clients") or {}).get("active", 0)}],
            meta={"ring": ring_of(("Blocked", blocked), ("Allowed", total - blocked))},
            metrics={"blocked_percent": share, "queries": total},
            actions=[Action(id="enable", label="Enable", icon="play")] if not enabled else [Action(id="disable", label="Pause 5 min", icon="pause", params={"timer": 300})],
        )

    async def action(self, widget_kind: str, action_id: str, params: dict[str, Any], config: dict[str, Any], options: dict[str, Any], ctx: Context) -> str:
        if action_id not in ("enable", "disable"):
            raise AdapterError("Unknown action.", code="no_such_action")
        body: dict[str, Any] = {"blocking": action_id == "enable"}
        if action_id == "disable":
            body["timer"] = int(params.get("timer") or 300)
        await self._call(config, ctx, "POST", "/dns/blocking", json_body=body)
        return "Blocking enabled." if action_id == "enable" else "Blocking paused for five minutes."

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        if widget_kind == "top":
            domains = ["ads.example.net", "tracking.example.org", "metrics.example.com", "beacon.example.io", "telemetry.example.dev"]
            return WidgetData(items=[{"title": d, "value": fake.counter(d, tick, 900, 0.4) - i * 150, "status": "bad"} for i, d in enumerate(domains)])
        total = fake.counter("pihole-total", tick, 38000, 0.6)
        share = fake.walk("pihole-share", tick, 14, 23, period=800)
        paused = fake.flicker("pihole-paused", tick, 0.08)
        return WidgetData(
            status="warn" if paused else "ok",
            primary={"label": "Blocking paused" if paused else "Blocked today", "value": share, "unit": "%"},
            secondary=[{"label": "Queries", "value": total}, {"label": "Blocked", "value": int(total * share / 100)}, {"label": "Clients", "value": 23}],
            meta={"ring": ring_of(("Blocked", int(total * share / 100)),
                                  ("Allowed", total - int(total * share / 100)))},
            metrics={"blocked_percent": share, "queries": float(total)},
            actions=[Action(id="enable", label="Enable", icon="play")] if paused else [Action(id="disable", label="Pause 5 min", icon="pause", params={"timer": 300})],
        )


ADAPTER = PiholeAdapter()
