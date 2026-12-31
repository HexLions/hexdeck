"""Icinga 2: how many hosts and services are in trouble, and which ones.

Icinga 2's REST API, read-only, over https on port 5665 (the ``api`` feature,
set up by ``icinga2 api setup``). ``GET /v1/status/CIB`` gives the counts of the
whole installation, and ``GET /v1/objects/hosts`` and ``/v1/objects/services``
with ``attrs`` and ``filter`` give the objects in trouble.

Written from Icinga 2's source at v2.16.7 (lib/remote/statushandler.cpp,
objectqueryhandler.cpp, filterutility.cpp, httpserverconnection.cpp and
apiuser.hpp; lib/icinga/cib.cpp, checkable.cpp, checkable.ti, checkresult.ti,
host.cpp, service.cpp; doc/12-icinga2-api.md). Not yet run against an instance.

⚠️ The API user (``ApiUser`` in ``api-users.conf``) signs in with HTTP Basic and
needs ``objects/query/Host``, ``objects/query/Service`` and ``status/query``.
A user without one gets 403 with ``{"error": 403, "status": "Missing
permission: objects/query/service"}``; that sentence is passed on. A wrong
password is 401 with the realm "Icinga 2".

⚠️ The certificate is the one ``icinga2 api setup`` made from Icinga's own CA, so
"Ignore TLS errors" is on by default.

⚠️ A filter needs the ``filter-expression`` permission from v2.16.2 on, but only
where ``enforce_filter_expression_permission`` is true on the ``ApiListener``;
it is false until v2.17 (lib/remote/apilistener.ti). The cards filter, so
a restricted user may need ``filter-expression`` too.

⚠️ ``state`` is a number: hosts 0 up and 1 down; services 0 OK, 1 warning,
2 critical, 3 unknown (lib/icinga/checkresult.ti). A host check that returns
warning is *up* (Host::CalculateState).

⚠️ An object that has never been checked has the raw state unknown, which is
**down** for a host (``Host::GetState`` of 3). The API does not say "pending" there
(only the IcingaDB writer does). ``CIB`` therefore counts such a host in
``num_hosts_down`` and such a service in ``num_services_unknown``. The cards use
``problem`` (true only with a check result that is not OK) to filter, and
take ``num_hosts_problem`` for the hosts down and ``num_services_pending``
off the unknown services.

⚠️ ``handled`` is what Icinga Web calls handled: a problem that is
acknowledged or in downtime; for a service also one whose host is a problem.
It is not ``num_services_handled - num_services_problem``: CIB counts an OK
service on a problem host as handled, so the unhandled services are asked for
with a filter on ``handled`` instead.

⚠️ ``acknowledgement`` is 0 none, 1 normal, 2 sticky; ``downtime_depth`` counts
the downtimes in force. Both come as numbers with a decimal (``0.0``).

⚠️ The API has no ``limit``; the filter is what bounds the answer. ``last_check_result.output``
is the plugin's output and can have several lines; the first is shown, cut short.
The name of a service object is ``host!service``.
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
    ago,
    base_url,
    measured,
)

HINT = "The address of the Icinga 2 API, usually https://icinga:5665 (feature api, port 5665)."
PERMISSIONS = ("An ApiUser with the permissions objects/query/Host, objects/query/Service and status/query "
               "(and filter-expression where the ApiListener enforces it).")
HOST_FIELDS = ["name", "display_name", "state", "acknowledgement", "downtime_depth", "handled", "last_check_result", "last_state_change"]
#: The word and the colour of a state, by kind of object.
HOST_STATES = {1: ("Down", "bad")}
SERVICE_STATES = {1: ("Warning", "warn"), 2: ("Critical", "bad"), 3: ("Unknown", "warn")}
#: How the problems are ordered after the unhandled ones: hosts, then critical, unknown, warning.
RANK = {"host": 0, "critical": 1, "unknown": 2, "warning": 3}


def _number(value: Any) -> int:
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


def _first_line(text: Any, size: int = 140) -> str:
    stripped = str(text or "").strip()
    line = stripped.splitlines()[0].strip() if stripped else ""
    return line if len(line) <= size else line[: size - 1] + "…"


class IcingaAdapter(Adapter):
    kind = "icinga"
    label = "Icinga"
    category = "monitoring"
    description = "Icinga 2 from its REST API: hosts and services by state, and the problems nobody has acknowledged yet."
    icon = "icinga"
    beta = True
    docs_url = "https://icinga.com/docs/icinga-2/latest/doc/12-icinga2-api/"
    keywords = ("Icinga 2", "monitoring", "nagios")
    fields = (
        Field("url", "API address", type="url", required=True, placeholder="https://icinga:5665", help=HINT),
        Field("username", "API user", required=True, help="The ApiUser from api-users.conf."),
        Field("password", "Password", type="password", secret=True, required=True),
        Field("insecure", "Ignore TLS errors", type="bool", default=True,
              help="Icinga's API answers with a certificate from its own CA."),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="The problems nobody has handled, hosts up and down, and services OK, warning, critical and unknown. Red with a host down or a critical service.",
                   renderer="value", default_size=(3, 2), refresh_seconds=30, metrics=("unhandled", "critical")),
        WidgetType(kind="problems", label="Problems", description="Hosts that are down and services that are not OK, unhandled first, with the first line of what the check printed.",
                   renderer="list", default_size=(3, 3), refresh_seconds=30,
                   options=(Field("hide_handled", "Only unhandled problems", type="bool", default=False),
                            Field("limit", "Entries", type="number", default=15))),
    )

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, params: dict[str, Any] | None = None,
                   cache: float = 10) -> list[dict[str, Any]]:
        auth = (str(config.get("username") or ""), str(config.get("password") or ""))
        response = await ctx.request("GET", f"{base_url(config)}/v1{path}", auth=auth, params=params,
                                     headers={"Accept": "application/json"}, verify=not config.get("insecure"),
                                     cache_seconds=cache, auth_errors=False)
        if response.status_code == 401:
            raise AuthFailed("Icinga refused the API user or password.", hint=PERMISSIONS, status=401)
        try:
            answer = response.json()
        except ValueError as failure:
            if response.status_code == 403:
                raise AuthFailed("Icinga refused this API user.", hint=PERMISSIONS, status=403) from failure
            if response.status_code >= 400:
                raise AdapterError(f"Icinga answered with HTTP {response.status_code}.", code="http_error", hint=HINT) from failure
            raise AdapterError("This did not answer with JSON, so it is not the Icinga API.", code="not_json", hint=HINT) from failure
        said = str(answer.get("status") or "") if isinstance(answer, dict) else ""
        if response.status_code == 403:
            raise AuthFailed(f"Icinga refused this API user: {said}" if said else "Icinga refused this API user.", hint=PERMISSIONS, status=403)
        if response.status_code >= 400:
            raise AdapterError(f"Icinga answered with HTTP {response.status_code}" + (f": {said}" if said else "."), code="http_error", hint=HINT)
        results = answer.get("results") if isinstance(answer, dict) else None
        if not isinstance(results, list):
            raise AdapterError("This is not the Icinga API.", code="not_icinga", hint=HINT)
        return [one for one in results if isinstance(one, dict)]

    async def _cib(self, config: dict[str, Any], ctx: Context, cache: float = 10) -> dict[str, Any]:
        results = await self._get(config, ctx, "/status/CIB", cache=cache)
        status = results[0].get("status") if results else None
        if not isinstance(status, dict) or "num_hosts_up" not in status:
            raise AdapterError("Icinga did not give its check statistics.", code="no_cib", hint="The user needs the permission status/query.")
        return status

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        cib = await self._cib(config, ctx, cache=0)
        hosts = _number(cib.get("num_hosts_up")) + _number(cib.get("num_hosts_down")) + _number(cib.get("num_hosts_unreachable"))
        services = sum(_number(cib.get(f"num_services_{name}")) for name in ("ok", "warning", "critical", "unknown"))
        # The same queries the cards make, so a missing permission is found now and not on the board.
        await self._get(config, ctx, "/objects/hosts", {"attrs": ["name"], "filter": "host.problem"}, cache=0)
        await self._get(config, ctx, "/objects/services", {"attrs": ["name"], "filter": "service.problem"}, cache=0)
        return f"Icinga answers, with {hosts} hosts and {services} services."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        if widget_kind == "problems":
            hosts = await self._get(config, ctx, "/objects/hosts", {"attrs": HOST_FIELDS, "filter": "host.problem"})
            services = await self._get(config, ctx, "/objects/services", {"attrs": HOST_FIELDS, "filter": "service.problem"})
            return _problems(hosts, services, options)
        cib = await self._cib(config, ctx)
        unhandled = await self._get(config, ctx, "/objects/services", {"attrs": ["state"], "filter": "service.problem && !service.handled"})
        return _overview(cib, [_number((one.get("attrs") or {}).get("state")) for one in unhandled])

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        def entry(name: str, state: int, output: str, *, handled: bool = False, ack: int = 0, down: int = 0, since: float = 0) -> dict[str, Any]:
            return {"name": name, "attrs": {"name": name.split("!")[-1], "display_name": name.split("!")[-1], "state": float(state),
                                           "acknowledgement": float(ack), "downtime_depth": float(down), "handled": handled,
                                           "last_check_result": {"output": output}, "last_state_change": since}}

        import time

        now = time.time()
        hosts = [entry("nas-2", 1, "PING CRITICAL - Packet loss = 100%", since=now - 1_500),
                 entry("printer", 1, "PING CRITICAL - Packet loss = 100%", handled=True, ack=1, since=now - 86_400 * 3)]
        services = [
            entry("web-1!disk /", 2 if tick % 5 else 1, "DISK CRITICAL - free space: / 1.2 GiB (3.1%)", since=now - 3_600),
            entry("web-1!apt", 1, "APT WARNING: 14 packages available for upgrade", since=now - 86_400 * 2),
            entry("db-1!backup age", 3, "UNKNOWN - cannot read /var/backups", since=now - 7_200),
            entry("web-1!http", 2, "connect to address 192.168.1.30 and port 443: Connection refused", handled=True, down=1, since=now - 600),
        ]
        if widget_kind == "problems":
            return _problems(hosts, services, options)
        cib = {"num_hosts_up": 11, "num_hosts_down": 1, "num_hosts_problem": 2, "num_hosts_handled": 1, "num_hosts_unreachable": 0,
               "num_services_ok": 64, "num_services_warning": 1, "num_services_critical": 1 + tick % 2, "num_services_unknown": 1, "num_services_pending": 0}
        return _overview(cib, [2, 1, 3])


ADAPTER = IcingaAdapter()


def _overview(cib: dict[str, Any], unhandled_services: list[int]) -> WidgetData:
    """Unhandled problems and the counts of CIB. Red with an unhandled host down or an unhandled critical service.

    Hosts down are ``num_hosts_problem`` (down, with a check result that says so, unreachable ones included); the
    unknown services leave out those never checked.
    """
    hosts_down = _number(cib.get("num_hosts_problem"))
    hosts_unhandled = max(0, hosts_down - _number(cib.get("num_hosts_handled")))
    critical_unhandled = sum(1 for state in unhandled_services if state == 2)
    unhandled = hosts_unhandled + len(unhandled_services)
    unknown = max(0, _number(cib.get("num_services_unknown")) - _number(cib.get("num_services_pending")))
    return WidgetData(
        status="bad" if hosts_unhandled or critical_unhandled else "warn" if unhandled else "ok",
        primary={"label": "Unhandled problems", "value": unhandled, "metric": "unhandled"},
        secondary=[
            {"label": "Hosts up", "value": _number(cib.get("num_hosts_up"))},
            {"label": "Hosts down", "value": hosts_down},
            {"label": "OK", "value": _number(cib.get("num_services_ok"))},
            {"label": "Warning", "value": _number(cib.get("num_services_warning"))},
            {"label": "Critical", "value": _number(cib.get("num_services_critical")), "metric": "critical"},
            {"label": "Unknown", "value": unknown},
        ],
        metrics=measured({"unhandled": unhandled, "critical": _number(cib.get("num_services_critical"))}),
    )


def _problems(hosts: list[dict[str, Any]], services: list[dict[str, Any]], options: dict[str, Any]) -> WidgetData:
    """Hosts down and services not OK. Unhandled first, then hosts, critical, unknown and warning.

    A problem that is acknowledged, in downtime or on a host that is a problem is grey and says so.
    """
    rows = []
    for kind, found in (("host", hosts), ("service", services)):
        for entry in found:
            attrs = entry.get("attrs") if isinstance(entry.get("attrs"), dict) else {}
            state = _number(attrs.get("state"))
            word, colour = (HOST_STATES if kind == "host" else SERVICE_STATES).get(state, ("Problem", "warn"))
            full = str(entry.get("name") or attrs.get("name") or "?")
            host, _, service = full.partition("!")
            title = host if kind == "host" else f"{host} / {attrs.get('display_name') or service}"
            if kind == "host" and attrs.get("display_name"):
                title = str(attrs["display_name"])
            handled = attrs.get("handled") is True
            if handled and options.get("hide_handled"):
                continue
            why = ("acknowledged" if _number(attrs.get("acknowledgement")) > 0 else "in downtime" if _number(attrs.get("downtime_depth")) > 0
                   else "host down" if kind == "service" else "")
            checked = attrs.get("last_check_result") if isinstance(attrs.get("last_check_result"), dict) else {}
            since = ago(attrs.get("last_state_change")) if _number(attrs.get("last_state_change")) > 0 else ""
            rows.append({
                "id": full,
                "title": title,
                "subtitle": " · ".join(part for part in (_first_line(checked.get("output")), since) if part),
                "value": f"{word} · {why}" if handled and why else word,
                "status": "unknown" if handled else colour,
                "_sort": (handled, RANK["host"] if kind == "host" else RANK.get(word.lower(), 4), title.lower()),
            })
    rows.sort(key=lambda row: row["_sort"])
    for row in rows:
        del row["_sort"]
    open_ones = [row for row in rows if row["status"] != "unknown"]
    limit = max(1, min(100, _number(options.get("limit")) or 15))
    return WidgetData(
        status="bad" if any(row["status"] == "bad" for row in rows) else "warn" if open_ones else "ok",
        items=rows[:limit],
        secondary=[{"label": "Unhandled", "value": len(open_ones)}, {"label": "Problems", "value": len(rows)}],
        meta={"empty": "Every host is up and every service is OK."},
    )
