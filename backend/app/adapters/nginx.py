"""NGINX: the connections and requests of its ``stub_status`` page.

nginx's ``ngx_http_stub_status_module`` (``stub_status;`` in a ``location``)
writes four lines of plain text::

    Active connections: 3
    server accepts handled requests
     28 28 28
    Reading: 0 Writing: 3 Waiting: 0

⚠️ The address asked for is that location itself, often ``/nginx_status`` or
``/basic_status``; nothing about it is standard. Any other page of nginx
answers 200 as well, so the text is read, and a page that is not the status
page is said as such.

⚠️ ``accepts``, ``handled`` and ``requests`` count from nginx's start (a
reload keeps them, a restart does not). Requests per second are the difference
between two readings, kept in the card's cache; the first reading after a
start has none to compare with. ``handled`` below ``accepts`` means connections
were dropped, which nginx does when ``worker_connections`` runs out: the card
turns amber then.

⚠️ The page has no sign-in of its own. It is usually limited with ``allow`` and
``deny``, which answer 403 to the server HexDeck runs on; a user and password
are for ``auth_basic`` in front of it.

Checked against nginx 1.26.3 (Debian 13) running locally on 2026-11-29, with
plain requests, two requests held open on a slow upstream, a page that is not
the status page and an ``allow`` that refused.
"""

from __future__ import annotations

import re
import time
from typing import Any

from . import demo as fake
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

HINT = "The address of the location with stub_status in nginx's configuration, such as http://nginx/nginx_status."

_ACTIVE = re.compile(r"Active connections:\s*(\d+)")
_COUNTERS = re.compile(r"server accepts handled requests\s+(\d+)\s+(\d+)\s+(\d+)")
_STATES = re.compile(r"Reading:\s*(\d+)\s+Writing:\s*(\d+)\s+Waiting:\s*(\d+)")


def parse(text: str) -> dict[str, int]:
    """The seven numbers of the page, or an error when the text is not it."""
    active, counters, states = _ACTIVE.search(text), _COUNTERS.search(text), _STATES.search(text)
    if not (active and counters and states):
        raise AdapterError("This is not nginx's stub_status page.", code="not_stub_status", hint=HINT)
    accepts, handled, requests = (int(value) for value in counters.groups())
    reading, writing, waiting = (int(value) for value in states.groups())
    return {"active": int(active.group(1)), "accepts": accepts, "handled": handled, "requests": requests,
            "reading": reading, "writing": writing, "waiting": waiting}


class NginxAdapter(Adapter):
    kind = "nginx"
    label = "NGINX"
    category = "network"
    description = "NGINX from its stub_status page: connections now, what they are doing, requests per second and dropped connections."
    icon = "nginx"
    beta = True
    docs_url = "https://nginx.org/en/docs/http/ngx_http_stub_status_module.html"
    keywords = ("stub_status", "web server", "reverse proxy")
    fields = (
        Field("url", "Status page", type="url", required=True, placeholder="http://nginx/nginx_status", help=HINT),
        Field("username", "Username", help="Only when auth_basic guards the status page."),
        Field("password", "Password", type="password", secret=True),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="status", label="Connections", description="Active connections, how many are reading, writing and waiting, requests per second and dropped connections.",
                   renderer="value", default_size=(3, 2), refresh_seconds=30, metrics=("active", "requests")),
    )

    async def _read(self, config: dict[str, Any], ctx: Context, cache: float = 5) -> tuple[dict[str, int], str]:
        auth = (str(config.get("username")), str(config.get("password") or "")) if config.get("username") else None
        response = await ctx.request("GET", base_url(config), auth=auth, verify=not config.get("insecure"), cache_seconds=cache, auth_errors=False)
        if response.status_code == 401:
            raise AuthFailed("nginx refused the user or password." if auth else "nginx asks for a user and password.",
                             hint="The user and password of auth_basic on the status page.")
        if response.status_code == 403:
            raise AuthFailed("nginx refused the status page to HexDeck.", hint="Add the address of the HexDeck server to allow in that location.")
        if response.status_code >= 400:
            raise AdapterError(f"nginx answered with HTTP {response.status_code}.", code="http_error", hint=HINT)
        return parse(response.text), str(response.headers.get("server") or "")

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        numbers, server = await self._read(config, ctx, cache=0)
        name = server if server.lower().startswith("nginx") else "nginx"
        return f"{name} answers, with {numbers['active']} active connections."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        numbers, _ = await self._read(config, ctx)
        return _status(numbers, _rate(ctx, numbers["requests"]))

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        active = int(fake.walk("nginx-active", tick, 14, 40))
        return _status({"active": active, "accepts": 1_204_331, "handled": 1_204_331, "requests": 3_881_002,
                        "reading": 0, "writing": 3, "waiting": active - 3}, round(fake.walk("nginx-rate", tick, 8, 30), 1))


ADAPTER = NginxAdapter()

#: How far apart two readings must be to give a rate; the answer is kept five seconds, so closer ones are the same.
RATE_GAP = 10.0


def _rate(ctx: Context, requests: int) -> float | None:
    """Requests per second since the reading before, kept in the connection's cache.

    ⚠️ Two cards of one connection read the same kept answer within seconds of each other; compared with each other
    they would say 0 per second. A reading closer than ``RATE_GAP`` to the last one keeps the rate it gave. A counter
    that went down means nginx restarted, and there is no rate until the next reading.
    """
    now = time.monotonic()
    before = ctx.cache.get("nginx:last")
    if before and now - before[0] < RATE_GAP and requests >= before[1]:
        return before[2]
    rate: float | None = None
    if before and requests >= before[1]:
        rate = (requests - before[1]) / (now - before[0])
    ctx.cache["nginx:last"] = (now, requests, rate)
    return rate


def _status(numbers: dict[str, int], rate: float | None) -> WidgetData:
    """Active connections, what they are doing, requests per second and dropped connections since the start."""
    dropped = max(0, numbers["accepts"] - numbers["handled"])
    secondary: list[dict[str, Any]] = [
        {"label": "Requests/s", "value": round(rate, 1) if rate is not None else "–", "metric": "requests"},
        {"label": "Reading", "value": numbers["reading"]},
        {"label": "Writing", "value": numbers["writing"]},
        {"label": "Waiting", "value": numbers["waiting"]},
        {"label": "Requests", "value": numbers["requests"]},
        {"label": "Dropped", "value": dropped},
    ]
    return WidgetData(
        status="warn" if dropped else "ok",
        primary={"label": "Active connections", "value": numbers["active"], "metric": "active"},
        secondary=secondary,
        metrics=measured({"active": numbers["active"], "requests": rate}),
    )
