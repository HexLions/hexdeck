"""NATS: the server, its client connections and its JetStream streams, from the monitoring port.

nats-server's HTTP monitoring endpoints, read-only: ``/healthz`` for whether the
server is fine, ``/varz`` for its figures, ``/connz`` for the client connections
and ``/jsz`` for JetStream, with ``streams=true&consumers=true`` for each stream
and its consumers.

⚠️ The monitoring port is not the client port. It is off until the server is
started with ``-m 8222`` or ``http_port: 8222`` in its configuration, and it has
no sign-in of its own: it shows every connection's name and address to whoever
reaches it. A user and password are only for a reverse proxy in front of it.

⚠️ ``/healthz`` says ``{"status": "ok"}`` with 200, and an error with 503 and
``status`` other than ok; the card is red then, with the server's reason.

⚠️ The counters in ``/varz`` (messages and bytes in and out, slow consumers)
run from the server's start. ``uptime`` is written the Go way ("1d2h3m4s");
``start`` is read instead.

⚠️ A server without JetStream answers ``/jsz`` with 200 and ``"disabled": true``,
not with an error. The streams card says so.

Checked against nats-server v2.15.3 running locally on 2026-11-29, with two
accounts, JetStream on, two named clients, two streams with 320 messages, a
durable consumer with 280 pending, and a second server without JetStream.
"""

from __future__ import annotations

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
    ago,
    base_url,
    human_bytes,
    measured,
)

HINT = "The monitoring port of nats-server (usually 8222, set with -m or http_port), not the client port 4222."


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _limit(options: dict[str, Any], default: int = 10) -> int:
    return max(1, min(100, _int(options.get("limit")) or default))


