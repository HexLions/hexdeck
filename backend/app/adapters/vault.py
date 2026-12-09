"""Vault and OpenBao: whether the server is unsealed, and which secret engines it has mounted.

Both speak the same HTTP API under ``/v1``. Read-only: ``/v1/sys/health``,
``/v1/sys/seal-status`` and ``/v1/sys/leader``, none of which needs a token,
and ``/v1/sys/mounts``, which does (``X-Vault-Token``).

Written from OpenBao's source at v2.7.3 (``internal/http/sys_health.go``,
``internal/http/sys_seal.go``, ``internal/http/sys_leader.go``,
``internal/vault/logical_system.go``, ``internal/http/handler.go``) and
HashiCorp Vault's ``/sys/health`` API documentation (1.20). Not yet run
against an instance.

⚠️ ``/sys/health`` answers with its **status code** carrying the state: 200
active, 429 standby, 501 not initialised, 503 sealed, and in Vault also 472
(DR secondary), 473 (performance standby), 474 (standby that cannot reach the
active node) and 530 (removed from the cluster). The body is the same JSON in
every case. The card asks for 200 in all of them (``standbyok``,
``sealedcode``, ``uninitcode`` and the rest, which a server that does not know
one ignores) and reads the body, and it still accepts those codes if a proxy
or an older server answers with them. OpenBao has no 472, 473, 474 or 530.

⚠️ ``cluster_name`` and ``cluster_id`` are left out of the answer while the
server is sealed. The card shows what it has and nothing for the rest.

⚠️ ``/sys/leader`` answers **500** while the server is sealed (it needs the
unsealed core), so it is not asked then. It answers ``ha_enabled: false`` and
nothing else on a server without high availability (a file or in-memory
store); only then is there no leader to show. On a standby with no active node
it answers an empty ``leader_address``, and the card is amber.

⚠️ ``/sys/mounts`` needs a token whose policy reads it:
``path "sys/mounts" { capabilities = ["read"] }``. A token Vault does not know
and a token that may not read it both answer 403 ``permission denied``, so
the two cannot be told apart and the message says both. The token is only sent
to this one path. The mounts sit under ``data`` and, for old clients, again at
the top level of the answer; each key ends in ``/`` and each value has a
``type``. A ``kv`` mount tells its version in ``options.version``.

⚠️ A sealed server answers a token request with 503 ``Vault is sealed``;
that is said as such, not as a bad token.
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
)

HINT = "The address of Vault or OpenBao, usually port 8200."
POLICY = 'A token whose policy may read the mount list: path "sys/mounts" { capabilities = ["read"] }.'
#: Ask for 200 whatever the state is; the state is in the body. A server that
#: does not know one of these ignores it.
HEALTH_PARAMS = {
    "standbyok": "true", "perfstandbyok": "true",
    "sealedcode": "200", "uninitcode": "200", "standbycode": "200", "activecode": "200",
    "drsecondarycode": "200", "haunhealthycode": "200", "performancestandbycode": "200", "removedcode": "200",
}
#: What /sys/health says when it is not asked to say 200.
HEALTH_CODES = (200, 429, 472, 473, 474, 501, 503, 530)
#: The mounts every server has; shown after the ones somebody made.
BUILT_IN = ("system", "identity", "cubbyhole")


def _errors(response: Any, size: int = 160) -> str:
    """The first message of a Vault error body, ``{"errors": ["..."]}``, or the start of the text."""
    try:
        listed = response.json().get("errors") or []
        text = str(listed[0]) if listed else ""
    except (ValueError, AttributeError, IndexError):
        text = ""
    text = text or " ".join(str(response.text or "").split())
    return text if len(text) <= size else text[: size - 1] + "…"


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


class VaultAdapter(Adapter):
    kind = "vault"
    label = "Vault"
    category = "network"
    description = "HashiCorp Vault or OpenBao: whether it is initialised and unsealed, which node is active, and the secret engines mounted."
    icon = "vault"
    beta = True
    docs_url = "https://developer.hashicorp.com/vault/api-docs/system/health"
    keywords = ("OpenBao", "HashiCorp", "secrets")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="http://vault:8200", help=HINT),
        Field("token", "Token", type="password", secret=True,
              help='Optional. Only the secret engines card needs it, with a policy that reads "sys/mounts". The overview works without.'),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="Whether the server is unsealed and initialised, whether this node is active or standby, its version, cluster and leader.",
                   renderer="value", default_size=(3, 2), refresh_seconds=30),
        WidgetType(kind="engines", label="Secret engines", description="Every mounted secret engine with its type; needs a token that may read the mount list.",
                   renderer="list", default_size=(3, 3), refresh_seconds=300),
    )

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, *, token: bool = False,
                   params: dict[str, str] | None = None, cache: float = 10) -> tuple[int, Any]:
        headers = {"Accept": "application/json"}
        if token and config.get("token"):
            headers["X-Vault-Token"] = str(config["token"]).strip()
        response = await ctx.request("GET", f"{base_url(config)}/v1{path}", headers=headers, params=params, verify=not config.get("insecure"),
                                     cache_seconds=cache, auth_errors=False)
        code = response.status_code
        if token and code in (401, 403):
            raise AuthFailed("Vault refused the token: it is not one the server knows, or its policy may not read the mount list.", hint=POLICY)
        if code == 503 and token:
            raise AdapterError("Vault is sealed.", code="sealed", hint="Unseal it first.")
        if code >= 400 and not (path == "/sys/health" and code in HEALTH_CODES):
            detail = _errors(response)
            raise AdapterError(f"Vault answered with HTTP {code}" + (f": {detail}" if detail else "."), code="http_error", hint=HINT)
        try:
            return code, response.json()
        except ValueError as failure:
            raise AdapterError("Vault did not answer with JSON.", code="not_json", hint=HINT) from failure

    async def _health(self, config: dict[str, Any], ctx: Context, cache: float = 10) -> dict[str, Any]:
        _, health = await self._get(config, ctx, "/sys/health", params=HEALTH_PARAMS, cache=cache)
        if not isinstance(health, dict) or "sealed" not in health or "initialized" not in health:
            raise AdapterError("This does not look like Vault or OpenBao.", code="not_vault", hint=HINT)
        return health

    async def _mounts(self, config: dict[str, Any], ctx: Context, cache: float = 60) -> dict[str, dict[str, Any]]:
        _, answer = await self._get(config, ctx, "/sys/mounts", token=True, cache=cache)
        data = answer.get("data") if isinstance(answer, dict) and isinstance(answer.get("data"), dict) else answer
        if not isinstance(data, dict):
            raise AdapterError("Vault did not answer with a list of mounts.", code="not_json", hint=HINT)
        return {str(path): mount for path, mount in data.items() if isinstance(mount, dict) and "type" in mount}

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        health = await self._health(config, ctx, cache=0)
        what = f"Vault {health.get('version')}" if health.get("version") else "Vault"
        if not health["initialized"]:
            return f"{what} answers, but is not initialised."
        if health["sealed"]:
            return f"{what} answers, but is sealed."
        if config.get("token"):
            mounts = await self._mounts(config, ctx, cache=0)
            return f"{what} answers and is unsealed; the token reads {len(mounts)} mounts."
        return f"{what} answers and is unsealed."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        if widget_kind == "engines":
            if not config.get("token"):
                return _engines(None)
            return _engines(await self._mounts(config, ctx))
        health = await self._health(config, ctx)
        seal: dict[str, Any] = {}
        leader: dict[str, Any] = {}
        if health["initialized"]:
            seal = await self._optional(config, ctx, "/sys/seal-status")
            if not health["sealed"]:
                leader = await self._optional(config, ctx, "/sys/leader")
        return _overview(health, seal, leader)

    async def _optional(self, config: dict[str, Any], ctx: Context, path: str) -> dict[str, Any]:
        """A second look that adds detail; without it the overview still stands on /sys/health."""
        try:
            _, answer = await self._get(config, ctx, path)
        except AdapterError:
            return {}
        return answer if isinstance(answer, dict) else {}

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        if widget_kind == "engines":
            return _engines({
                "secret/": {"type": "kv", "description": "Application secrets", "options": {"version": "2"}},
                "database/": {"type": "database", "description": "Dynamic credentials for the databases", "options": None},
                "pki/": {"type": "pki", "description": "Internal certificate authority", "options": None},
                "transit/": {"type": "transit", "description": "", "options": None},
                "cubbyhole/": {"type": "cubbyhole", "description": "per-token private secret storage", "options": None},
                "identity/": {"type": "identity", "description": "identity store", "options": None},
                "sys/": {"type": "system", "description": "system endpoints used for control, policy and debugging", "options": None},
            })
        sealed = tick % 6 == 5
        health = {"initialized": True, "sealed": sealed, "standby": False, "version": "2.4.1", "replication_dr_mode": "disabled",
                  **({} if sealed else {"cluster_name": "vault-cluster-3f2a9c1d"})}
        seal = {"type": "shamir", "storage_type": "raft", "t": 3, "n": 5, "progress": 1 if sealed else 0}
        leader = {} if sealed else {"ha_enabled": True, "is_self": True, "leader_address": "http://192.168.1.20:8200"}
        return _overview(health, seal, leader)


ADAPTER = VaultAdapter()


def _host(address: str) -> str:
    """``http://192.168.1.20:8200`` as ``192.168.1.20:8200``; the scheme says nothing the card needs."""
    return address.split("://", 1)[-1].rstrip("/")


