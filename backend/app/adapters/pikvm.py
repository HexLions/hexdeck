"""PiKVM: the host's power LED, its video and virtual drive, and the PiKVM's own health.

kvmd's HTTP API, read-only: ``GET /api/info`` (version, model, temperature,
throttling, uptime), ``GET /api/atx`` (the host's power and disk LEDs),
``GET /api/streamer`` (whether video is captured, and its resolution) and
``GET /api/msd`` (the virtual mass storage drive). Every answer is wrapped as
``{"ok": true, "result": {...}}``. Nothing is ever written: no ATX button, no
keyboard or mouse, no change to the drive.

Written from PiKVM's source at v4.250 (``kvmd/apps/kvmd/api/info.py``,
``atx.py``, ``streamer.py``, ``msd.py``, ``auth.py``, ``kvmd/apps/kvmd/auth.py``,
``kvmd/apps/kvmd/info/{system,health,meta,uptime}.py``,
``kvmd/plugins/atx/{gpio,disabled}.py``, ``kvmd/plugins/msd/{disabled,otg/__init__}.py``,
``kvmd/htserver.py``) and, for the streamer's own state, ustreamer's
``src/ustreamer/http/server.c`` on its default branch. Not yet run against an
instance.

⚠️ Sign-in is two headers, ``X-KVMD-User`` and ``X-KVMD-Passwd``, on every
request. A wrong user or password answers **403** (``Forbidden``); no
credentials at all, **401**. The password may only hold printable ASCII
(``valid_passwd``) and the user name only lower-case letters, digits and ``@._-``, starting with a
letter or ``_`` (``valid_user``); a Basic header
would also do, but kvmd splits it at every ``:``, so a password with a colon
cannot be sent that way.

⚠️ With two-step login on (``kvmd.auth.totp.secret``), the six digits of the
code are appended to the password in ``X-KVMD-Passwd`` (kvmd takes the last six
characters as the code and the rest as the password). The code changes every 30
seconds, so a fixed password can never pass: the card takes the TOTP secret too
(the base32 text of the QR code) and works the code out for each request. The
code is the usual one (SHA-1, six digits, 30 seconds, one step either side
accepted), which is what ``pyotp.TOTP(secret)`` does by default; that part is
the library's default, not something written in kvmd.

⚠️ ``/api/atx`` on a PiKVM with no ATX board answers 200 with ``enabled: false``
and both LEDs ``false``. A host that is off and a PiKVM that cannot see the LED
look the same in the LED fields, so the card says "No ATX board" instead of
"Off". Even with the board, the power LED is only as good as the wiring: with
the LED cable not connected the host always reads "Off".

⚠️ ``/api/streamer`` has ``streamer: null`` while ustreamer is not running, and
``streamer.source.online: false`` when it runs but no signal comes from the
host (it is off, asleep, or the cable is out). Those are different sentences.
The resolution is the last one captured.

⚠️ ``/api/msd`` answers 200 with ``enabled: false`` and ``drive: null`` when the
mass storage is disabled; with it on but no image chosen, ``drive.image`` is
``null``; ``drive.connected`` is whether the host sees the drive right now.

⚠️ ``/api/info`` runs ustreamer twice (``--version`` and ``--features``) for the
``system`` part, so it is kept to one call per refresh and cached. Asking only
for the fields the card needs (``legacy=0&fields=...``) leaves out the extras
and the fan; if a PiKVM answers 400 to that, the plain call is made and the
temperature is read from its legacy place, ``hw.health``.

⚠️ A host that is off is grey, never red. Only a PiKVM that fails to answer is
red; amber is the PiKVM's own trouble (under-voltage or throttling now, or a CPU
over 80 degrees). ``health.temp.cpu`` is ``null`` where the sensor cannot be
read, and the card shows nothing for it instead of a zero.

⚠️ Every request is logged by kvmd as an authorization. A card refreshing every
30 seconds with four calls fills ``journalctl -u kvmd`` with sign-ins; a
separate read-only user does not change that.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import struct
import time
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
    human_bytes,
    measured,
)

HINT = "The address of the PiKVM as it opens in a browser, such as https://pikvm.local."
CREDENTIALS = "The user and password of the PiKVM's web login (admin by default). With two-step login on, also the TOTP secret."
WARM = 80.0
_USER = re.compile(r"^[a-z_]([a-z0-9@._-]*[a-z0-9_-])?$")
_PASSWORD = re.compile(r"^[\x20-\x7e]*\Z")


def totp(secret: str, now: float | None = None) -> str:
    """The six digits kvmd checks (RFC 6238 with the defaults of pyotp: SHA-1, 30 seconds)."""
    text = re.sub(r"[\s-]", "", secret).upper()
    try:
        key = base64.b32decode(text + "=" * (-len(text) % 8))
    except ValueError as failure:
        raise AdapterError("The TOTP secret is not base32 text.", code="bad_totp",
                           hint="The text next to the QR code of the two-step login, such as JBSWY3DPEHPK3PXP.") from failure
    if not key:
        raise AdapterError("The TOTP secret is empty.", code="bad_totp",
                           hint="The text next to the QR code of the two-step login, such as JBSWY3DPEHPK3PXP.")
    counter = int((time.time() if now is None else now) // 30)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = (struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
    return f"{number:06d}"


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _health(info: dict[str, Any]) -> dict[str, Any]:
    """``health`` with ``legacy=0``; ``hw.health`` in the legacy shape."""
    return _dict(info.get("health")) or _dict(_dict(info.get("hw")).get("health"))


def _power(atx: dict[str, Any] | None) -> tuple[str, str]:
    """The word for the host's power LED and the colour: ``(word, "on" | "off" | "none" | "unknown")``."""
    if atx is None:
        return "Unknown", "unknown"
    if not atx.get("enabled"):
        return "No ATX board", "none"
    return ("On", "on") if _dict(atx.get("leds")).get("power") else ("Off", "off")


