import secrets
import time
from urllib.parse import urlparse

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


def db():
    # Connection settings come from PGHOST, PGUSER, PGPASSWORD and PGDATABASE.
    return psycopg.connect(connect_timeout=3)


@app.post("/links")
def create_link():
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
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.get("/readyz")
def readyz():
    try:
        with db() as conn:
            conn.execute("SELECT 1 FROM links LIMIT 1")
    except psycopg.Error:
        return jsonify(status="database unavailable"), 503
    return jsonify(status="ready")


@app.get("/<code>")
def follow(code):
    with db() as conn:
        row = conn.execute("SELECT url FROM links WHERE code = %s", (code,)).fetchone()
    if row is None:
        return jsonify(error="not found"), 404
    return redirect(row[0])
