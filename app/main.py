import sqlite3
import time
from collections import defaultdict, deque
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db
from .logic import (ValidationError, classify_device, random_code, referrer_host,
                    validate_alias, validate_url)

import os

app = FastAPI(title="Shortly", version="1.0.0")
STATIC_DIR = Path(__file__).resolve().parent / "static"
db.init_db()

RATE_LIMIT = 20  # link creations per IP per hour
_hits = defaultdict(deque)


def check_rate(ip, now=None):
    now = now or time.time()
    q = _hits[ip]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise HTTPException(429, "Too many links created from this address. Try again later.")
    q.append(now)


class NewLink(BaseModel):
    url: str
    alias: str | None = None


def owner_of(token):
    if not token or not (8 <= len(token) <= 64):
        raise HTTPException(401, "Missing owner token.")
    return token


def base_url(request):
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
    return f"{proto}://{request.headers.get('host', request.url.netloc)}"


def row_to_link(r, base):
    return {"code": r["code"], "url": r["url"], "short_url": f"{base}/{r['code']}",
            "created_at": r["created_at"], "clicks": r["clicks"]}


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0.0", "commit": os.environ.get("RENDER_GIT_COMMIT", "local")}


@app.post("/api/links", status_code=201)
def create_link(body: NewLink, request: Request, x_owner: str | None = Header(None)):
    owner = owner_of(x_owner)
    ip = request.client.host if request.client else "unknown"
    try:
        url = validate_url(body.url, own_host=request.headers.get("host"))
        alias = validate_alias(body.alias.strip()) if body.alias and body.alias.strip() else None
    except ValidationError as exc:
        raise HTTPException(400, str(exc))
    check_rate(ip)
    base = base_url(request)
    with db.connect() as conn:
        for _ in range(10):
            code = alias or random_code()
            try:
                conn.execute("INSERT INTO links (code, url, owner) VALUES (?, ?, ?)", (code, url, owner))
                break
            except sqlite3.IntegrityError:
                if alias:
                    raise HTTPException(409, "That alias is already taken.")
        else:
            raise HTTPException(500, "Could not allocate a code.")
        r = conn.execute("SELECT *, 0 AS clicks FROM links WHERE code = ?", (code,)).fetchone()
    return row_to_link(r, base)


@app.get("/api/links")
def list_links(request: Request, x_owner: str | None = Header(None)):
    owner = owner_of(x_owner)
    base = base_url(request)
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT l.*, (SELECT COUNT(*) FROM clicks c WHERE c.link_id = l.id) AS clicks "
            "FROM links l WHERE owner = ? ORDER BY l.id DESC LIMIT 100", (owner,)).fetchall()
    return [row_to_link(r, base) for r in rows]


def _stats(conn, link, today=None):
    today = today or date.today()
    clicks = conn.execute("SELECT at, device, referrer FROM clicks WHERE link_id = ?", (link["id"],)).fetchall()
    per_day = defaultdict(int)
    devices = defaultdict(int)
    refs = defaultdict(int)
    for c in clicks:
        per_day[c["at"][:10]] += 1
        devices[c["device"]] += 1
        refs[c["referrer"]] += 1
    days = []
    for i in range(13, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        days.append({"date": d, "clicks": per_day.get(d, 0)})
    top = lambda m: [{"name": k, "clicks": v} for k, v in sorted(m.items(), key=lambda kv: -kv[1])[:6]]
    return {"code": link["code"], "url": link["url"], "total_clicks": len(clicks),
            "last_14_days": days, "devices": top(devices), "referrers": top(refs)}


@app.get("/api/links/{code}/stats")
def link_stats(code: str, x_owner: str | None = Header(None)):
    owner = owner_of(x_owner)
    with db.connect() as conn:
        link = conn.execute("SELECT * FROM links WHERE code = ? AND owner = ?", (code, owner)).fetchone()
        if not link:
            raise HTTPException(404, "Link not found.")
        return _stats(conn, link)


@app.delete("/api/links/{code}", status_code=204)
def delete_link(code: str, x_owner: str | None = Header(None)):
    owner = owner_of(x_owner)
    with db.connect() as conn:
        cur = conn.execute("DELETE FROM links WHERE code = ? AND owner = ?", (code, owner))
        if cur.rowcount == 0:
            raise HTTPException(404, "Link not found.")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/{code}")
def follow(code: str, request: Request):
    with db.connect() as conn:
        link = conn.execute("SELECT * FROM links WHERE code = ?", (code,)).fetchone()
        if not link:
            raise HTTPException(404, "Short link not found.")
        conn.execute("INSERT INTO clicks (link_id, device, referrer) VALUES (?, ?, ?)",
                     (link["id"], classify_device(request.headers.get("user-agent")),
                      referrer_host(request.headers.get("referer"))))
    return RedirectResponse(link["url"], status_code=302)
