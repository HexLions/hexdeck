"""PiKVM: the status card from kvmd's API.

The fixtures ``pikvm_*.json`` are written after the shapes in kvmd v4.250:
``/api/info`` from ``kvmd/apps/kvmd/info/{system,health,meta,uptime}.py``,
``/api/atx`` from ``kvmd/plugins/atx/gpio.py`` and ``disabled.py``, ``/api/msd``
from ``kvmd/plugins/msd/otg/__init__.py`` and ``disabled.py``, and
``/api/streamer`` from ``kvmd/apps/kvmd/streamer/__init__.py`` with the
``source`` part of ustreamer's ``/state``. Every answer is wrapped in
``{"ok": ..., "result": ...}`` (``kvmd/htserver.py``). The 401 and 403 follow
``kvmd/apps/kvmd/api/auth.py``. Nothing here was run against a real PiKVM.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context
from app.adapters.pikvm import totp

BASE = "https://pikvm.local"
CONFIG = {"url": BASE, "username": "admin", "password": "made-up", "insecure": True}
FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / f"pikvm_{name}.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _serve(**changes: dict | httpx.Response) -> dict[str, respx.Route]:
    answers: dict = {name: _load(name) for name in ("info", "atx", "streamer", "msd")}
    answers.update(changes)
    routes = {}
    for name, answer in answers.items():
        reply = answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)
        routes[name] = respx.get(f"{BASE}/api/{name}").mock(return_value=reply)
    return routes


def _rows(data) -> dict:
    return {row["label"]: row["value"] for row in data.secondary}


@respx.mock
async def test_the_status_card_shows_power_video_drive_and_health() -> None:
    routes = _serve()
    data = await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())
    request = routes["info"].calls.last.request
    assert request.headers["x-kvmd-user"] == "admin" and request.headers["x-kvmd-passwd"] == "made-up"
    assert "made-up" not in str(request.url)
    assert request.url.params["legacy"] == "0"
    assert data.status == "ok"
    assert data.primary == {"label": "Host power", "value": "On"}
    rows = _rows(data)
    assert rows["Disk activity"] == "Idle"
    assert rows["Video"] == "1920x1080"
    assert rows["Virtual drive"] == "debian-13-netinst.iso (758.0 MB) · Connected"
    assert rows["Temperature"] == 52.1
    assert rows["Version"] == "4.250"
    assert rows["Uptime"] == "9d 1h"
    assert data.metrics == {"temperature": 52.1}


@respx.mock
async def test_a_host_that_is_off_is_grey_not_red() -> None:
    atx = _load("atx")
    atx["result"]["leds"] = {"hdd": False, "power": False}
    streamer = _load("streamer")
    streamer["result"]["streamer"]["source"]["online"] = False
    _serve(atx=atx, streamer=streamer)
    data = await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())
    assert data.status == "unknown"
    assert data.primary["value"] == "Off"
    assert _rows(data)["Video"] == "No signal"


@respx.mock
async def test_a_pikvm_without_atx_or_drive_says_so() -> None:
    atx = {"ok": True, "result": {"enabled": False, "busy": False, "acts": {"power": False, "reset": False},
                                  "leds": {"power": False, "hdd": False}}}
    msd = {"ok": True, "result": {"enabled": False, "online": False, "busy": False, "storage": None, "drive": None}}
    streamer = {"ok": True, "result": {"streamer": None, "snapshot": {"saved": None}}}
    _serve(atx=atx, msd=msd, streamer=streamer)
    data = await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())
    assert data.status == "ok"
    assert data.primary["value"] == "No ATX board"
    rows = _rows(data)
    assert "Disk activity" not in rows
    assert rows["Video"] == "Streamer stopped"
    assert rows["Virtual drive"] == "Disabled"


@respx.mock
async def test_no_image_and_an_image_not_connected() -> None:
    msd = _load("msd")
    msd["result"]["drive"] = {"connected": False, "cdrom": False, "rw": False, "image": None}
    _serve(msd=msd)
    assert _rows(await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx()))["Virtual drive"] == "No image selected"
    msd["result"]["drive"]["image"] = {"name": "tools.img", "size": 0}
    respx.get(f"{BASE}/api/msd").mock(return_value=httpx.Response(200, json=msd))
    assert _rows(await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx()))["Virtual drive"] == "tools.img · Not connected"


@respx.mock
async def test_undervoltage_or_heat_is_amber() -> None:
    info = _load("info")
    info["result"]["health"]["throttling"]["parsed_flags"]["undervoltage"]["now"] = True
    _serve(info=info)
    data = await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())
    assert data.status == "warn" and _rows(data)["Power supply"] == "Under-voltage"
    info = _load("info")
    info["result"]["health"]["temp"]["cpu"] = 83.0
    respx.get(f"{BASE}/api/info").mock(return_value=httpx.Response(200, json=info))
    assert (await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())).status == "warn"


@respx.mock
async def test_an_unreadable_temperature_is_left_out() -> None:
    info = _load("info")
    info["result"]["health"]["temp"]["cpu"] = None
    info["result"]["health"]["throttling"] = None
    _serve(info=info)
    data = await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())
    assert "Temperature" not in _rows(data) and data.metrics == {}


@respx.mock
async def test_an_old_kvmd_that_refuses_the_fields_is_asked_the_plain_way() -> None:
    legacy = {"ok": True, "result": {"hw": {"health": _load("info")["result"]["health"]},
                                     "system": _load("info")["result"]["system"]}}

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.params:
            return httpx.Response(400, json={"ok": False, "result": {"error": "ValidatorError", "error_msg": "Invalid fields"}})
        return httpx.Response(200, json=legacy)

    respx.get(f"{BASE}/api/info").mock(side_effect=answer)
    _serve_without_info()
    data = await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())
    assert _rows(data)["Temperature"] == 52.1 and _rows(data)["Version"] == "4.250"


def _serve_without_info() -> None:
    for name in ("atx", "streamer", "msd"):
        respx.get(f"{BASE}/api/{name}").mock(return_value=httpx.Response(200, json=_load(name)))


@respx.mock
async def test_a_failing_streamer_does_not_take_the_card_down() -> None:
    _serve(streamer=httpx.Response(503, json={"ok": False, "result": {"error": "UnavailableError", "error_msg": "Service Unavailable"}}))
    data = await get_adapter("pikvm").fetch("status", CONFIG, {}, _ctx())
    assert _rows(data)["Video"] == "Unknown" and data.primary["value"] == "On"


@respx.mock
async def test_wrong_credentials_are_a_refusal() -> None:
    respx.get(f"{BASE}/api/info").mock(return_value=httpx.Response(403, json={"ok": False, "result": {"error": "ForbiddenError", "error_msg": "Forbidden"}}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("pikvm").test(CONFIG, _ctx())
    assert caught.value.status == 403 and "refused" in caught.value.message
    respx.get(f"{BASE}/api/info").mock(return_value=httpx.Response(401, json={"ok": False, "result": {"error": "UnauthorizedError"}}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("pikvm").test(CONFIG, _ctx())
    assert caught.value.status == 401 and "asks for" in caught.value.message


@respx.mock
async def test_a_page_that_is_not_a_pikvm_and_a_server_error() -> None:
    respx.get(f"{BASE}/api/info").mock(return_value=httpx.Response(200, text="<html>Welcome to nginx!</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("pikvm").test(CONFIG, _ctx())
    assert caught.value.code == "not_pikvm"
    respx.get(f"{BASE}/api/info").mock(return_value=httpx.Response(500, json={"ok": False, "result": {"error": "Boom", "error_msg": "broke"}}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("pikvm").test(CONFIG, _ctx())
    assert caught.value.code == "http_error" and "broke" in caught.value.message


async def test_a_password_or_user_kvmd_would_refuse_never_leaves() -> None:
    for bad in ({"username": "Admin"}, {"password": "pässword"}):
        with pytest.raises(AdapterError) as caught:
            await get_adapter("pikvm").fetch("status", {**CONFIG, **bad}, {}, _ctx())
        assert caught.value.code in ("bad_user", "bad_password")


def test_totp_matches_the_rfc_6238_vector() -> None:
    # RFC 6238, appendix B, SHA-1: the secret "12345678901234567890" at T = 59 s is 94287082 (eight digits).
    assert totp("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", now=59) == "287082"


@respx.mock
async def test_with_two_step_login_the_code_is_appended_to_the_password() -> None:
    routes = _serve()
    config = {**CONFIG, "totp_secret": "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"}
    await get_adapter("pikvm").fetch("status", config, {}, _ctx())
    sent = routes["info"].calls.last.request.headers["x-kvmd-passwd"]
    assert sent.startswith("made-up") and len(sent) == len("made-up") + 6 and sent[-6:].isdigit()
    with pytest.raises(AdapterError) as caught:
        await get_adapter("pikvm").fetch("status", {**CONFIG, "totp_secret": "not base32 !"}, {}, _ctx())
    assert caught.value.code == "bad_totp"


@respx.mock
async def test_the_connection_test_names_the_host_and_the_version() -> None:
    _serve()
    assert await get_adapter("pikvm").test(CONFIG, _ctx()) == "The PiKVM pikvm.local answers, running kvmd 4.250."


def test_the_card_has_a_demo() -> None:
    data = get_adapter("pikvm").demo("status", {}, 3)
    assert data.primary["value"] == "On" and data.secondary


def test_an_empty_totp_secret_is_refused_not_turned_into_a_wrong_code() -> None:
    from app.adapters.base import AdapterError
    from app.adapters.pikvm import totp

    with pytest.raises(AdapterError):
        totp(" - ")
