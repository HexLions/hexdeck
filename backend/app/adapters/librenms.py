"""LibreNMS: the devices of a network monitoring system and its active alerts.

LibreNMS's REST API, read-only: ``GET /api/v0/devices`` for every device with
its status in one call, ``GET /api/v0/alerts`` for the active alerts in one call
and ``GET /api/v0/system`` for the version. ``/api/v0/faults`` is the same
route under its newer name. Every call carries the token in ``X-Auth-Token``.

Written from LibreNMS's source at 26.11.0 (``routes/api.php``,
``includes/html/api_functions.inc.php``, ``app/Http/Resources/Device.php``,
``app/Models/Device.php``, ``app/Models/AlertFault.php``,
``app/Providers/AppServiceProvider.php``, ``doc/API/``). Not yet run against an
instance.

⚠️ A token is made under Settings, API Settings, API Access, and looks like
``1|abc...``. The API accepts it in ``X-Auth-Token`` or as a bearer token. A
wrong one is refused by Laravel's authentication before any LibreNMS code runs,
which in Laravel answers 401 with ``{"message": "Unauthenticated."}`` and no
``status`` field; that answer comes from the framework, not from LibreNMS's
source, and is treated as "any 401 or 403". The answers LibreNMS builds itself
are ``{"status": "ok", ...}`` and ``{"status": "error", "message": ...}``.

⚠️ The token's user decides what is listed: a user without global read sees only
the devices (and the alerts of the devices) the user was given. An empty list
can therefore be a restricted user, not a quiet network, and a user without the
right to view devices or alerts is refused with 403.

⚠️ A device is up, down, disabled or ignored, and the API's own filters
(``type=up`` and ``type=down``) leave out the disabled and the ignored ones, as
the cards do. A disabled device is not polled and an ignored one raises no
alert; both can have ``status`` 0 and are neither down nor a problem.

⚠️ The API says nothing of since when a device is down. ``uptime`` of a down
device is the last uptime it reported, not the time it has been down.
``last_polled`` is only written by a poll that found the device up, so for a
down device it is the last time it answered: the device has been down for at
least that long. ``status_reason`` is the list of availability checks that
failed, ``icmp`` (no ping answer), ``snmp`` (no SNMP answer), ``ipmi``,
``proxmox-api`` or ``unix-agent``, joined with commas, and empty for a device
that is up.

⚠️ The list of devices is the dearest call: LibreNMS builds the whole resource
of every device, with its location and its SNMP settings, and answers with all
of it. The overview and the down card read the same list and share one call
within a few seconds. Do not pass ``order``: a value without a space makes the
alert list fail on the server.

⚠️ ``alerts`` lists only the active ones (state 1): an acknowledged alert is
state 2 and is left out, which is what an operator wants on a board. The
alert's ``timestamp`` and ``first_seen`` are database times without a time zone
and are read as UTC; a LibreNMS whose database runs in another zone shows ages
that are off by the difference. One rule can fire several times on one device
(once per port, sensor or other entity), and the rows then read alike.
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

HINT = "The address of LibreNMS as it opens in a browser, such as http://librenms.local (without /api/v0)."
TOKEN_HINT = "An API token from Settings, API Settings, API Access in LibreNMS. Its user needs to be allowed to see devices and alerts, such as a global read user."
#: ``status_reason`` words as they read on the card.
REASONS = {
    "icmp": "No ping answer",
    "snmp": "No SNMP answer",
    "ipmi": "No IPMI answer",
    "proxmox-api": "No Proxmox API answer",
    "unix-agent": "No agent answer",
}
SEVERITY_WORDS = {"critical": "Critical", "warning": "Warning", "ok": "OK"}
SEVERITY_COLOURS = {"critical": "bad", "warning": "warn", "ok": "ok"}
SEVERITY_ORDER = {"critical": 0, "warning": 1, "ok": 2}


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _root(config: dict[str, Any]) -> str:
    """The address given, without a trailing slash and without ``/api/v0`` if it was pasted with it."""
    url = base_url(config)
    return url[: -len("/api/v0")] if url.endswith("/api/v0") else url


class LibreNMSAdapter(Adapter):
    kind = "librenms"
    label = "LibreNMS"
    category = "network"
    description = "LibreNMS network monitoring: how many devices are up and down, the devices that are down, and the active alerts."
    icon = "librenms"
    beta = True
    docs_url = "https://docs.librenms.org/API/"
    keywords = ("network monitoring", "snmp", "nms")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="http://librenms.local", help=HINT),
        Field("token", "API token", type="password", required=True, secret=True, help=TOKEN_HINT),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="Devices up, down, disabled and ignored, and the active alerts by severity; red with a device down or a critical alert.",
                   renderer="value", default_size=(3, 2), refresh_seconds=60, metrics=("devices_up", "devices_down", "alerts")),
        WidgetType(kind="down", label="Devices down", description="The devices that are down, with what failed and, on the right, how long ago each last answered; the longest down first.",
                   renderer="list", default_size=(3, 3), refresh_seconds=60,
                   options=(Field("limit", "Entries", type="number", default=10),)),
        WidgetType(kind="alerts", label="Active alerts", description="The active alerts with their rule, device, severity and how long ago each started; critical first.",
                   renderer="list", default_size=(3, 3), refresh_seconds=60,
                   options=(Field("limit", "Entries", type="number", default=10),)),
    )

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, key: str, cache: float = 15) -> list[dict[str, Any]]:
        """One list of the API: ``key`` names the list in the answer. A refusal, an error answer or a page that is not LibreNMS is said as such."""
        response = await ctx.request(
            "GET", f"{_root(config)}/api/v0/{path}",
            headers={"X-Auth-Token": str(config.get("token") or ""), "Accept": "application/json"},
            verify=not config.get("insecure"), cache_seconds=cache, auth_errors=False, timeout=30,
        )
        if response.status_code in (401, 403):
            raise AuthFailed("LibreNMS refused the API token." if response.status_code == 401
                             else "LibreNMS refused this token's user the list.", hint=TOKEN_HINT)
        try:
            answer = response.json()
        except ValueError as failure:
            if response.status_code >= 400:
                raise AdapterError(f"LibreNMS answered with HTTP {response.status_code}.", code="http_error", hint=HINT) from failure
            raise AdapterError("LibreNMS did not answer with JSON.", code="not_json", hint=HINT) from failure
        if response.status_code >= 400 or not isinstance(answer, dict):
            detail = str(answer.get("message") or "") if isinstance(answer, dict) else ""
            raise AdapterError(f"LibreNMS answered with HTTP {response.status_code}" + (f": {detail[:160]}" if detail else "."),
                               code="http_error", hint=HINT)
        if answer.get("status") != "ok":
            raise AdapterError(f"LibreNMS reported an error: {str(answer.get('message') or 'no reason given')[:160]}", code="api_error", hint=HINT)
        rows = answer.get(key)
        return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        system = await self._get(config, ctx, "system", "system", cache=0)
        devices = await self._get(config, ctx, "devices", "devices", cache=0)
        version = str((system[0] if system else {}).get("local_ver") or "")
        return f"LibreNMS{' ' + version if version else ''} answers, with {len(devices)} devices."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        limit = max(1, min(100, _int(options.get("limit")) or 10))
        if widget_kind == "alerts":
            return _alerts(await self._get(config, ctx, "alerts", "alerts"), limit)
        devices = await self._get(config, ctx, "devices", "devices")
        if widget_kind == "down":
            return _down(devices, limit)
        return _overview(devices, await self._get(config, ctx, "alerts", "alerts"))

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        now = 1_800_000_000
        devices = [
            {"device_id": 1, "hostname": "core-sw.local", "sysName": "core-sw", "display": "core-sw", "status": 1, "ignore": 0, "disabled": 0},
            {"device_id": 2, "hostname": "192.168.1.2", "sysName": "ap-garage", "display": "ap-garage", "status": 1, "ignore": 0, "disabled": 0},
            {"device_id": 3, "hostname": "192.168.1.3", "sysName": "nas", "display": "nas", "status": 1, "ignore": 0, "disabled": 0},
            {"device_id": 4, "hostname": "192.168.1.4", "sysName": "ap-attic", "display": "ap-attic", "status": 0, "ignore": 0, "disabled": 0,
             "status_reason": "icmp", "last_polled": now - 3 * 3600},
            {"device_id": 5, "hostname": "printer.local", "sysName": "", "display": "printer.local", "status": 0, "ignore": 0, "disabled": 0,
             "status_reason": "snmp", "last_polled": now - 25 * 60},
            {"device_id": 6, "hostname": "old-router.local", "sysName": "old-router", "display": "old-router", "status": 0, "ignore": 0, "disabled": 1},
            {"device_id": 7, "hostname": "lab-sw.local", "sysName": "lab-sw", "display": "lab-sw", "status": 1, "ignore": 1, "disabled": 0},
        ]
        alerts = [
            {"id": 11, "hostname": "192.168.1.4", "name": "Device Down (ICMP)", "severity": "critical", "state": 1, "first_seen": now - 3 * 3600},
            {"id": 12, "hostname": "nas", "name": "Disk usage over 90%", "severity": "warning", "state": 1, "first_seen": now - 2 * 86400},
            {"id": 13, "hostname": "core-sw", "name": "Port utilisation over 80%", "severity": "warning" if tick % 2 else "critical",
             "state": 1, "first_seen": now - 40 * 60},
        ]
        if widget_kind == "down":
            return _down(devices, 10, now)
        if widget_kind == "alerts":
            return _alerts(alerts, 10, now)
        return _overview(devices, alerts)


ADAPTER = LibreNMSAdapter()


def _name(device: dict[str, Any]) -> str:
    """What the device is called: its display name, else its sysName, else its hostname."""
    return str(device.get("display") or device.get("sysName") or device.get("hostname") or f"#{device.get('device_id')}")


def _kind(device: dict[str, Any]) -> str:
    """``disabled`` wins over ``ignored``, which wins over the status, as the API's own filters put it."""
    if _int(device.get("disabled")):
        return "disabled"
    if _int(device.get("ignore")):
        return "ignored"
    if device.get("status") in (None, ""):
        # Never polled yet: neither up nor down.
        return "unknown"
    return "up" if _int(device.get("status")) else "down"