def _video(streamer: dict[str, Any] | None) -> str:
    if streamer is None:
        return "Unknown"
    live = streamer.get("streamer")
    if not isinstance(live, dict):
        return "Streamer stopped"
    source = _dict(live.get("source"))
    if not source.get("online"):
        return "No signal"
    size = _dict(source.get("resolution"))
    width, height = _number(size.get("width")), _number(size.get("height"))
    return f"{int(width)}x{int(height)}" if width and height else "Captured"


def _drive(msd: dict[str, Any] | None) -> str:
    if msd is None:
        return "Unknown"
    if not msd.get("enabled"):
        return "Disabled"
    if not msd.get("online"):
        return "Offline"
    drive = _dict(msd.get("drive"))
    image = drive.get("image")
    if not isinstance(image, dict):
        return "No image selected"
    name = str(image.get("name") or "image")
    size = _number(image.get("size"))
    text = f"{name} ({human_bytes(size)})" if size else name
    return f"{text} · Connected" if drive.get("connected") else f"{text} · Not connected"


def summary(info: dict[str, Any], atx: dict[str, Any] | None, streamer: dict[str, Any] | None,
            msd: dict[str, Any] | None) -> WidgetData:
    health = _health(info)
    temperature = _number(_dict(health.get("temp")).get("cpu"))
    flags = _dict(_dict(health.get("throttling")).get("parsed_flags"))
    now = [name for name in ("undervoltage", "freq_capped", "throttled") if _dict(flags.get(name)).get("now")]
    word, light = _power(atx)
    trouble = bool(now) or (temperature is not None and temperature >= WARM)
    version = str(_dict(_dict(info.get("system")).get("kvmd")).get("version") or "")
    uptime = _number(_dict(info.get("uptime")).get("total"))
    secondary: list[dict[str, Any]] = []
    if atx is not None and atx.get("enabled"):
        secondary.append({"label": "Disk activity", "value": "Active" if _dict(atx.get("leds")).get("hdd") else "Idle"})
    secondary.append({"label": "Video", "value": _video(streamer)})
    secondary.append({"label": "Virtual drive", "value": _drive(msd)})
    if temperature is not None:
        secondary.append({"label": "Temperature", "value": round(temperature, 1), "unit": "°C", "metric": "temperature"})
    if now:
        secondary.append({"label": "Power supply", "value": "Under-voltage" if "undervoltage" in now else "Throttled"})
    if version:
        secondary.append({"label": "Version", "value": version})
    if uptime is not None:
        secondary.append({"label": "Uptime", "value": duration_short(uptime)})
    return WidgetData(
        status="warn" if trouble else "unknown" if light == "off" else "ok",
        primary={"label": "Host power", "value": word},
        secondary=secondary,
        metrics=measured({"temperature": temperature}),
        meta={"empty": "The PiKVM answers with nothing to show."},
    )


