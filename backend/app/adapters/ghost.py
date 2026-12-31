"""Ghost: posts and members of a publication, from its Admin API.

Read-only. ``GET /ghost/api/admin/posts/``, ``/members/`` and ``/newsletters/``
are asked with ``limit=1`` and ``fields=id`` and a ``filter``, and the number
comes from ``meta.pagination.total``, so no post and no member is ever
downloaded to be counted. The latest-posts card asks for four fields.

Written from Ghost's source at v6.85.2 (``ghost/core/server/auth/api-key/admin.ts``,
``web/api/middleware/api-version-compatibility/``, ``web/api/middleware/check-version-match.ts``,
``web/api/endpoints/admin/routes.js``, ``api/endpoints/posts.js``, ``members.js``,
``newsletters.js``, ``site.js``, ``api/endpoints/utils/api-filter-utils.ts``,
``data/schema/schema.ts``, ``auth/permissions/permissions-data.ts``) and from the
Admin API documentation at https://docs.ghost.org/admin-api. Not yet run against
an instance.

⚠️ Every request carries a token HexDeck signs itself. The Admin API key is
``id:secret``; the token is an HS256 JWT with the header ``kid`` = id, the
payload ``iat``, ``exp`` and ``aud`` = ``/admin/``, signed with the secret
**decoded from hex** (``Buffer.from(secret, 'hex')`` in ``admin.ts``), not with
the 64 characters as text. It goes as ``Authorization: Ghost <token>``. Ghost
checks the audience against ``/?admin/?$`` and ``maxAge: '5m'`` against ``iat``,
so a server clock more than a few minutes off from this one refuses a key that
is right ("Invalid token: jwt expired" or "maxAge exceeded").

⚠️ A wrong key never answers the same way twice, and all of them are 401 with
``{"errors": [{"message", "code", ...}]}``: ``UNKNOWN_ADMIN_API_KEY`` (the id
is not one Ghost has: the integration was deleted or its key regenerated, or
this is another site), ``INVALID_JWT`` ("Invalid token: invalid signature", the
secret is wrong), ``INVALID_API_KEY_TYPE`` (a Content API key, which is 26 hex
characters without a colon). A token that cannot be decoded at all is a 400,
``INVALID_JWT`` or ``MISSING_ADMIN_API_KID``; those are shown as a refusal too.

⚠️ The token is only valid for five minutes and is signed with ``iat`` rounded
down to the minute, so the same token (and so the same answer in HexDeck's
cache, which is keyed on the headers) serves a whole minute rather than
being different on every call.

⚠️ The address is the *admin* domain. Ghost can serve the site at
``example.com`` and the admin at ``admin.example.com``, and Ghost(Pro) uses
``*.ghost.io``. The API lives under ``/ghost/api/admin/`` of whatever address
Ghost's admin answers on; a copy of the address with ``/ghost`` or
``/ghost/api/admin`` on the end is accepted and trimmed.

⚠️ Posts are asked by ``filter=status:published`` and so on. Without a status in
the filter Ghost answers ``draft``, ``published``, ``scheduled`` and ``sent``
together (``postFilterTransforms``), and pages are never in the list
(``type:post``). ``sent`` is a post that was only e-mailed, and is not counted
as published here. A scheduled post's ``published_at`` is the time it is
scheduled for, in the future.

⚠️ Members have the status ``free``, ``paid``, ``comped`` or ``gift``. "Paid"
here is ``status:paid`` exactly; comped and gift members are in the total and
in neither of the other two numbers.

⚠️ The version header is not enforced. ``Accept-Version`` is only read by the
legacy ``/v4/admin/`` paths; ``X-Ghost-Version`` is checked by
``check-version-match.ts`` and answers a version mismatch error when it is
newer than the server. HexDeck sends neither, which takes whatever the server
runs.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import time
from datetime import UTC, datetime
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

HINT = "The address Ghost's admin answers on, such as https://blog.example.com (without /ghost)."
KEY_HINT = "An Admin API key is id:secret, from Settings, Integrations, Add custom integration in Ghost."
#: The API sits under this, whatever the address of the admin.
API = "/ghost/api/admin"
STATUS_WORDS = {"published": "Published", "scheduled": "Scheduled", "draft": "Draft", "sent": "Sent"}
STATUS_COLOURS = {"published": "ok", "scheduled": "ok", "sent": "ok", "draft": "unknown"}
#: Ghost's own words for a token it will not take, by the code it answers with.
TOKEN_CODES = {"INVALID_JWT", "MISSING_ADMIN_API_KID", "UNKNOWN_ADMIN_API_KEY", "INVALID_API_KEY_TYPE", "INVALID_AUTH_HEADER"}


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def parse_key(raw: Any) -> tuple[str, bytes]:
    """``id:secret`` to the key id and the secret's bytes, or a readable refusal."""
    text = str(raw or "").strip()
    key_id, _, secret = text.partition(":")
    if not text:
        raise AuthFailed("No Admin API key is set.", hint=KEY_HINT)
    if not key_id or not secret:
        raise AdapterError(
            "That is not an Admin API key.", code="bad_key",
            hint="It has two parts with a colon between them, id:secret. A Content API key (26 characters, no colon) "
                 "is a different key and does not work here.")
    try:
        return key_id, bytes.fromhex(secret)
    except ValueError as failure:
        raise AdapterError("The part of the key after the colon is not hexadecimal.", code="bad_key", hint=KEY_HINT) from failure


