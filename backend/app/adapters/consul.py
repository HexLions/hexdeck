"""Consul: the services of a datacenter and their health checks.

Consul's HTTP API, read-only: ``/v1/status/leader`` for the leader of the
servers, ``/v1/catalog/services`` for every service with its tags,
``/v1/catalog/nodes`` for the nodes, and ``/v1/health/state/any`` for every
health check in one call, of nodes and services alike.

⚠️ The token goes in ``X-Consul-Token``. A token Consul does not know answers
403 "ACL not found". A token it knows but that may read nothing does **not**
fail: the lists come back empty with 200 and the header
``X-Consul-Results-Filtered-By-Acls: true``. Read that way an empty datacenter
would look healthy, so the card says the token sees nothing instead. The
policy the cards need is ``node_prefix "" { policy = "read" }`` and
``service_prefix "" { policy = "read" }``.

⚠️ ``/v1/status/leader`` answers ``""`` while the servers have no leader; then
nothing can be written in the datacenter, and the card is red.

⚠️ A check is ``passing``, ``warning`` or ``critical`` (``maintenance`` is a
critical check named ``_service_maintenance:`` or ``_node_maintenance``).
``Output`` is what the check itself printed and can be a whole web page; only
its first line is shown, cut short.

Checked against Consul 2.1.0 running locally in dev mode on 2026-11-29, with
ACLs on and the default policy deny, four services (an HTTP check passing, a
TCP check failing, a TTL check set to warning with a note), a read-only token,
a token without rights and one Consul does not know.
"""

from __future__ import annotations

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

HINT = "The address of a Consul agent's HTTP API, usually port 8500."
POLICY = 'A token whose policy reads nodes and services: node_prefix "" { policy = "read" } and service_prefix "" { policy = "read" }.'
#: The worst first, as the rows are sorted.
ORDER = {"critical": 0, "warning": 1, "passing": 2}
COLOURS = {"critical": "bad", "warning": "warn", "passing": "ok"}
WORDS = {"critical": "Critical", "warning": "Warning", "passing": "Passing"}


def _first_line(text: Any, size: int = 120) -> str:
    line = str(text or "").strip().splitlines()[0] if str(text or "").strip() else ""
    return line if len(line) <= size else line[: size - 1] + "…"


