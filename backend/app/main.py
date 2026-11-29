"""The application: routers, background services and the built frontend."""

from __future__ import annotations

import asyncio
import logging
import os
import secrets
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

import anyio.to_thread
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from . import __version__
from .adapters import all_adapters
from .adapters.base import close_relaxed_client
from .config import LEGACY_NAMES_ADOPTED, get_settings
from .db import db_session, get_engine
from .deps import DbSession
from .migrations import migrate
from .routers import (
    appearance,
    apps,
    assets,
    auth,
    avatars,
    backups,
    boards,
    brand,
    channels,
    chronicle,
    diagnosis,
    discovery,
    icons,
    imports,
    integrations,
    inventory,
    logs,
    mail,
    maintenance,
    metrics,
    music,
    nexcrate,
    notices,
    oidc,
    plex,
    projects,
    push,
    search,
    setup,
    stream,
    system,
    templates,
    tokens,
    users,
    widgets,
)
from .routers import journal as journal_router
from .security import prune_sessions
from .services import backup, history, journal, maintenance_plans, provisioning, report, retention
from .services import channels as channel_service
from .services import icons as icon_service
from .services import oidc as oidc_service
from .services import projects as project_service
from .services.apps import RememberRequest
from .services.channels import webpush as webpush_service
from .services.collector import collector
from .services.hass_ws import hass_listener
from .services.health import health as health_service
from .services.logs import log_tailer
from .services.loop import set_main_loop

logger = logging.getLogger("hexdeck")


def _housekeeping_once() -> None:
    with db_session() as db:
        history.condense(db)
        journal.enforce_expiry(db)
        retention.prune_old_records(db)
        sessions_gone = prune_sessions(db)
        due = project_service.announce_due(db, date.today())
    if sessions_gone:
        logger.info("Swept %d session(s) that had run out.", sessions_gone)
    if due:
        logger.info("Announced %d maintenance item(s) that are due.", due)
    log_tailer.prune()
    try:
        backup.write_one_if_due()
    except Exception:  # noqa: BLE001 - a snapshot that fails must not stop the housekeeping
        logger.exception("The scheduled snapshot could not be written.")


async def _alert_schedule() -> None:
    """Quiet hours ending and daily summaries, checked every minute."""
    from .services import alert_schedule

    while True:
        await asyncio.sleep(60)
        try:
            await alert_schedule.tick()
        except Exception:  # noqa: BLE001
            logger.exception("Sending the scheduled notifications failed.")


async def _housekeeping() -> None:
    """Condense history, prune logs and end a deep log level every few minutes."""
    while True:
        await asyncio.sleep(300)
        try:
            # ⚠️ In a thread, not here. Condensing walks three tables and used
            # to do it on the event loop, so every five minutes the server went
            # quiet for as long as it took.
            await asyncio.to_thread(_housekeeping_once)
        except Exception:  # noqa: BLE001
            logger.exception("Housekeeping failed.")


def _rescue_and_exit() -> None:
    """Print a one-time sign-in link and stop, without starting the server.

    ⚠️ The only way back into an installation used to be a mail, and without a
    mail server the sign-in page did not even offer the link: an installation
    whose last administrator lost their password was finished. Reachable only
    by whoever can start the container, which is the same person who could edit
    the database by hand, so it hands out nothing that was not already theirs.
    """
    journal.setup()
    get_engine()
    migrate()
    from .services import password_reset
    from .services.public_url import public_url

    try:
        link = password_reset.rescue_link(public_url() or "http://localhost:8000")
    except RuntimeError as why:
        # ⚠️ Not a traceback. Whoever runs this is already locked out of
        # something, and a stack of import frames is not an answer.
        print("", flush=True)
        print(f"No rescue link: {why}", flush=True)
        print("", flush=True)
        raise SystemExit(1) from None
    # ⚠️ Written to standard output, not to the log. A sign-in link in a log
    # file is a sign-in link in every backup of that log file.
    print("", flush=True)
    print(f"Sign in once with this link, good for {password_reset.RESCUE_MINUTES} minutes:", flush=True)
    print(f"    {link}", flush=True)
    print("", flush=True)
    raise SystemExit(0)


if os.environ.get("HEXDECK_RESCUE", "") not in ("", "0", "false"):
    _rescue_and_exit()


#: Values printed in an example that people copy as they are.
_EXAMPLE_SECRETS = {"generate-one-and-keep-it", "change-me", "changeme", "secret"}


