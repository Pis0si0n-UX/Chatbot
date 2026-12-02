import pytest
from fastapi.testclient import TestClient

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
