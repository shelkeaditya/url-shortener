import hmac
import os
import secrets
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

import psycopg
from flask import Flask, Response, g, jsonify, redirect, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

REQUESTS = Counter("http_requests_total", "Requests", ["method", "route", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Response time", ["route"])


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record(response):
    # Use the route pattern, not the real path, to keep the number of series small.
    route = request.url_rule.rule if request.url_rule else "unmatched"
    if route not in ("/healthz", "/readyz", "/metrics"):
        REQUESTS.labels(request.method, route, response.status_code).inc()
        LATENCY.labels(route).observe(time.perf_counter() - g.start)
    return response


# If set, this key is needed to create or list links. Set it on any public site.
ADMIN_KEY = os.getenv("ADMIN_KEY", "")
PAGE = Path(__file__).with_name("index.html")
_schema_ready = False


def db():
    # Uses DATABASE_URL if set, otherwise PGHOST, PGUSER, PGPASSWORD and PGDATABASE.
    global _schema_ready
    conn = psycopg.connect(os.getenv("DATABASE_URL", ""), connect_timeout=10)
    if not _schema_ready:
        conn.execute("CREATE TABLE IF NOT EXISTS links (code text PRIMARY KEY, url text NOT NULL)")
        # Adds the new columns to an existing table without losing its links.
        conn.execute("ALTER TABLE links ADD COLUMN IF NOT EXISTS clicks bigint NOT NULL DEFAULT 0")
        conn.execute(
            "ALTER TABLE links ADD COLUMN IF NOT EXISTS created_at timestamptz NOT NULL DEFAULT now()"
        )
        conn.commit()
        _schema_ready = True
    return conn


def allowed():
    given = unquote(request.headers.get("X-Admin-Key", ""))
    return not ADMIN_KEY or hmac.compare_digest(given.encode(), ADMIN_KEY.encode())


@app.get("/")
def home():
    return Response(PAGE.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8")


@app.get("/api/links")
def list_links():
    if not allowed():
        return jsonify(error="wrong or missing key"), 401
    with db() as conn:
        rows = conn.execute(
            "SELECT code, url, clicks FROM links ORDER BY created_at DESC LIMIT 20"
        ).fetchall()
    return jsonify([{"code": c, "url": u, "clicks": n} for c, u, n in rows])


@app.post("/links")
def create_link():
    if not allowed():
        return jsonify(error="wrong or missing key"), 401
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or urlparse(url).scheme not in ("http", "https"):
        return jsonify(error="send JSON with an http or https 'url'"), 400
    code = secrets.token_urlsafe(5)
    with db() as conn:
        # %s placeholders keep user input from being run as SQL.
        conn.execute("INSERT INTO links (code, url) VALUES (%s, %s)", (code, url))
    return jsonify(code=code, url=url), 201


@app.get("/metrics")
def metrics():
    # Turn off on a public host, where anyone could read it.
    if os.getenv("DISABLE_METRICS"):
        return jsonify(error="not found"), 404
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.get("/readyz")
def readyz():
    try:
        with db() as conn:
            conn.execute("SELECT clicks FROM links LIMIT 1")
    except psycopg.Error:
        return jsonify(status="database unavailable"), 503
    return jsonify(status="ready")


@app.get("/<code>")
def follow(code):
    with db() as conn:
        row = conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE code = %s RETURNING url", (code,)
        ).fetchone()
    if row is None:
        return jsonify(error="not found"), 404
    return redirect(row[0])
