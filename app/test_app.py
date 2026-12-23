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
        return self

    def fetchone(self):
        return self._row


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
