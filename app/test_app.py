"""Unit tests. The database is faked, so PostgreSQL is not needed."""
import psycopg
import pytest

import app as service


class FakeDB:
    def __init__(self):
        self.links = {}
        self._row = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=()):
        if sql.startswith("INSERT"):
            code, url = params
            self.links[code] = url
        elif "WHERE code" in sql:
            url = self.links.get(params[0])
            self._row = (url,) if url else None
        elif "ORDER BY" in sql:
            self._rows = [(code, url, 0) for code, url in self.links.items()]
        return self

    def fetchone(self):
        return self._row

    def fetchall(self):
        return self._rows


@pytest.fixture
def client(monkeypatch):
    fake = FakeDB()
    monkeypatch.setattr(service, "db", lambda: fake)
    return service.app.test_client()


def test_create_then_redirect(client):
    created = client.post("/links", json={"url": "https://example.com"})
    assert created.status_code == 201

    response = client.get("/" + created.json["code"])
    assert response.status_code == 302
    assert response.location == "https://example.com"


@pytest.mark.parametrize(
    "body", [{}, {"url": "example.com"}, {"url": "javascript:alert(1)"}, {"url": 5}, [1]]
)
def test_rejects_bad_input(client, body):
    assert client.post("/links", json=body).status_code == 400


def test_unknown_code(client):
    assert client.get("/missing").status_code == 404


def test_healthz(client):
    assert client.get("/healthz").status_code == 200


def test_readyz_when_database_is_up(client):
    assert client.get("/readyz").status_code == 200


def test_readyz_when_database_is_down(client, monkeypatch):
    def broken():
        raise psycopg.OperationalError("no database")

    monkeypatch.setattr(service, "db", broken)
    assert client.get("/readyz").status_code == 503


def test_metrics_counts_requests(client):
    client.get("/missing")
    body = client.get("/metrics").get_data(as_text=True)
    assert 'http_requests_total{method="GET",route="/<code>",status="404"}' in body


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Snipr" in response.get_data(as_text=True)


def test_list_links(client):
    code = client.post("/links", json={"url": "https://example.com"}).json["code"]
    assert client.get("/api/links").json == [{"code": code, "url": "https://example.com", "clicks": 0}]


def test_key_protects_create_and_list_but_not_redirect(client, monkeypatch):
    code = client.post("/links", json={"url": "https://example.com"}).json["code"]
    monkeypatch.setattr(service, "ADMIN_KEY", "s3cret")

    body = {"url": "https://example.com"}
    assert client.post("/links", json=body).status_code == 401
    assert client.get("/api/links").status_code == 401
    assert client.post("/links", json=body, headers={"X-Admin-Key": "wrong"}).status_code == 401
    assert client.post("/links", json=body, headers={"X-Admin-Key": "s3cret"}).status_code == 201
    assert client.get("/" + code).status_code == 302


def test_metrics_can_be_disabled(client, monkeypatch):
    monkeypatch.setenv("DISABLE_METRICS", "1")
    assert client.get("/metrics").status_code == 404
