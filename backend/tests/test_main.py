import asyncio
import re

import pytest
from fastapi.testclient import TestClient
from starlette.types import Message, Scope

from app.main import create_app, parse_cors_origins


def make_client(
    monkeypatch: pytest.MonkeyPatch, cors_origins: str | None
) -> TestClient:
    if cors_origins is None:
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
    else:
        monkeypatch.setenv("CORS_ORIGINS", cors_origins)
    return TestClient(create_app())


def test_health_returns_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    response = make_client(monkeypatch, None).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_listed_origin_gets_cors_header(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch, "http://a.test,http://b.test")

    response = client.get("/health", headers={"Origin": "http://b.test"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://b.test"


def test_unlisted_origin_gets_no_cors_header(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch, "http://a.test")

    response = client.get("/health", headers={"Origin": "http://evil.example"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("cors_origins", [None, "", " , ,"])
def test_no_origin_allowed_when_cors_origins_unset_or_empty(
    monkeypatch: pytest.MonkeyPatch, cors_origins: str | None
) -> None:
    client = make_client(monkeypatch, cors_origins)

    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_parse_cors_origins_trims_and_drops_empty_entries() -> None:
    assert parse_cors_origins(" http://a.test , ,http://b.test ") == [
        "http://a.test",
        "http://b.test",
    ]
    assert parse_cors_origins("") == []


def test_origin_with_trailing_slash_gets_cors_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = make_client(monkeypatch, "http://localhost:3000/")

    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_parse_cors_origins_drops_one_trailing_slash() -> None:
    assert parse_cors_origins(" http://a.test/ , https://b.test:8443/") == [
        "http://a.test",
        "https://b.test:8443",
    ]


@pytest.mark.parametrize(
    "origin",
    [
        "http://[::1]:3000",
        "http://127.0.0.1:8000",
        "https://a.test",
        "HTTP://LOCALHOST:3000",
    ],
)
def test_parse_cors_origins_keeps_valid_origins_as_written(origin: str) -> None:
    assert parse_cors_origins(origin) == [origin]


@pytest.mark.parametrize(
    "entry",
    [
        "localhost:3000",
        "http://localhost:3000/api",
        "http://localhost:3000//",
        "https://a.test?x=1",
        "http://a.test?",
        "http://a.test#frag",
        "http://a.test#",
        "http://user@a.test",
        "http://a b",
        "*",
        "null",
        "ftp://a.test",
        "http://",
        "http://localhost:",
        "http://localhost:0",
        "http://localhost:abc",
        "http://localhost:99999",
        "http://[::1",
    ],
)
def test_invalid_origin_entry_fails_app_creation(
    monkeypatch: pytest.MonkeyPatch, entry: str
) -> None:
    with pytest.raises(ValueError, match=re.escape(f"CORS_ORIGINS entry '{entry}'")):
        make_client(monkeypatch, entry)


def test_invalid_origin_error_names_entry_and_expected_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValueError) as excinfo:
        make_client(monkeypatch, "http://a.test, localhost:3000 ,http://b.test")

    assert "'localhost:3000'" in str(excinfo.value)
    assert "scheme://host[:port]" in str(excinfo.value)


def test_head_health_returns_ok_without_body(monkeypatch: pytest.MonkeyPatch) -> None:
    response = make_client(monkeypatch, None).head("/health")

    assert response.status_code == 200
    assert response.content == b""


def test_head_health_headers_match_get(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch, None)

    get_response = client.get("/health")
    head_response = client.head("/health")

    assert head_response.headers["content-type"] == get_response.headers["content-type"]
    assert (
        head_response.headers["content-length"]
        == get_response.headers["content-length"]
    )


def test_head_health_listed_origin_gets_cors_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = make_client(monkeypatch, "http://a.test,http://b.test")

    response = client.head("/health", headers={"Origin": "http://b.test"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://b.test"


def test_head_health_unlisted_origin_gets_no_cors_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = make_client(monkeypatch, "http://a.test")

    response = client.head("/health", headers={"Origin": "http://evil.example"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_head_health_app_sends_empty_body(monkeypatch: pytest.MonkeyPatch) -> None:
    # TestClient drops HEAD response bodies itself, so call the ASGI app directly.
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    app = create_app()
    messages: list[Message] = []

    async def receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: Message) -> None:
        messages.append(message)

    scope: Scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "HEAD",
        "scheme": "http",
        "path": "/health",
        "raw_path": b"/health",
        "root_path": "",
        "query_string": b"",
        "headers": [(b"host", b"testserver")],
        "client": ("127.0.0.1", 1),
        "server": ("testserver", 80),
    }

    asyncio.run(app(scope, receive, send))

    assert messages[0]["type"] == "http.response.start"
    assert messages[0]["status"] == 200
    bodies = [m.get("body", b"") for m in messages if m["type"] == "http.response.body"]
    assert bodies == [b""]
