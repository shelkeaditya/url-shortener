import secrets
from urllib.parse import urlparse

from flask import Flask, jsonify, redirect, request

app = Flask(__name__)

# In memory for now: links are lost on restart. PostgreSQL replaces this later.
links = {}


@app.post("/links")
def create_link():
    data = request.get_json(silent=True)
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str) or urlparse(url).scheme not in ("http", "https"):
        return jsonify(error="send JSON with an http or https 'url'"), 400
    code = secrets.token_urlsafe(5)
    links[code] = url
    return jsonify(code=code, url=url), 201


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.get("/<code>")
def follow(code):
    url = links.get(code)
    if url is None:
        return jsonify(error="not found"), 404
    return redirect(url)
