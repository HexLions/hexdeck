"""Vault and OpenBao: the overview and the secret engines.

``vault_server.json`` was written after the shapes in OpenBao v2.7.3's source
(``internal/http/sys_health.go``, ``internal/vault/logical_system.go``:
``HealthResponse``, ``CoreSealStatusResponse``, ``LeaderResponse``,
``handleMountTable`` and ``mountInfo``) and Vault's ``/sys/health`` API
documentation, with made-up hosts. Not measured against a running server.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context

BASE = "http://vault.local:8200"
TOKEN = "hvs.CAESIJxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
CONFIG = {"url": BASE}
WITH_TOKEN = {"url": BASE, "token": TOKEN}
ANSWERS = json.loads((Path(__file__).parent / "fixtures" / "vault_server.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _vault(health: str = "health_active", seal: str = "seal_status", leader: str = "leader_active", code: int = 200) -> None:
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(code, json=ANSWERS[health]))
    respx.get(f"{BASE}/v1/sys/seal-status").mock(return_value=httpx.Response(200, json=ANSWERS[seal]))
    respx.get(f"{BASE}/v1/sys/leader").mock(return_value=httpx.Response(200, json=ANSWERS[leader]))


def _chips(data) -> dict:
    return {chip["label"]: chip["value"] for chip in data.secondary}


@respx.mock
async def test_the_overview_of_an_active_node_is_green_and_asks_for_200_everywhere() -> None:
    _vault()
    data = await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "ok"
    assert data.primary == {"label": "Status", "value": "Unsealed"}
    assert _chips(data) == {"Mode": "Active", "Leader": "192.168.1.20:8200", "Version": "2.7.3", "Cluster": "vault-cluster-3f2a9c1d",
                            "Seal": "shamir", "Storage": "raft"}
    asked = next(call.request for call in respx.calls if call.request.url.path == "/v1/sys/health")
    assert asked.url.params["sealedcode"] == "200" and asked.url.params["uninitcode"] == "200" and asked.url.params["standbyok"] == "true"
    assert all("x-vault-token" not in call.request.headers for call in respx.calls), "no token goes to the open endpoints"


@respx.mock
async def test_a_sealed_server_is_red_with_its_unseal_progress_and_the_leader_is_not_asked() -> None:
    _vault(health="health_sealed", seal="seal_status_sealed")
    data = await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "bad"
    assert data.primary["value"] == "Sealed"
    assert data.meta["notice"] == "Vault is sealed."
    assert _chips(data) == {"Unseal progress": "2/3", "Version": "2.7.3", "Seal": "shamir", "Storage": "raft"}
    assert not any(call.request.url.path == "/v1/sys/leader" for call in respx.calls), "it answers 500 while sealed"


@respx.mock
async def test_a_server_that_is_not_initialised_is_red() -> None:
    _vault(health="health_uninitialized")
    data = await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "bad"
    assert data.primary["value"] == "Not initialised"
    assert data.meta["notice"] == "Vault is not initialised."


@respx.mock
async def test_the_default_status_codes_of_health_are_read_too() -> None:
    """A proxy that drops the query, or a server that ignores it, still gets the state from the body."""
    _vault(health="health_sealed", seal="seal_status_sealed", code=503)
    assert (await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())).status == "bad"
    _vault(health="health_standby", leader="leader_standby", code=429)
    data = await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "ok" and _chips(data)["Mode"] == "Standby"
    _vault(health="health_uninitialized", code=501)
    assert (await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())).primary["value"] == "Not initialised"


@respx.mock
async def test_a_standby_with_no_active_node_is_amber() -> None:
    _vault(health="health_standby", leader="leader_none")
    data = await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "warn"
    assert _chips(data)["Leader"] == "None"
    assert data.meta["notice"] == "No node of this cluster is active."


@respx.mock
async def test_a_server_without_high_availability_has_no_leader_chip_and_is_green() -> None:
    _vault(leader="leader_no_ha")
    data = await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "ok"
    assert "Leader" not in _chips(data)


@respx.mock
async def test_a_failing_leader_or_seal_status_does_not_take_the_overview_down() -> None:
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(200, json=ANSWERS["health_active"]))
    respx.get(f"{BASE}/v1/sys/seal-status").mock(return_value=httpx.Response(500, json={"errors": ["boom"]}))
    respx.get(f"{BASE}/v1/sys/leader").mock(return_value=httpx.Response(500, json={"errors": ["Vault is sealed"]}))
    data = await get_adapter("vault").fetch("overview", CONFIG, {}, _ctx())
    assert data.status == "ok"
    assert _chips(data) == {"Mode": "Active", "Version": "2.7.3", "Cluster": "vault-cluster-3f2a9c1d"}


@respx.mock
async def test_the_engines_list_the_made_mounts_first_with_their_type_and_send_the_token() -> None:
    respx.get(f"{BASE}/v1/sys/mounts").mock(return_value=httpx.Response(200, json=ANSWERS["mounts"]))
    data = await get_adapter("vault").fetch("engines", WITH_TOKEN, {}, _ctx())
    assert respx.calls.last.request.headers["x-vault-token"] == TOKEN
    assert TOKEN not in str(respx.calls.last.request.url)
    assert [row["title"] for row in data.items] == ["legacy", "pki", "secret", "cubbyhole", "identity", "sys"]
    rows = {row["title"]: row for row in data.items}
    assert (rows["secret"]["value"], rows["secret"]["subtitle"]) == ("kv v2", "Application secrets")
    assert rows["legacy"]["value"] == "kv v1"
    assert rows["pki"]["subtitle"] == "Internal certificate authority"
    assert rows["sys"]["value"] == "system"
    assert data.secondary == [{"label": "Mounts", "value": 6}]


@respx.mock
async def test_the_engines_are_read_from_the_top_level_when_there_is_no_data_key() -> None:
    respx.get(f"{BASE}/v1/sys/mounts").mock(return_value=httpx.Response(200, json={**ANSWERS["mounts"]["data"], "request_id": "x", "data": None}))
    data = await get_adapter("vault").fetch("engines", WITH_TOKEN, {}, _ctx())
    assert len(data.items) == 6


@respx.mock
async def test_the_engines_without_a_token_say_what_they_need_and_ask_nothing() -> None:
    data = await get_adapter("vault").fetch("engines", CONFIG, {}, _ctx())
    assert data.status == "unknown" and data.items == []
    assert "token" in data.meta["empty"]
    assert not respx.calls


@respx.mock
async def test_a_refused_token_names_the_policy() -> None:
    respx.get(f"{BASE}/v1/sys/mounts").mock(return_value=httpx.Response(403, json={"errors": ["permission denied"]}))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("vault").fetch("engines", WITH_TOKEN, {}, _ctx())
    assert "sys/mounts" in caught.value.hint
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(200, json=ANSWERS["health_active"]))
    with pytest.raises(AuthFailed):
        await get_adapter("vault").test(WITH_TOKEN, _ctx())


@respx.mock
async def test_a_sealed_server_is_not_a_bad_token() -> None:
    respx.get(f"{BASE}/v1/sys/mounts").mock(return_value=httpx.Response(503, json={"errors": ["Vault is sealed"]}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("vault").fetch("engines", WITH_TOKEN, {}, _ctx())
    assert caught.value.code == "sealed"


@respx.mock
async def test_another_service_is_refused() -> None:
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(200, text="<html>hello</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("vault").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(200, json={"status": "ok"}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("vault").test(CONFIG, _ctx())
    assert caught.value.code == "not_vault"
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(500, json={"errors": ["storage failure"]}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("vault").test(CONFIG, _ctx())
    assert caught.value.message == "Vault answered with HTTP 500: storage failure"
    assert caught.value.code == "http_error"


@respx.mock
async def test_the_connection_test_says_what_it_found() -> None:
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(200, json=ANSWERS["health_active"]))
    assert await get_adapter("vault").test(CONFIG, _ctx()) == "Vault 2.7.3 answers and is unsealed."
    respx.get(f"{BASE}/v1/sys/mounts").mock(return_value=httpx.Response(200, json=ANSWERS["mounts"]))
    assert await get_adapter("vault").test(WITH_TOKEN, _ctx()) == "Vault 2.7.3 answers and is unsealed; the token reads 6 mounts."
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(503, json=ANSWERS["health_sealed"]))
    assert await get_adapter("vault").test(WITH_TOKEN, _ctx()) == "Vault 2.7.3 answers, but is sealed."
    respx.get(f"{BASE}/v1/sys/health").mock(return_value=httpx.Response(501, json=ANSWERS["health_uninitialized"]))
    assert await get_adapter("vault").test(CONFIG, _ctx()) == "Vault 2.7.3 answers, but is not initialised."


@pytest.mark.parametrize("kind", ["overview", "engines"])
@pytest.mark.parametrize("tick", [0, 5])
def test_every_card_has_a_demo(kind: str, tick: int) -> None:
    data = get_adapter("vault").demo(kind, {}, tick)
    assert data.items or data.primary


def test_the_demo_shows_a_sealed_server_once_in_a_while() -> None:
    assert get_adapter("vault").demo("overview", {}, 5).status == "bad"
    assert get_adapter("vault").demo("overview", {}, 0).status == "ok"
