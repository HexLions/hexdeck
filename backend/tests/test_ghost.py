"""Ghost: the overview and the latest posts, from the Admin API.

``ghost_admin.json`` was written after the shapes in Ghost's source at v6.85.2:
a browse answer is ``{"<resource>": [...], "meta": {"pagination": {page, limit,
pages, total, next, prev}}}`` (``response.ts`` of the API contracts), the site
answer is ``{"site": {...}}`` (``admin/site.ts``), and an error is
``{"errors": [{"message", "code", ...}]}`` with the codes of ``auth/api-key/admin.ts``.
The hosts, ids and numbers are made up. Not yet run against an instance.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from pathlib import Path

import httpx
import pytest
import respx

from app.adapters import get_adapter
from app.adapters.base import AdapterError, AuthFailed, Context
from app.adapters.ghost import make_token

BASE = "https://ghost.local"
API = f"{BASE}/ghost/api/admin"
SECRET = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
KEY = f"6650a1b2c3d4e5f600000099:{SECRET}"
CONFIG = {"url": BASE, "api_key": KEY}
ANSWERS = json.loads((Path(__file__).parent / "fixtures" / "ghost_admin.json").read_text())


def _ctx() -> Context:
    return Context(httpx.AsyncClient(), integration_id=None, widget_id=1, cache={}, resolve_integration=None)


def _part(text: str) -> dict:
    return json.loads(base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)))


def _ghost() -> respx.Route:
    def answer(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        path = request.url.path
        if path.endswith("/site/"):
            return httpx.Response(200, json=ANSWERS["site"])
        if path.endswith("/newsletters/"):
            return httpx.Response(200, json=ANSWERS["newsletters"])
        if path.endswith("/members/"):
            return httpx.Response(200, json=ANSWERS[{"status:paid": "members_paid", "status:free": "members_free"}.get(params.get("filter", ""), "members")])
        if params.get("limit") == "1":
            return httpx.Response(200, json=ANSWERS[{"status:draft": "posts_draft", "status:scheduled": "posts_scheduled"}.get(params.get("filter", ""), "posts_published")])
        return httpx.Response(200, json=ANSWERS["latest"])

    return respx.get(url__startswith=API).mock(side_effect=answer)


def test_the_token_is_what_ghost_checks() -> None:
    token = make_token(KEY, now=1_700_000_030)
    header, payload, signature = token.split(".")
    assert _part(header) == {"alg": "HS256", "typ": "JWT", "kid": "6650a1b2c3d4e5f600000099"}
    claims = _part(payload)
    assert claims == {"iat": 1_699_999_980, "exp": 1_699_999_980 + 240, "aud": "/admin/"}
    expected = hmac.new(bytes.fromhex(SECRET), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(signature + "=") == expected, "signed with the secret decoded from hex"
    assert make_token(KEY, now=1_700_000_031) == token, "one token for the whole minute"


@pytest.mark.parametrize("key", ["", "nocolon", "id:", "id:not-hex"])
def test_a_key_that_is_not_an_admin_key_is_refused_before_any_call(key: str) -> None:
    with pytest.raises((AdapterError, AuthFailed)):
        make_token(key)


@respx.mock
async def test_the_overview_counts_with_limit_one_and_signs_every_call() -> None:
    route = _ghost()
    data = await get_adapter("ghost").fetch("overview", CONFIG, {}, _ctx())
    assert data.primary == {"label": "Published", "value": 128}
    chips = {chip["label"]: chip["value"] for chip in data.secondary}
    assert chips == {"Drafts": 6, "Scheduled": 2, "Members": 1840, "Paid": 212, "Free": 1610, "Newsletters": 2}
    assert data.metrics == {"members": 1840.0, "paid": 212.0}
    assert len(route.calls) == 7
    for call in route.calls:
        assert call.request.headers["authorization"].startswith("Ghost ")
        assert SECRET not in str(call.request.url)
        assert call.request.url.params["limit"] == "1" and call.request.url.params["fields"] == "id"
    filters = sorted(call.request.url.params.get("filter", "") for call in route.calls)
    assert filters == ["", "status:active", "status:draft", "status:free", "status:paid", "status:published", "status:scheduled"]


@respx.mock
async def test_the_latest_posts_say_when_they_were_published_or_are_scheduled() -> None:
    route = _ghost()
    data = await get_adapter("ghost").fetch("posts", CONFIG, {"limit": 5, "status": "all"}, _ctx())
    params = route.calls.last.request.url.params
    assert params["limit"] == "5" and params["order"] == "updated_at desc"
    assert params["fields"] == "id,title,status,published_at,updated_at"
    assert "filter" not in params
    rows = {row["title"]: row for row in data.items}
    assert rows["Why we moved the blog to Ghost"]["value"] == "Published"
    assert rows["Why we moved the blog to Ghost"]["subtitle"].endswith(" ago")
    assert rows["Notes from the homelab, part 4"]["value"] == "Draft" and rows["Notes from the homelab, part 4"]["status"] == "unknown"
    assert rows["Notes from the homelab, part 4"]["subtitle"].startswith("edited ")
    assert rows["The winter newsletter"]["value"] == "Scheduled"
    assert data.secondary == [{"label": "Posts", "value": 134}]


@respx.mock
async def test_the_posts_card_can_be_narrowed_to_one_status() -> None:
    route = _ghost()
    await get_adapter("ghost").fetch("posts", CONFIG, {"status": "scheduled"}, _ctx())
    assert route.calls.last.request.url.params["filter"] == "status:scheduled"


@respx.mock
async def test_an_address_with_ghost_on_the_end_is_trimmed() -> None:
    route = _ghost()
    await get_adapter("ghost").fetch("posts", {**CONFIG, "url": f"{BASE}/ghost/"}, {}, _ctx())
    assert str(route.calls.last.request.url).startswith(f"{API}/posts/")


@respx.mock
async def test_ghost_refusing_the_key_says_why() -> None:
    respx.get(f"{API}/posts/").mock(return_value=httpx.Response(401, json=ANSWERS["unknown_key"]))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("ghost").fetch("posts", CONFIG, {}, _ctx())
    assert caught.value.message == "Ghost does not know this key."
    respx.get(f"{API}/posts/").mock(return_value=httpx.Response(401, json=ANSWERS["bad_signature"]))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("ghost").fetch("posts", CONFIG, {}, _ctx())
    assert caught.value.message == "Ghost refused the key's secret."
    respx.get(f"{API}/posts/").mock(return_value=httpx.Response(403, text="nope"))
    with pytest.raises(AuthFailed) as caught:
        await get_adapter("ghost").fetch("posts", CONFIG, {}, _ctx())
    assert caught.value.status == 403


@respx.mock
async def test_another_service_is_refused() -> None:
    respx.get(f"{API}/site/").mock(return_value=httpx.Response(200, text="<html>hello</html>"))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("ghost").test(CONFIG, _ctx())
    assert caught.value.code == "not_json"
    respx.get(f"{API}/site/").mock(return_value=httpx.Response(200, json={"hello": 1}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("ghost").test(CONFIG, _ctx())
    assert caught.value.code == "not_ghost"
    respx.get(f"{API}/site/").mock(return_value=httpx.Response(404, json={"errors": [{"message": "Resource not found", "code": None}]}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("ghost").test(CONFIG, _ctx())
    assert caught.value.message == "Ghost answered with HTTP 404: Resource not found"


@respx.mock
async def test_an_answer_without_a_total_is_refused() -> None:
    respx.get(url__startswith=API).mock(return_value=httpx.Response(200, json={"posts": []}))
    with pytest.raises(AdapterError) as caught:
        await get_adapter("ghost").fetch("overview", CONFIG, {}, _ctx())
    assert caught.value.code == "bad_answer"


@respx.mock
async def test_the_connection_test_names_the_site_and_checks_the_key() -> None:
    route = _ghost()
    assert await get_adapter("ghost").test(CONFIG, _ctx()) == "Ghost 6.85 answers for Homelab Notes; 128 posts published."
    assert "authorization" not in route.calls[0].request.headers, "the public site call carries no key"
    assert route.calls[1].request.headers["authorization"].startswith("Ghost ")


@pytest.mark.parametrize("kind", ["overview", "posts"])
def test_every_card_has_a_demo(kind: str) -> None:
    data = get_adapter("ghost").demo(kind, {}, 3)
    assert data.items or data.primary