def _overview(devices: list[dict[str, Any]], alerts: list[dict[str, Any]]) -> WidgetData:
    """Devices by kind and active alerts by severity. Red with a device down or a critical alert, amber with a warning."""
    kinds = [_kind(device) for device in devices]
    up, down = kinds.count("up"), kinds.count("down")
    severities = [str(alert.get("severity") or "") for alert in alerts]
    critical, warning = severities.count("critical"), severities.count("warning")
    return WidgetData(
        status="bad" if down or critical else "warn" if warning else "ok",
        primary={"label": "Devices up", "value": f"{up}/{up + down}", "metric": "devices_up"},
        secondary=[
            {"label": "Down", "value": down, "metric": "devices_down"},
            {"label": "Disabled", "value": kinds.count("disabled")},
            {"label": "Ignored", "value": kinds.count("ignored")},
            {"label": "Critical alerts", "value": critical},
            {"label": "Warning alerts", "value": warning},
        ],
        metrics=measured({"devices_up": up, "devices_down": down, "alerts": len(alerts)}),
        meta={"notice": "" if devices else "LibreNMS lists no device for this token's user."},
    )


def _down(devices: list[dict[str, Any]], limit: int, now: float | None = None) -> WidgetData:
    """The devices that are down, the longest first. ``last_polled`` is the last poll that found the device up."""
    rows = []
    for device in devices:
        if _kind(device) != "down":
            continue
        reasons = [REASONS.get(word, word) for word in str(device.get("status_reason") or "").split(",") if word]
        hostname = str(device.get("hostname") or "")
        name = _name(device)
        age = ago(device.get("last_polled"), now)
        rows.append((str(device.get("last_polled") or "~"), {
            "id": str(device.get("device_id") or hostname),
            "title": name,
            "subtitle": " · ".join(part for part in (*reasons, hostname if hostname != name else "") if part),
            "value": age or "Down",
            "status": "bad",
        }))
    # ISO times sort as text; a device that was never polled has no time and goes last.
    rows.sort(key=lambda row: (row[0] == "~", row[0], row[1]["title"].lower()))
    items = [row[1] for row in rows]
    return WidgetData(status="bad" if items else "ok", items=items[:limit], secondary=[{"label": "Down", "value": len(items)}],
                      meta={"empty": "No device is down."})


def _alerts(alerts: list[dict[str, Any]], limit: int, now: float | None = None) -> WidgetData:
    """The active alerts, critical first and the newest first within a severity."""
    ordered = sorted(alerts, key=lambda alert: str(alert.get("first_seen") or alert.get("timestamp") or ""), reverse=True)
    ordered.sort(key=lambda alert: SEVERITY_ORDER.get(str(alert.get("severity") or ""), 3))
    items = []
    for alert in ordered:
        severity = str(alert.get("severity") or "")
        age = ago(alert.get("first_seen") or alert.get("timestamp"), now)
        items.append({
            "id": str(alert.get("id")),
            "title": str(alert.get("name") or f"Rule {alert.get('rule_id')}"),
            "subtitle": str(alert.get("hostname") or ""),
            "value": " · ".join(part for part in (SEVERITY_WORDS.get(severity, severity.title()), age) if part),
            "status": SEVERITY_COLOURS.get(severity, "unknown"),
        })
    worst = "bad" if any(item["status"] == "bad" for item in items) else "warn" if any(item["status"] == "warn" for item in items) else "ok"
    return WidgetData(status=worst, items=items[:limit], secondary=[{"label": "Active", "value": len(items)}],
                      meta={"empty": "No alert is active."})
