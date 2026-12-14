import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def test_home_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "AeroDSL" in response.text or "leaflet" in response.text.lower()


def test_resolve_endpoint_returns_airport(client):
    response = client.get("/resolve/SIN")
    assert response.status_code == 200
    assert response.json()["iata"] == "SIN"


def test_search_endpoint_limits_results(client):
    response = client.get("/search", params={"q": "singapore"})
    assert response.status_code == 200
    assert 1 <= len(response.json()) <= 5


def test_generate_builds_compressed_command(client):
    response = client.post(
        "/generate",
        data={"date": "2026-12-12", "origin": "kuala lumpur", "destination": "changi"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["compressed"] == "AN12DECKULSIN"
    assert body["origin"]["iata"] == "KUL"
    assert body["destination"]["iata"] == "SIN"


def test_generate_rejects_bad_date_and_unknown_airport(client):
    bad_date = client.post(
        "/generate", data={"date": "tomorrow-ish", "origin": "kuala lumpur", "destination": "changi"}
    )
    assert bad_date.status_code == 400

    unknown = client.post(
        "/generate", data={"date": "2026-12-12", "origin": "no such place xyz", "destination": "changi"}
    )
    assert unknown.status_code == 400


def test_parse_route_returns_page_for_valid_and_invalid_commands(client):
    # The page validates tokens live in the browser; the /parse route just re-renders it.
    assert client.post("/parse", data={"command": "AN12DECKULSIN"}).status_code == 200
    assert client.post("/parse", data={"command": "XX12DECKULSIN"}).status_code == 200