def _overview(health: dict[str, Any], seal: dict[str, Any], leader: dict[str, Any]) -> WidgetData:
    """Sealed or not, initialised or not, and what kind of node this is. Red for the first two."""
    if not health.get("initialized"):
        return WidgetData(status="bad", primary={"label": "Status", "value": "Not initialised"},
                          secondary=[{"label": "Version", "value": str(health["version"])}] if health.get("version") else [],
                          meta={"notice": "Vault is not initialised."})
    sealed = bool(health.get("sealed"))
    standby = bool(health.get("standby"))
    if health.get("removed_from_cluster"):
        mode = "Removed from the cluster"
    elif health.get("replication_dr_mode") == "secondary":
        mode = "DR secondary"
    elif health.get("performance_standby"):
        mode = "Performance standby"
    else:
        mode = "Standby" if standby else "Active"
    address = str(leader.get("leader_address") or "")
    ha_enabled = bool(leader.get("ha_enabled"))
    unhealthy = health.get("ha_connection_healthy") is False
    headless = ha_enabled and standby and not address and not unhealthy

    secondary: list[dict[str, Any]] = []
    if sealed:
        t, progress = _int(seal.get("t")), _int(seal.get("progress"))
        if t and progress:
            secondary.append({"label": "Unseal progress", "value": f"{progress}/{t}"})
    else:
        secondary.append({"label": "Mode", "value": mode})
        if address:
            secondary.append({"label": "Leader", "value": _host(address)})
        elif headless:
            secondary.append({"label": "Leader", "value": "None"})
    if health.get("version"):
        secondary.append({"label": "Version", "value": str(health["version"])})
    if health.get("cluster_name"):
        secondary.append({"label": "Cluster", "value": str(health["cluster_name"])})
    if seal.get("type"):
        secondary.append({"label": "Seal", "value": str(seal["type"])})
    if seal.get("storage_type"):
        secondary.append({"label": "Storage", "value": str(seal["storage_type"])})

    notice = ""
    status = "ok"
    if sealed:
        status, notice = "bad", "Vault is sealed."
    elif health.get("removed_from_cluster"):
        status, notice = "bad", "This node was removed from the cluster."
    elif unhealthy:
        status, notice = "warn", "This standby cannot reach the active node."
    elif headless:
        status, notice = "warn", "No node of this cluster is active."
    return WidgetData(status=status, primary={"label": "Status", "value": "Sealed" if sealed else "Unsealed"},
                      secondary=secondary, meta={"notice": notice})


def _engines(mounts: dict[str, dict[str, Any]] | None) -> WidgetData:
    """The mounts, those somebody made first, each with its type (``kv v2`` for a versioned kv)."""
    if mounts is None:
        return WidgetData(status="unknown", items=[], meta={"empty": "This card needs a token that may read the mount list. Add one to the connection."})
    rows = []
    for path, mount in mounts.items():
        kind = str(mount.get("type") or "")
        version = (mount.get("options") or {}).get("version") if isinstance(mount.get("options"), dict) else None
        rows.append({
            "id": path,
            "title": path.rstrip("/") or "/",
            "subtitle": " ".join(str(mount.get("description") or "").split()),
            "value": f"{kind} v{version}" if kind == "kv" and version else kind,
            "status": "unknown",
        })
    rows.sort(key=lambda row: (row["value"] in BUILT_IN or row["title"] == "sys", row["title"].lower()))
    return WidgetData(status="ok" if rows else "unknown", items=rows, secondary=[{"label": "Mounts", "value": len(rows)}],
                      meta={"empty": "Vault has no secret engine mounted."})
