# Shortly

A URL shortener with click analytics. Create short links (random code or custom alias), share them, and see per-link stats: total clicks, last 14 days, device types and referrer hosts.

**Live demo:** https://shortly-9jm7.onrender.com

![Shortly on mobile](docs/mobile-home.png) ![Link stats on mobile](docs/mobile-stats.png)

## Features
- Random 6-character codes or custom aliases (3-32 chars, reserved words blocked, conflicts return 409)
- URL validation: http/https only, max 2048 chars, no localhost/private/link-local IPs, no links back to the service itself
- Redirects with click recording (device class from user agent, referrer host, timestamp)
- Per-link analytics with a hand-rolled SVG chart
- Per-browser ownership: a random owner token in localStorage scopes who can list, view stats for and delete links
- Rate limit: 20 links per IP per hour (in-memory)

## Tech stack
Python, FastAPI, SQLite (two tables, indexed), vanilla HTML/CSS/JS, pytest (17+ tests).

## Limits
Owner tokens are not accounts: clearing browser storage loses access to your link list. The free host has temporary disk, so data resets on redeploy. The rate limiter is per process.

## Run
```bash
pip install -r requirements.txt && uvicorn app.main:app --reload
pip install -r requirements-dev.txt && pytest
```

| Endpoint | Description |
| --- | --- |
| `POST /api/links` | Create (header `X-Owner`) |
| `GET /api/links` | List own links |
| `GET /api/links/{code}/stats` | Stats |
| `DELETE /api/links/{code}` | Delete |
| `GET /{code}` | 302 redirect + click record |

---

A project by Sandeep Sagar