class NatsAdapter(Adapter):
    kind = "nats"
    label = "NATS"
    category = "hosts"
    description = "A NATS server from its monitoring port: health, connections and messages, the clients connected, and the JetStream streams with their consumers."
    icon = "lucide:message-square"
    beta = True
    docs_url = "https://docs.nats.io/running-a-nats-service/nats_admin/monitoring"
    keywords = ("JetStream", "message broker", "nats-server")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="http://nats:8222", help=HINT),
        Field("username", "Username", help="Only for a reverse proxy in front of the monitoring port; nats-server itself asks for none."),
        Field("password", "Password", type="password", secret=True),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="server", label="Server", description="Whether the server is healthy, how many clients are connected, the messages in and out since it started, and slow consumers.",
                   renderer="value", default_size=(3, 2), refresh_seconds=30, metrics=("connections",)),
        WidgetType(kind="connections", label="Connections", description="The clients connected now, busiest first, with their address, subscriptions and messages.",
                   renderer="list", default_size=(3, 3), refresh_seconds=30,
                   options=(Field("limit", "Entries", type="number", default=10),)),
        WidgetType(kind="streams", label="JetStream", description="Every JetStream stream with its messages and size, and the messages its consumers have not taken yet.",
                   renderer="list", default_size=(3, 3), refresh_seconds=60,
                   options=(Field("pending_warn", "Amber from pending messages", type="number", default=1000,
                                  help="A consumer with this many messages waiting turns its stream amber. 0 never does."),)),
    )

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, cache: float = 10, params: dict[str, Any] | None = None,
                   health: bool = False) -> Any:
        auth = (str(config.get("username")), str(config.get("password") or "")) if config.get("username") else None
        response = await ctx.request("GET", f"{base_url(config)}{path}", params=params, auth=auth, verify=not config.get("insecure"),
                                     cache_seconds=cache, auth_errors=False)
        if response.status_code in (401, 403):
            raise AuthFailed("The proxy in front of NATS refused the user or password.",
                             hint="nats-server's monitoring port has no sign-in; these are the proxy's.")
        if response.status_code >= 400 and not (health and response.status_code == 503):
            raise AdapterError(f"NATS answered with HTTP {response.status_code}.", code="http_error", hint=HINT)
        try:
            answer = response.json()
        except ValueError as failure:
            raise AdapterError("NATS did not answer with JSON.", code="not_json", hint=HINT) from failure
        if not isinstance(answer, dict):
            raise AdapterError("NATS did not answer as its monitoring port does.", code="not_json", hint=HINT)
        return answer

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        varz = await self._get(config, ctx, "/varz", cache=0)
        if "server_id" not in varz:
            raise AdapterError("This does not look like the monitoring port of nats-server.", code="not_nats", hint=HINT)
        return f"NATS {varz.get('version', '?')} ({varz.get('server_name') or varz.get('server_id')}) answers, with {_int(varz.get('connections'))} connections."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        if widget_kind == "connections":
            limit = _limit(options)
            return _connections(await self._get(config, ctx, "/connz", params={"sort": "msgs_to", "limit": limit}), limit)
        if widget_kind == "streams":
            return _streams(await self._get(config, ctx, "/jsz", cache=30, params={"streams": "true", "consumers": "true"}), options)
        health = await self._get(config, ctx, "/healthz", health=True)
        return _server(await self._get(config, ctx, "/varz"), health)

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        if widget_kind == "connections":
            return _connections({"num_connections": 4, "total": 4, "connections": [
                {"cid": 12, "name": "orders-api", "ip": "192.168.1.31", "lang": "go", "version": "1.48.0", "subscriptions": 6, "in_msgs": 182_400 + tick * 40, "out_msgs": 91_200, "pending_bytes": 0},
                {"cid": 15, "name": "billing-worker", "ip": "192.168.1.32", "lang": "python3", "version": "2.17.0", "subscriptions": 2, "in_msgs": 0, "out_msgs": 90_310 + tick * 20, "pending_bytes": 0},
                {"cid": 21, "name": "", "ip": "192.168.1.40", "lang": "nats.js", "version": "2.29.3", "subscriptions": 1, "in_msgs": 3_120, "out_msgs": 12, "pending_bytes": 0},
                {"cid": 22, "name": "telegraf", "ip": "192.168.1.20", "lang": "go", "version": "1.48.0", "subscriptions": 1, "in_msgs": 0, "out_msgs": 8_840, "pending_bytes": 0},
            ]}, _limit(options))
        if widget_kind == "streams":
            return _streams({"account_details": [{"name": "APP", "stream_detail": [
                {"name": "ORDERS", "state": {"messages": 12_480, "bytes": 3_640_000, "consumer_count": 2}, "consumer_detail": [
                    {"name": "shipper", "num_pending": 3, "num_ack_pending": 1, "num_redelivered": 0},
                    {"name": "invoicer", "num_pending": 0, "num_ack_pending": 0, "num_redelivered": 0}]},
                {"name": "EVENTS", "state": {"messages": 98_211, "bytes": 21_400_000, "consumer_count": 1}, "consumer_detail": [
                    {"name": "archiver", "num_pending": 1_840, "num_ack_pending": 0, "num_redelivered": 2}]},
                {"name": "KV_settings", "state": {"messages": 42, "bytes": 6_100, "consumer_count": 0}},
            ]}]}, options)
        connections = int(fake.walk("nats-connections", tick, 18, 26))
        return _server({"version": "2.15.3", "server_name": "nats-1", "connections": connections, "subscriptions": 214,
                        "in_msgs": 4_812_330 + tick * 120, "out_msgs": 9_220_114 + tick * 230, "slow_consumers": 0,
                        "mem": 41_000_000, "start": ""}, {"status": "ok"})


ADAPTER = NatsAdapter()


def _server(varz: dict[str, Any], health: dict[str, Any]) -> WidgetData:
    """Health, connections and messages. Red when ``/healthz`` is not ok, amber for slow consumers."""
    healthy = health.get("status") == "ok"
    slow = _int(varz.get("slow_consumers"))
    connections = _int(varz.get("connections"))
    secondary: list[dict[str, Any]] = [
        {"label": "Messages in", "value": _int(varz.get("in_msgs"))},
        {"label": "Messages out", "value": _int(varz.get("out_msgs"))},
        {"label": "Subscriptions", "value": _int(varz.get("subscriptions"))},
        {"label": "Slow consumers", "value": slow},
    ]
    if varz.get("mem"):
        secondary.append({"label": "Memory", "value": human_bytes(_int(varz.get("mem")))})
    since = ago(varz.get("start")) if varz.get("start") else ""
    if since:
        secondary.append({"label": "Up", "value": since})
    notice = "" if healthy else f"Not healthy: {health.get('error') or health.get('status') or 'no reason given'}"
    return WidgetData(
        status="bad" if not healthy else "warn" if slow else "ok",
        primary={"label": "Connections", "value": connections, "metric": "connections"},
        secondary=secondary,
        metrics=measured({"connections": connections}),
        meta={"notice": notice},
    )


