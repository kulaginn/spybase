"""Интеграционные тесты API (Саргсян Л.). Нужны fastapi и httpx: pip install -r requirements-dev.txt"""

import importlib

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPYBASE_DB", str(tmp_path / "api.db"))
    from spybase import api, collector

    api = importlib.reload(api)
    collector.collect(api.con, collector.load_json("data/demo_ads.json"))
    return TestClient(api.app)


def test_search_ok(client):
    r = client.get("/api/ads", params={"country": "AR", "limit": 5})
    assert r.status_code == 200 and r.json()["total"] > 0


def test_search_validation_error(client):
    r = client.get("/api/ads", params={"country": "US"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "E-102"


def test_card_404(client):
    r = client.get("/api/ads/999999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "E-404"


def test_favorites_flow(client):
    ad_id = client.get("/api/ads", params={"limit": 1}).json()["items"][0]["id"]
    h = {"X-User": "demo_user"}
    assert client.post(f"/api/favorites/{ad_id}", headers=h).json()["added"] is True
    assert client.post(f"/api/favorites/{ad_id}", headers=h).json()["added"] is False
    assert len(client.get("/api/favorites", headers=h).json()) == 1
    assert client.get("/api/favorites").status_code == 401