class ConsulAdapter(Adapter):
    kind = "consul"
    label = "Consul"
    category = "hosts"
    description = "A Consul datacenter: whether it has a leader, its services with their health, and the checks that are failing."
    icon = "consul"
    beta = True
    docs_url = "https://developer.hashicorp.com/consul/api-docs"
    keywords = ("HashiCorp", "service discovery", "health checks")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="http://consul:8500", help=HINT),
        Field("token", "ACL token", type="password", secret=True,
              help="The SecretID of a token that may read nodes and services. Empty when ACLs are off."),
        Field("datacenter", "Datacenter", placeholder="dc1", help="Empty for the agent's own."),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="The services and nodes, the checks passing, warning and critical, and whether the servers have a leader.",
                   renderer="value", default_size=(3, 2), refresh_seconds=30, metrics=("critical",)),
        WidgetType(kind="services", label="Services", description="Every service with its tags, how many instances it has and how its checks stand; the failing first.",
                   renderer="list", default_size=(3, 3), refresh_seconds=30),
        WidgetType(kind="checks", label="Failing checks", description="The checks that are warning or critical, with their node, service and what they printed.",
                   renderer="list", default_size=(3, 3), refresh_seconds=30,
                   options=(Field("limit", "Entries", type="number", default=10),)),
    )

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, cache: float = 10) -> tuple[Any, bool]:
        headers = {"Accept": "application/json"}
        if config.get("token"):
            headers["X-Consul-Token"] = str(config["token"])
        params = {"dc": str(config["datacenter"])} if config.get("datacenter") else None
        response = await ctx.request("GET", f"{base_url(config)}/v1{path}", headers=headers, params=params, verify=not config.get("insecure"),
                                     cache_seconds=cache, auth_errors=False)
        if response.status_code in (401, 403):
            unknown = "acl not found" in response.text.lower()
            raise AuthFailed("Consul does not know this token." if unknown else "Consul refused the token.",
                             hint=POLICY if not unknown else "The SecretID of the token, not its AccessorID.")
        if response.status_code >= 400:
            detail = _first_line(response.text, 160)
            raise AdapterError(f"Consul answered with HTTP {response.status_code}" + (f": {detail}" if detail else "."), code="http_error", hint=HINT)
        try:
            answer = response.json()
        except ValueError as failure:
            raise AdapterError("Consul did not answer with JSON.", code="not_json", hint=HINT) from failure
        return answer, response.headers.get("x-consul-results-filtered-by-acls", "").lower() == "true"

    async def _state(self, config: dict[str, Any], ctx: Context) -> dict[str, Any]:
        services, hidden_services = await self._get(config, ctx, "/catalog/services")
        checks, hidden_checks = await self._get(config, ctx, "/health/state/any")
        return {"services": services if isinstance(services, dict) else {}, "checks": [one for one in checks or [] if isinstance(one, dict)],
                "hidden": hidden_services or hidden_checks}

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        leader, _ = await self._get(config, ctx, "/status/leader", cache=0)
        services, hidden = await self._get(config, ctx, "/catalog/services", cache=0)
        if hidden and not services:
            raise AuthFailed("Consul answers, but the token may read no service.", hint=POLICY)
        where = f" with the leader at {leader}" if leader else ", but without a leader"
        return f"Consul answers{where}; {len(services or {})} services."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        state = await self._state(config, ctx)
        if widget_kind == "services":
            return _services(state)
        if widget_kind == "checks":
            return _checks(state, max(1, min(100, int(options.get("limit") or 10))))
        leader, _ = await self._get(config, ctx, "/status/leader")
        nodes, _ = await self._get(config, ctx, "/catalog/nodes", cache=60)
        return _overview(state, str(leader or ""), len(nodes or []))

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        def check(node: str, service: str, status: str, output: str = "", sid: str = "") -> dict[str, Any]:
            return {"Node": node, "CheckID": f"service:{sid or service}", "Name": f"Service '{service}' check", "Status": status,
                    "Output": output, "ServiceID": sid or service, "ServiceName": service}

        state = {"services": {"consul": [], "traefik": ["http"], "postgres": ["primary"], "grafana": [], "minio": ["s3"]}, "hidden": False,
                 "checks": [
                     {"Node": "nas-1", "CheckID": "serfHealth", "Name": "Serf Health Status", "Status": "passing", "ServiceName": ""},
                     {"Node": "pi-2", "CheckID": "serfHealth", "Name": "Serf Health Status", "Status": "passing", "ServiceName": ""},
                     check("nas-1", "consul", "passing"), check("nas-1", "traefik", "passing", sid="traefik-1"),
                     check("pi-2", "traefik", "passing", sid="traefik-2"), check("nas-1", "postgres", "passing"),
                     check("pi-2", "grafana", "warning", "HTTP GET http://192.168.1.21:3000/api/health: 429 Too Many Requests"),
                     check("nas-1", "minio", "critical" if tick % 4 else "passing", "dial tcp 192.168.1.20:9000: connect: connection refused"),
                 ]}
        if widget_kind == "services":
            return _services(state)
        if widget_kind == "checks":
            return _checks(state, 10)
        return _overview(state, "192.168.1.20:8300", 2)


ADAPTER = ConsulAdapter()


def _hidden(state: dict[str, Any]) -> bool:
    """The token may read nothing: Consul filtered everything away and said so in a header."""
    return bool(state["hidden"]) and not state["services"] and not state["checks"]