def _connections(connz: dict[str, Any], limit: int) -> WidgetData:
    """The clients connected now, busiest first (``sort=msgs_to``), each with its address and subscriptions.

    A client that gave no name is shown by its address; ``pending_bytes`` is what the server holds back for a client
    that does not read fast enough, and turns its row amber.
    """
    rows = []
    for connection in connz.get("connections") or []:
        if not isinstance(connection, dict):
            continue
        name = str(connection.get("name") or "")
        address = str(connection.get("ip") or "?")
        client = " ".join(part for part in (str(connection.get("lang") or ""), str(connection.get("version") or "")) if part)
        subscriptions = _int(connection.get("subscriptions"))
        pending = _int(connection.get("pending_bytes"))
        rows.append({
            "id": str(connection.get("cid") or address),
            "title": name or address,
            "subtitle": " · ".join(part for part in ((address if name else ""), client, f"{subscriptions} subs") if part),
            "value": f"↓ {_int(connection.get('in_msgs'))} ↑ {_int(connection.get('out_msgs'))}",
            "status": "warn" if pending else "ok",
        })
    total = _int(connz.get("total") or connz.get("num_connections"))
    return WidgetData(status="warn" if any(row["status"] == "warn" for row in rows) else "ok", items=rows[:limit],
                      secondary=[{"label": "Connections", "value": total}], meta={"empty": "No client is connected."})


def _streams(jsz: dict[str, Any], options: dict[str, Any]) -> WidgetData:
    """Each stream with its messages, size and the messages its consumers still have to take.

    ``num_pending`` is what a consumer has not been sent yet, ``num_ack_pending`` what it was sent and has not
    acknowledged; both are waiting. A stream turns amber when one of its consumers has as many waiting as the card is
    set to, or when messages had to be sent again.
    """
    if jsz.get("disabled"):
        return WidgetData(status="unknown", items=[], meta={"empty": "JetStream is not enabled on this server."})
    warn_from = _int(options.get("pending_warn")) if options.get("pending_warn") not in (None, "") else 1000
    rows = []
    for account in jsz.get("account_details") or []:
        if not isinstance(account, dict):
            continue
        for stream in account.get("stream_detail") or []:
            if not isinstance(stream, dict):
                continue
            state = stream.get("state") or {}
            consumers = [one for one in stream.get("consumer_detail") or [] if isinstance(one, dict)]
            waiting = sum(_int(one.get("num_pending")) + _int(one.get("num_ack_pending")) for one in consumers)
            redelivered = sum(_int(one.get("num_redelivered")) for one in consumers)
            busy = warn_from > 0 and any(_int(one.get("num_pending")) + _int(one.get("num_ack_pending")) >= warn_from for one in consumers)
            count = _int(state.get("consumer_count"))
            parts = [f"{_int(state.get('messages'))} messages", human_bytes(_int(state.get("bytes"))),
                     "1 consumer" if count == 1 else f"{count} consumers"]
            if redelivered:
                parts.append(f"{redelivered} redelivered")
            rows.append({
                "id": f"{account.get('name')}/{stream.get('name')}",
                "title": str(stream.get("name") or "?"),
                "subtitle": " · ".join(parts),
                "value": f"{waiting} waiting" if consumers else "",
                "status": "warn" if busy or redelivered else "ok",
            })
    rows.sort(key=lambda row: (row["status"] != "warn", str(row["title"]).lower()))
    return WidgetData(status="warn" if any(row["status"] == "warn" for row in rows) else "ok", items=rows,
                      secondary=[{"label": "Streams", "value": len(rows)}, {"label": "Messages", "value": _int(jsz.get("messages"))}],
                      meta={"empty": "There is no stream yet."})