def make_token(key: Any, now: float | None = None) -> str:
    """The JWT Ghost's ``admin.ts`` checks: HS256, ``kid``, ``iat``, ``exp``, ``aud`` ``/admin/``.

    ``iat`` is the start of the current minute and ``exp`` four minutes after it
    (Ghost allows five), so one token serves the whole minute.
    """
    key_id, secret = parse_key(key)
    issued = int((time.time() if now is None else now) // 60 * 60)
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT", "kid": key_id}, separators=(",", ":")).encode())
    payload = _b64(json.dumps({"iat": issued, "exp": issued + 240, "aud": "/admin/"}, separators=(",", ":")).encode())
    signature = hmac.new(secret, f"{header}.{payload}".encode(), hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64(signature)}"


def _address(config: dict[str, Any]) -> str:
    url = base_url(config)
    for tail in (API, "/ghost"):
        if url.lower().endswith(tail):
            url = url[: -len(tail)]
    return url.rstrip("/")


def _error(response: Any) -> tuple[str, str]:
    """The message and the code of Ghost's first error, or empty."""
    try:
        first = (response.json().get("errors") or [{}])[0]
    except (ValueError, AttributeError, IndexError, TypeError):
        return "", ""
    if not isinstance(first, dict):
        return "", ""
    return str(first.get("message") or ""), str(first.get("code") or "")


def _until(moment: Any, now: float | None = None) -> str:
    """How long until a time, as ``in 5 h``, the way ``ago`` says how long since."""
    try:
        when = datetime.fromisoformat(str(moment).replace("Z", "+00:00"))
    except ValueError:
        return ""
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    seconds = (when.timestamp() - (time.time() if now is None else now))
    if seconds <= 0:
        return "now"
    if seconds < 3600:
        return f"in {int(seconds // 60)} min"
    if seconds < 86400:
        return f"in {int(seconds // 3600)} h"
    return f"in {int(seconds // 86400)} d"


def _total(answer: Any) -> int | None:
    meta = answer.get("meta") if isinstance(answer, dict) else None
    pagination = meta.get("pagination") if isinstance(meta, dict) else None
    total = pagination.get("total") if isinstance(pagination, dict) else None
    return total if isinstance(total, int) and not isinstance(total, bool) else None


class GhostAdapter(Adapter):
    kind = "ghost"
    label = "Ghost"
    category = "feeds"
    description = "A Ghost publication: posts published, drafted and scheduled, its members, and the latest posts."
    icon = "lucide:rss"
    beta = True
    docs_url = "https://docs.ghost.org/admin-api"
    keywords = ("blog", "publishing", "newsletter", "members", "CMS")
    fields = (
        Field("url", "URL", type="url", required=True, placeholder="https://blog.example.com", help=HINT),
        Field("api_key", "Admin API key", type="password", required=True, secret=True,
              help="From Settings, Integrations, Add custom integration: the Admin API key, id:secret. Not the Content API key."),
        Field("insecure", "Ignore TLS errors", type="bool", default=False),
    )
    widgets = (
        WidgetType(kind="overview", label="Overview", description="Posts published, drafts and scheduled, members in total, paid and free, and the newsletters.",
                   renderer="value", default_size=(3, 2), refresh_seconds=60, metrics=("members", "paid")),
        WidgetType(kind="posts", label="Latest posts", description="The posts last changed, with their status and when they were published or are scheduled.",
                   renderer="list", default_size=(3, 3), refresh_seconds=120,
                   options=(Field("limit", "Entries", type="number", default=8),
                            Field("status", "Show", type="select", default="all",
                                  options=(("all", "All posts"), ("published", "Published"), ("draft", "Drafts"), ("scheduled", "Scheduled"))))),
    )

    async def _get(self, config: dict[str, Any], ctx: Context, path: str, params: dict[str, Any] | None = None,
                   cache: float = 30, signed: bool = True) -> Any:
        headers = {"Accept": "application/json"}
        if signed:
            headers["Authorization"] = f"Ghost {make_token(config.get('api_key'))}"
        response = await ctx.request("GET", f"{_address(config)}{API}{path}/", headers=headers, params=params,
                                     verify=not config.get("insecure"), cache_seconds=cache, auth_errors=False)
        message, code = _error(response)
        if response.status_code in (401, 403) or (response.status_code == 400 and code in TOKEN_CODES):
            if code == "UNKNOWN_ADMIN_API_KEY":
                raise AuthFailed("Ghost does not know this key.", hint="The integration was deleted, its key regenerated, or the key is from another site.", status=response.status_code)
            if code == "INVALID_API_KEY_TYPE":
                raise AuthFailed("This is not an Admin API key.", hint="Use the Admin API key of the integration, not the Content API key.", status=response.status_code)
            if "expired" in message.lower() or "maxage" in message.lower():
                raise AuthFailed("Ghost says the token has expired.", hint="The clock of the Ghost server and the clock of HexDeck differ by minutes.", status=response.status_code)
            if "signature" in message.lower():
                raise AuthFailed("Ghost refused the key's secret.", hint=KEY_HINT, status=response.status_code)
            if response.status_code == 403:
                raise AuthFailed("Ghost refused the request.", hint="The key may not read posts, members and newsletters. Use a custom integration's Admin API key.", status=403)
            raise AuthFailed("Ghost refused the key.", hint=KEY_HINT, status=response.status_code)
        if response.status_code >= 400:
            raise AdapterError(f"Ghost answered with HTTP {response.status_code}" + (f": {message[:160]}" if message else "."),
                               code="http_error", hint=HINT)
        try:
            return response.json()
        except ValueError as failure:
            raise AdapterError("Ghost did not answer with JSON.", code="not_json", hint=HINT) from failure

    async def _count(self, config: dict[str, Any], ctx: Context, resource: str, filter_: str = "") -> int:
        params: dict[str, Any] = {"limit": 1, "fields": "id"}
        if filter_:
            params["filter"] = filter_
        total = _total(await self._get(config, ctx, f"/{resource}", params, cache=60))
        if total is None:
            raise AdapterError(f"Ghost's list of {resource} carried no total.", code="bad_answer", hint=HINT)
        return total

    async def test(self, config: dict[str, Any], ctx: Context) -> str:
        site = await self._get(config, ctx, "/site", cache=0, signed=False)
        info = site.get("site") if isinstance(site, dict) else None
        if not isinstance(info, dict) or "version" not in info:
            raise AdapterError("That does not look like Ghost.", code="not_ghost", hint=HINT)
        posts = await self._count(config, ctx, "posts", "status:published")
        return f"Ghost {info.get('version')} answers" + (f" for {info['title']}" if info.get("title") else "") + f"; {posts} posts published."

    async def fetch(self, widget_kind: str, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        if widget_kind == "posts":
            return await self._posts(config, options, ctx)
        counts = await asyncio.gather(
            self._count(config, ctx, "posts", "status:published"),
            self._count(config, ctx, "posts", "status:draft"),
            self._count(config, ctx, "posts", "status:scheduled"),
            self._count(config, ctx, "members"),
            self._count(config, ctx, "members", "status:paid"),
            self._count(config, ctx, "members", "status:free"),
            self._count(config, ctx, "newsletters", "status:active"),
        )
        return _overview(*counts)

    async def _posts(self, config: dict[str, Any], options: dict[str, Any], ctx: Context) -> WidgetData:
        try:
            limit = max(1, min(50, int(float(options.get("limit") or 8))))
        except (TypeError, ValueError):
            limit = 8
        params: dict[str, Any] = {"limit": limit, "order": "updated_at desc", "fields": "id,title,status,published_at,updated_at"}
        status = str(options.get("status") or "all")
        if status in ("published", "draft", "scheduled"):
            params["filter"] = f"status:{status}"
        answer = await self._get(config, ctx, "/posts", params, cache=30)
        posts = [one for one in (answer or {}).get("posts", []) if isinstance(one, dict)] if isinstance(answer, dict) else []
        return _posts(posts, _total(answer))

    def demo(self, widget_kind: str, options: dict[str, Any], tick: int) -> WidgetData:
        if widget_kind == "posts":
            now = datetime.now(UTC).timestamp()

            def when(offset: float) -> str:
                return datetime.fromtimestamp(now + offset, UTC).isoformat().replace("+00:00", "Z")

            return _posts([
                {"id": "1", "title": "Why we moved the blog to Ghost", "status": "published", "published_at": when(-7200), "updated_at": when(-3600)},
                {"id": "2", "title": "Notes from the homelab, part 4", "status": "draft", "published_at": None, "updated_at": when(-5400)},
                {"id": "3", "title": "The winter newsletter", "status": "scheduled", "published_at": when(86400 * 2), "updated_at": when(-86400)},
                {"id": "4", "title": "Backups you actually test", "status": "published", "published_at": when(-86400 * 6), "updated_at": when(-86400 * 5)},
            ], 4)
        return _overview(128, 6, 2, 1840 + tick, 212, 1610 + tick, 2)


ADAPTER = GhostAdapter()


def _overview(published: int, drafts: int, scheduled: int, members: int, paid: int, free: int, newsletters: int) -> WidgetData:
    return WidgetData(
        status="ok",
        primary={"label": "Published", "value": published},
        secondary=[
            {"label": "Drafts", "value": drafts},
            {"label": "Scheduled", "value": scheduled},
            {"label": "Members", "value": members, "metric": "members"},
            {"label": "Paid", "value": paid, "metric": "paid"},
            {"label": "Free", "value": free},
            {"label": "Newsletters", "value": newsletters},
        ],
        metrics=measured({"members": members, "paid": paid}),
    )


def _posts(posts: list[dict[str, Any]], total: int | None) -> WidgetData:
    rows = []
    for post in posts:
        state = str(post.get("status") or "")
        if state == "scheduled":
            subtitle = _until(post.get("published_at"))
        elif state in ("published", "sent"):
            since = ago(post.get("published_at"))
            subtitle = f"{since} ago" if since else ""
        else:
            since = ago(post.get("updated_at"))
            subtitle = f"edited {since} ago" if since else ""
        rows.append({
            "id": str(post.get("id") or post.get("title") or ""),
            "title": str(post.get("title") or "(untitled)"),
            "subtitle": subtitle,
            "value": STATUS_WORDS.get(state, state.capitalize()),
            "status": STATUS_COLOURS.get(state, "unknown"),
        })
    return WidgetData(status="ok" if rows else "unknown", items=rows,
                      secondary=[{"label": "Posts", "value": total}] if total is not None else [],
                      meta={"empty": "Ghost has no posts yet."})
