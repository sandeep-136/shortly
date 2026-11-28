import pytest
from fastapi.testclient import TestClient

from app import db, main

H = {"X-Owner": "owner-token-aaaa"}
H2 = {"X-Owner": "owner-token-bbbb"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "t.db"))
    db.init_db()
    main._hits.clear()
    return TestClient(main.app, follow_redirects=False)


def test_create_and_redirect_and_stats(client):
    r = client.post("/api/links", json={"url": "https://example.com/page"}, headers=H)
    assert r.status_code == 201
    code = r.json()["code"]
    assert len(code) == 6
    for ua, ref in [("Mozilla/5.0 (iPhone) Mobile", "https://news.example.org/x"), ("Mozilla/5.0 (Windows NT 10.0)", None)]:
        h = {"User-Agent": ua}
        if ref:
            h["Referer"] = ref
        resp = client.get(f"/{code}", headers=h)
        assert resp.status_code == 302
        assert resp.headers["location"] == "https://example.com/page"
    s = client.get(f"/api/links/{code}/stats", headers=H).json()
    assert s["total_clicks"] == 2
    assert {d["name"] for d in s["devices"]} == {"mobile", "desktop"}
    assert {d["name"] for d in s["referrers"]} == {"news.example.org", "direct"}
    assert len(s["last_14_days"]) == 14 and s["last_14_days"][-1]["clicks"] == 2
    assert client.get("/api/links", headers=H).json()[0]["clicks"] == 2


def test_alias_conflict_and_validation(client):
    assert client.post("/api/links", json={"url": "https://a.com", "alias": "mine"}, headers=H).status_code == 201
    assert client.post("/api/links", json={"url": "https://b.com", "alias": "mine"}, headers=H2).status_code == 409
    assert client.post("/api/links", json={"url": "ftp://b.com"}, headers=H).status_code == 400
    assert client.post("/api/links", json={"url": "https://b.com", "alias": "api"}, headers=H).status_code == 400
    assert client.post("/api/links", json={"url": "https://b.com"}).status_code == 401


def test_owner_isolation_and_delete(client):
    code = client.post("/api/links", json={"url": "https://a.com"}, headers=H).json()["code"]
    assert client.get("/api/links", headers=H2).json() == []
    assert client.get(f"/api/links/{code}/stats", headers=H2).status_code == 404
    assert client.delete(f"/api/links/{code}", headers=H2).status_code == 404
    assert client.delete(f"/api/links/{code}", headers=H).status_code == 204
    assert client.get(f"/{code}").status_code == 404


def test_rate_limit(client):
    for i in range(main.RATE_LIMIT):
        assert client.post("/api/links", json={"url": f"https://a.com/{i}"}, headers=H).status_code == 201
    assert client.post("/api/links", json={"url": "https://a.com/z"}, headers=H).status_code == 429


def test_health_and_index(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert "Shortly" in client.get("/").text
