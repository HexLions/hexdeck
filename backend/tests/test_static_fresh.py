"""The mark and the icons are asked for again before use.

⚠️ Without a cache header a browser guesses how long it may keep a file. After a new mark, Chrome installed the web
app with the old icon from its own storage, even after uninstalling it (seen by nexdeck on a sister app).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
PUBLIC = FRONTEND / "public"


def _built(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    from app import main

    built = tmp_path / "static"
    built.mkdir()
    (built / "index.html").write_text("<!doctype html><title>HexDeck</title>", encoding="utf-8")
    for name in ("icon-192.png", "icon.svg", "sw.js", "robots.txt"):
        (built / name).write_bytes(b"made up")
    monkeypatch.setattr(main, "_static_dir", lambda: built)
    return built


def test_the_mark_and_the_icons_are_asked_for_again(client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _built(tmp_path, monkeypatch)
    for address in ("/icon-192.png", "/icon.svg", "/sw.js"):
        answer = client.get(address)
        assert answer.status_code == 200, address
        assert answer.content == b"made up", address
        assert answer.headers["cache-control"] == "no-cache", address


def test_other_files_keep_what_they_had(client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only the listed files: the header is no blanket over everything the build writes."""
    _built(tmp_path, monkeypatch)
    answer = client.get("/robots.txt")
    assert answer.status_code == 200
    assert "cache-control" not in answer.headers


def test_every_file_at_the_top_of_public_is_asked_for_again() -> None:
    from app.main import FRESH

    files = {path.name for path in PUBLIC.iterdir() if path.is_file()}
    assert files, "public/ has no files"
    assert files <= FRESH, sorted(files - FRESH)
