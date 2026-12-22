import secrets
from urllib.parse import urlparse

import psycopg
from flask import Flask, jsonify, redirect, request

app = Flask(__name__)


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