def _refuse_example_secret() -> None:
    """Stop when HEXDECK_SECRET_KEY is a placeholder or blank.

    ⚠️ Every session, kiosk and sign-in cookie is signed with a key derived
    from it, and one such cookie is handed to anybody who opens a sign-in
    provider's start page. With the README's example value a stranger could
    sign their own admin session. A short value is only warned about: it may
    be what an existing installation runs on.
    """
    secret = get_settings().secret_key
    if not secret:
        return
    if not secret.strip() or secret.strip().lower() in _EXAMPLE_SECRETS:
        raise SystemExit(
            "HEXDECK_SECRET_KEY is an example value or blank. Set a random one "
            "(openssl rand -base64 48), or leave it unset to have one generated."
        )
    if len(secret) < 32:
        logger.warning("HEXDECK_SECRET_KEY has fewer than 32 characters; a longer random one is safer (openssl rand -base64 48).")


def _rewrap_previous_secret() -> None:
    """Move every stored secret to a changed HEXDECK_SECRET_KEY (crypto.rewrap_previous)."""
    from .crypto import rewrap_previous

    counts = rewrap_previous(get_engine())
    if counts is None:
        return
    logger.warning(
        "HEXDECK_SECRET_KEY_PREVIOUS is set: %d stored secret(s) moved to the new key now. "
        "Remove the variable; it is not needed again.",
        counts["rewritten"],
    )
    if counts["unreadable"]:
        logger.error(
            "%d stored secret(s) open with neither HEXDECK_SECRET_KEY nor HEXDECK_SECRET_KEY_PREVIOUS "
            "and were left as they are; enter those again.",
            counts["unreadable"],
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ⚠️ Not ``basicConfig``. That wrote to standard output and nowhere else,
    # so the question "what happened at four in the morning" had no answer on
    # a machine whose container log had rotated away.
    journal.setup()
    _refuse_example_secret()
    set_main_loop(asyncio.get_running_loop())
    # Synchronous routes run here, and each one holds a database connection
    # while it does. Keeping the number below the pool means a request waits
    # for a thread, where waiting is normal, instead of waiting for a
    # connection, where it ends in a 500 after thirty seconds.
    anyio.to_thread.current_default_thread_limiter().total_tokens = get_settings().request_threads
    get_engine()
    migrate()
    # ⚠️ Every adapter module is imported here, before the first request, not
    # by whichever request asks first. With over two hundred of them that took
    # seconds, and the first start of a fresh installation paid for all of it
    # in the press on Finish.
    all_adapters()
    _rewrap_previous_secret()
    with db_session() as db:
        system.load_demo_flag(db)
        journal.apply_stored(db)
    provisioning.load_all()
    await collector.start()
    await health_service.start()
    await hass_listener.start()
    housekeeping = asyncio.create_task(_housekeeping(), name="housekeeping")
    scheduled = asyncio.create_task(_alert_schedule(), name="alert-schedule")
    provisioning_task = asyncio.create_task(provisioning.watch(), name="provisioning")
    rounds = asyncio.create_task(report.rounds(), name="rounds")
    plan_rounds = asyncio.create_task(maintenance_plans.rounds(), name="maintenance-plans")
    logger.info("HexDeck %s ready.", __version__)
    if LEGACY_NAMES_ADOPTED:
        logger.warning(
            "Read %d setting(s) under the old NEXDECK_ prefix: %s. They still work; rename them to HEXDECK_.",
            len(LEGACY_NAMES_ADOPTED), ", ".join(LEGACY_NAMES_ADOPTED),
        )
    try:
        yield
    finally:
        housekeeping.cancel()
        scheduled.cancel()
        rounds.cancel()
        plan_rounds.cancel()
        provisioning_task.cancel()
        await hass_listener.stop()
        await health_service.stop()
        await log_tailer.stop()
        await collector.stop()
        await close_relaxed_client()
        await icon_service.close_client()
        await channel_service.close_client()
        await webpush_service.close_client()
        await oidc_service.close_client()
        await system.close_client()
        set_main_loop(None)


app = FastAPI(
    title="HexDeck",
    version=__version__,
    description="The live homelab dashboard of the nexapps family.",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

_cors = [o.strip() for o in get_settings().cors_origins.split(",") if o.strip()]
if "*" in _cors:
    # ⚠️ Refusing to start is the friendly answer here. Starlette does not
    # send a literal "*" when credentials are allowed: it echoes back whatever
    # Origin asked, and sets Access-Control-Allow-Credentials with it. The
    # preflight then also waves through X-Nexdeck-Request, which is the header
    # that stops another site from acting as the signed-in user. So the one
    # value that looks like "let anyone read the public parts" is in fact
    # "let any site the operator visits do anything as them". Measured on
    # 07.09.2026 against a running instance.
    raise RuntimeError(
        "HEXDECK_CORS_ORIGINS='*' cannot be combined with signing in, because it would let any "
        "site act as the signed-in user. Name the origins instead, comma separated.",
    )
if _cors:
    app.add_middleware(CORSMiddleware, allow_origins=_cors, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# ⚠️ The compose file this project ships puts uvicorn straight in front of the
# browser, with no proxy to compress anything. So the first load was 713 kB
# where it is 222 kB compressed, over whatever line the operator has. 700 is
# past the point where compressing costs more than it saves for a small answer.
app.add_middleware(GZipMiddleware, minimum_size=700)

for module in (system, setup, auth, users, avatars, backups, boards, widgets, music, integrations, apps, maintenance, chronicle, inventory, diagnosis, stream, nexcrate, notices, channels, push, tokens, icons, assets, discovery, logs, journal_router, mail, oidc, plex, projects, search, appearance, brand, templates, imports, metrics):
    app.include_router(module.router)


#: What an ordinary request body may weigh. Comfortably above the largest
#: upload the interface offers (a 12 MB background) and far below anything
#: that hurts.
MAX_BODY = 16 * 1024 * 1024
#: The one address that legitimately receives a large file, and its ceiling.
BIG_BODY_PATH = "/api/v1/backups/restore"
MAX_BIG_BODY = 512 * 1024 * 1024


def body_limit(path: str) -> int:
    return MAX_BIG_BODY if path.rstrip("/").endswith(BIG_BODY_PATH) else MAX_BODY


@app.middleware("http")
async def refuse_a_body_nobody_asked_for(request: Request, call_next):  # noqa: ANN001
    """Weigh the body before anything reads it.

    ⚠️ FastAPI reads the form before it resolves the dependencies, so the
    ceiling inside a handler is checked after the file has already been
    written. A 30 GB multipart part sent to ``POST /auth/me/avatar`` landed in
    the temp directory in full, and only then came the 401: no account needed,
    no limit anywhere, the disk beside the database. The comment on the limit
    in ``backups.py`` claimed the opposite in so many words.

    This is the cheap half, and it covers the ordinary case: a browser and
    every HTTP client sends ``Content-Length``. A body without one is refused
    by the handlers instead, which read in blocks and count as they go.
    """
    declared = request.headers.get("content-length")
    if declared and declared.isdigit():
        allowed = body_limit(request.url.path)
        if int(declared) > allowed:
            return JSONResponse(
                {"detail": {"code": "too_large", "message": f"The body is larger than {allowed // (1024 * 1024)} MB."}},
                status_code=413,
            )
    return await call_next(request)


@app.middleware("http")
async def request_number(request: Request, call_next):  # noqa: ANN001
    """Give every call a short number, so its lines belong together.

    ⚠️ A dozen background tasks write into the same file at the same time. A
    line without this is a line nobody can place: you can see that something
    failed and not what it was part of.
    """
    token = journal.bind_request(secrets.token_hex(3))
    try:
        return await call_next(request)
    finally:
        journal.unbind_request(token)


@app.middleware("http")
async def security_headers(request: Request, call_next):  # noqa: ANN001
    response: Response = await call_next(request)
    # Never let a browser guess the type of anything this server sends. It is
    # the one header that matters as much for an uploaded file as for a page.
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    if request.url.path.startswith("/api/"):
        # ⚠️ The API used to get no policy at all, on the grounds that JSON
        # needs none. Two addresses under it do not answer with JSON: the icon
        # proxy hands out SVG it fetched from a public collection, and the
        # image proxy passes through whatever content type the service sent.
        # SVG is a document that can run script, and it would have run in
        # HexDeck's own origin. A route that needs something looser sets its
        # own header; this is only the floor.
        response.headers.setdefault(
            "Content-Security-Policy",
            "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:",
        )
        response.headers.setdefault("Referrer-Policy", "same-origin")
    else:
        # ⚠️ The page a kiosk link opens carries the token in its address, and
        # with same-origin every script, style and picture of that first load
        # went out with the whole address as its Referer, into the access log
        # of every proxy in front of HexDeck. The page takes the token out of
        # the address once it is in; until then nothing passes it on.
        referrer = "no-referrer" if request.url.path.startswith("/k/") else "same-origin"
        response.headers.setdefault("Referrer-Policy", referrer)
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        # The app talks only to its own origin; icons and uploads are proxied.
        # Images may come from anywhere (media art from Plex or Jellyfin on
        # the LAN), and the iframe widget embeds any page by design. Live video
        # plays from a blob: MediaSource, so media-src must allow blob:.
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob: https: http:; media-src 'self' blob:; font-src 'self' data:; connect-src 'self'; "
            "frame-src *; worker-src 'self'; manifest-src 'self'; base-uri 'self'; form-action 'self'; "
            "frame-ancestors 'self'",
        )
    return response


# Outermost, and last added for that reason: an app tile asks where its
# browser is (services/apps.py).
app.add_middleware(RememberRequest)


@app.exception_handler(404)
async def not_found(request: Request, exc: Exception) -> Response:
    if request.url.path.startswith("/api/"):
        # ⚠️ A route that answers 404 says why: there is no such user, no such
        # board, no such account to give the board to. All of it was thrown
        # away here and replaced by "There is no such address.", so the browser
        # showed the same sentence for a missing board and for a mistyped URL,
        # and the reason existed only in the source. Only the 404 that Starlette
        # raises for a path nothing matched has no detail of its own.
        if isinstance(exc, HTTPException) and isinstance(exc.detail, dict):
            return JSONResponse({"detail": exc.detail}, status_code=404)
        return JSONResponse({"code": "not_found", "message": "There is no such address."}, status_code=404)
    return _index()


# ---------------------------------------------------------------------------
# The built frontend
# ---------------------------------------------------------------------------


def _static_dir() -> Path | None:
    configured = get_settings().static_dir
    if configured and configured.is_dir():
        return configured
    fallback = Path(__file__).resolve().parent / "static"
    return fallback if fallback.is_dir() else None


def _index() -> Response:
    directory = _static_dir()
    if directory is None or not (directory / "index.html").exists():
        return JSONResponse({"code": "no_frontend", "message": "The frontend is not built. Run the Vite dev server or build it."}, status_code=503)
    return FileResponse(directory / "index.html", headers={"Cache-Control": "no-cache"})


class HashedFiles(StaticFiles):
    """Built files whose name carries a hash of their content, so a name never means two things.

    ⚠️ With no word about caching a browser guesses from the age of the file,
    and right after an update that age is minutes: it asks again on every
    visit, and every answer compresses 430 kB of JavaScript once more. The
    service worker hides this, and a browser grants one only to https and to
    localhost, which is not how a dashboard on a home network is opened.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code < 400:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


_static = _static_dir()
if _static is not None and (_static / "assets").is_dir():
    app.mount("/assets", HashedFiles(directory=_static / "assets"), name="assets")


@app.get("/manifest.webmanifest", include_in_schema=False)
def app_manifest(db: DbSession) -> Response:
    """The manifest the build wrote, carrying the installation's own name and icons.

    An installed app takes its name and icon from here, so a logo set under
    Appearance would otherwise stop at the browser tab.
    """
    import json

    from .services import brand as brand_service

    directory = _static_dir()
    built = directory / "manifest.webmanifest" if directory is not None else None
    if built is None or not built.is_file():
        return JSONResponse({"code": "not_found", "message": "There is no such address."}, status_code=404)
    body = brand_service.manifest(db, json.loads(built.read_text(encoding="utf-8")))
    return Response(json.dumps(body), media_type="application/manifest+json", headers={"Cache-Control": "no-cache"})


#: Files without a hash in their name that a browser asks the server about again before each use: the service worker,
#: its registration and everything at the top of ``frontend/public`` (the mark and the icons). ``no-cache`` does not mean
#: "do not keep", it means "ask first"; an unchanged file comes back as 304.
#:
#: ⚠️ The icons belong here: without a header the browser guesses how long it may keep them, and after a new mark
#: Chrome installed the web app with the old icon from its own storage. test_static_fresh.py checks that every file
#: at the top of public/ is listed.
FRESH = frozenset(
    {
        "sw.js",
        "registerSW.js",
        "icon.svg",
        "icon-192.png",
        "icon-512.png",
        "icon-maskable-512.png",
        "apple-touch-icon.png",
    }
)
_ASK_FIRST = {"Cache-Control": "no-cache"}


@app.get("/{path:path}", include_in_schema=False)
async def spa(path: str) -> Response:
    """Every non-API address is the single-page app.

    ⚠️ Except an API address. This route matches everything, so a mistyped or
    withdrawn ``/api/`` address answered 200 with the whole dashboard page: a
    client asking for JSON got HTML and a success, and the 404 handler never
    saw it. POST already answered 405, so the two methods disagreed about
    whether the address exists.
    """
    if path.startswith("api/"):
        return JSONResponse({"code": "not_found", "message": "There is no such address."}, status_code=404)
    directory = _static_dir()
    if directory is not None and path and not path.startswith("api/"):
        candidate = (directory / path).resolve()
        if candidate.is_file() and str(candidate).startswith(str(directory.resolve())):
            return FileResponse(candidate, headers=_ASK_FIRST if path in FRESH else None)
    return _index()