def _overview(state: dict[str, Any], leader: str, nodes: int) -> WidgetData:
    """Services and nodes, the checks by state, and the leader. Red without a leader or with a critical check."""
    counted = {key: sum(1 for check in state["checks"] if check.get("Status") == key) for key in ORDER}
    if _hidden(state):
        return WidgetData(status="unknown", primary={"label": "Services", "value": "–"},
                          meta={"notice": "The token may read no service or node in Consul."})
    return WidgetData(
        status="bad" if not leader or counted["critical"] else "warn" if counted["warning"] else "ok",
        primary={"label": "Services", "value": len(state["services"])},
        secondary=[
            {"label": "Nodes", "value": nodes},
            {"label": "Passing", "value": counted["passing"]},
            {"label": "Warning", "value": counted["warning"]},
            {"label": "Critical", "value": counted["critical"], "metric": "critical"},
            {"label": "Leader", "value": "Yes" if leader else "None"},
        ],
        metrics=measured({"critical": counted["critical"]}),
        meta={"notice": "" if leader else "The Consul servers have no leader."},
    )


def _services(state: dict[str, Any]) -> WidgetData:
    """Each service with its tags, its instances (the service IDs its checks name) and its worst check.

    A service whose instances have no check is shown as such, neither good nor bad.
    """
    rows = []
    for name, tags in sorted(state["services"].items(), key=lambda pair: pair[0].lower()):
        own = [check for check in state["checks"] if check.get("ServiceName") == name]
        instances = {str(check.get("ServiceID") or "") for check in own} - {""}
        worst = min((str(check.get("Status") or "") for check in own), key=lambda status: ORDER.get(status, 3), default="")
        failing = sum(1 for check in own if check.get("Status") in ("warning", "critical"))
        parts = [", ".join(str(tag) for tag in tags or [])] if tags else []
        if instances:
            parts.append("1 instance" if len(instances) == 1 else f"{len(instances)} instances")
        rows.append({
            "id": name,
            "title": name,
            "subtitle": " · ".join(part for part in parts if part),
            "value": f"{failing}/{len(own)} failing" if failing else WORDS.get(worst, "No checks"),
            "status": COLOURS.get(worst, "unknown"),
        })
    rows.sort(key=lambda row: ({"bad": 0, "warn": 1, "ok": 2}.get(row["status"], 3), row["title"].lower()))
    if _hidden(state):
        return WidgetData(status="unknown", items=[], meta={"empty": "The token may read no service or node in Consul."})
    worst = "bad" if any(row["status"] == "bad" for row in rows) else "warn" if any(row["status"] == "warn" for row in rows) else "ok"
    return WidgetData(status=worst if rows else "unknown", items=rows, meta={"empty": "Consul knows no service."})


def _checks(state: dict[str, Any], limit: int) -> WidgetData:
    """The checks that are warning or critical, critical first, each with its node, service and first line of output."""
    failing = [check for check in state["checks"] if check.get("Status") in ("warning", "critical")]
    failing.sort(key=lambda check: (ORDER.get(str(check.get("Status")), 3), str(check.get("ServiceName") or check.get("Name") or "").lower()))
    rows = []
    for check in failing[:limit]:
        service = str(check.get("ServiceName") or "")
        rows.append({
            "id": f"{check.get('Node')}/{check.get('CheckID')}",
            "title": service or str(check.get("Name") or check.get("CheckID") or "?"),
            "subtitle": " · ".join(part for part in (str(check.get("Node") or ""), _first_line(check.get("Output") or check.get("Notes"))) if part),
            "value": WORDS.get(str(check.get("Status")), str(check.get("Status") or "")),
            "status": COLOURS.get(str(check.get("Status")), "unknown"),
        })
    if _hidden(state):
        return WidgetData(status="unknown", items=[], meta={"empty": "The token may read no service or node in Consul."})
    status = "bad" if any(row["status"] == "bad" for row in rows) else "warn" if rows else "ok"
    return WidgetData(status=status, items=rows, secondary=[{"label": "Failing", "value": len(failing)}],
                      meta={"empty": "Every check is passing."})