class PikvmAdapter(Adapter):
    kind = "pikvm"
    label = "PiKVM"
    category = "hosts"
    description = "A PiKVM: whether the host it controls is on, its video signal and virtual drive, and the PiKVM's own temperature and version."
    icon = "pikvm"
    beta = True
    docs_url = "https://docs.pikvm.org/api/"
    keywords = ("KVM over IP", "Raspberry Pi", "remote console")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="https://pikvm.local", help=HINT),
        Field("username", "Username", default="admin", required=True, help=CREDENTIALS),
        Field("password", "Password", type="password", secret=True, required=True),
        Field("totp_secret", "TOTP secret", type="password", secret=True,
              help="Only with two-step login on: the base32 text next to its QR code. HexDeck works out the six digits for every request."),
        Field("insecure", "Ignore TLS errors", type="bool", default=True,
              help="A PiKVM ships with a self-signed certificate."),
    )
    widgets = (
        WidgetType(kind="status", label="Status", description="The host's power LED, disk activity, video signal and resolution, the virtual drive and its image, and the PiKVM's temperature and version.",
                   renderer="value", default_size=(3, 2), refresh_seconds=30, metrics=("temperature",)),
    )

    def _headers(self, config: dict[str, Any]) -> dict[str, str]:
        user = str(config.get("username") or "").strip()
        password = str(config.get("password") or "")
        if not _USER.match(user):
            raise AdapterError("This is not a user name a PiKVM has.", code="bad_user",
                               hint="Lower-case letters, digits and @ . _ - only, such as admin.")
        if not _PASSWORD.match(password):
            raise AdapterError("A PiKVM takes only printable ASCII in a password.", code="bad_password", hint=CREDENTIALS)
        secret = str(config.get("totp_secret") or "").strip()
        if secret:
            password += totp(secret)
        return {"X-KVMD-User": user, "X-KVMD-Passwd": password, "Accept": "application/json"}

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, *, params: dict[str, str] | None = None,
                   cache: float = 10) -> dict[str, Any]:
        headers = self._headers(config)
        response = await ctx.request("GET", f"{base_url(config)}/api{path}", headers=headers, params=params,
                                     verify=not config.get("insecure"), cache_seconds=min(cache, 10) if cache else 0,
                                     auth_errors=False)
        if response.status_code in (401, 403):
            hint = ("Check the user and password of the PiKVM, and the TOTP secret if two-step login is on: "
                    "without it, the password alone never passes.")
            raise AuthFailed("The PiKVM refused the user or the password." if response.status_code == 403
                             else "The PiKVM asks for a user and password.", hint=hint, status=response.status_code)
        try:
            answer = response.json()
        except ValueError as failure:
            raise AdapterError("This did not answer like a PiKVM.", code="not_pikvm", hint=HINT) from failure
        if not isinstance(answer, dict) or "ok" not in answer:
            raise AdapterError("This did not answer like a PiKVM.", code="not_pikvm", hint=HINT)
        result = _dict(answer.get("result"))
        if response.status_code >= 400 or not answer.get("ok"):
            detail = str(result.get("error_msg") or result.get("error") or "")
            raise AdapterError(f"The PiKVM answered with HTTP {response.status_code}" + (f": {detail}" if detail else "."),
                               code="http_error", hint=HINT)
        return result

    async def _info(self, config: dict[str, Any], ctx: Context, cache: float = 10) -> dict[str, Any]:
        try:
            return await self._get(config, ctx, "/info", params={"legacy": "0", "fields": "health,meta,system,uptime"}, cache=cache)
        except AdapterError as failure:
            if failure.code != "http_error" or not failure.message.startswith("The PiKVM answered with HTTP 400"):
                raise
        return await self._get(config, ctx, "/info", cache=cache)

    async def _optional(self, config: dict[str, Any], ctx: Context, path: str) -> dict[str, Any] | None:
        """A part the card can do without: a PiKVM whose streamer or drive fails is still a PiKVM that answers."""
        try:
            return await self._get(config, ctx, path)
        except AuthFailed:
            raise
        except AdapterError as failure:
            if failure.code == "unreachable":
                raise
            return None

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        info = await self._info(config, ctx, cache=0)
        version = str(_dict(_dict(info.get("system")).get("kvmd")).get("version") or "")
        host = str(_dict(_dict(info.get("meta")).get("server")).get("host") or "")
        return "The PiKVM " + (f"{host} " if host else "") + "answers" + (f", running kvmd {version}." if version else ".")

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        info = await self._info(config, ctx)
        atx = await self._optional(config, ctx, "/atx")
        streamer = await self._optional(config, ctx, "/streamer")
        msd = await self._optional(config, ctx, "/msd")
        return summary(info, atx, streamer, msd)

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        info = {"system": {"kvmd": {"version": "4.250"}}, "uptime": {"total": 86_400 * 9 + 3_600},
                "health": {"temp": {"cpu": 48.0 + (tick % 6) * 0.7}, "throttling": {"parsed_flags": {}}}}
        atx = {"enabled": True, "leds": {"power": True, "hdd": tick % 3 == 0}}
        streamer = {"streamer": {"source": {"online": True, "resolution": {"width": 1920, "height": 1080}}}}
        msd = {"enabled": True, "online": True,
               "drive": {"connected": True, "image": {"name": "debian-13-netinst.iso", "size": 794_820_608}}}
        return summary(info, atx, streamer, msd)


ADAPTER = PikvmAdapter()
