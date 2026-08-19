# Python & Machine Learning Developer Portfolio

A premium, security-first personal portfolio with a real backend and an
admin panel for managing projects — no more hand-editing JavaScript
arrays.

## 1. Architecture

```
Browser (HTML5 + CSS3 + Vanilla JS)
        │  HTTPS REST API (fetch)
        ▼
FastAPI (Python)
        │  SQLAlchemy ORM (parameterized queries only)
        ▼
PostgreSQL
```

Two areas:

- **Public site** (`frontend/index.html`) — Home, About, Skills, Projects,
  Services, Experience, Contact. Reads `GET /api/projects` only.
- **Admin panel** (`frontend/admin.html`) — `/admin/login` and
  `/admin/dashboard` equivalent views, gated by a real backend session,
  not by hiding buttons.

### Authentication design (and why)

Sessions use an **HttpOnly, Secure, SameSite=Lax cookie** holding a
short-lived JWT (default 30 minutes), not `localStorage`. This was
chosen over a client-stored JWT because:

- JavaScript can never read an HttpOnly cookie, so a successful XSS
  bug cannot steal the session token the way it could with
  `localStorage`.
- The browser sends it automatically only to your API's origin.

Because cookie-based auth is automatically attached by the browser to
*any* request (including forged cross-site ones), state-changing
endpoints (`POST/PUT/DELETE`) are additionally protected with the
**double-submit CSRF pattern**: a second, JS-readable cookie holds a
random CSRF token that the frontend must echo back in an
`X-CSRF-Token` header. A cross-site attacker can trigger the cookie to
be sent, but cannot read its value to reproduce the header, so the
request is rejected server-side.

**Every** admin-only backend endpoint independently re-checks the
session cookie and CSRF header. The frontend hiding the "Delete"
button is a UX nicety only — `DELETE /api/projects/1` is rejected with
`401`/`403` for anyone without a valid session, regardless of what the
browser UI shows.

## 2. Project structure

```
portfolio/
├── frontend/
│   ├── index.html
│   ├── admin.html
│   ├── css/{style.css, admin.css}
│   ├── js/{config.js, script.js, admin.js}
│   └── assets/{images/, icons/}
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, security headers, error handling
│   │   ├── config.py          # env-based settings
│   │   ├── database.py        # SQLAlchemy engine/session
│   │   ├── models.py          # AdminUser, Project, AuditLog
│   │   ├── schemas.py         # Pydantic validation (incl. URL scheme checks)
│   │   ├── security.py        # Argon2id hashing + JWT
│   │   ├── dependencies.py    # auth + CSRF dependencies
│   │   ├── rate_limit.py      # login brute-force protection
│   │   └── routers/{auth.py, projects.py}
│   ├── alembic/                # migrations
│   ├── create_admin.py         # secure admin account creation (no defaults)
│   ├── seed_projects.py        # seeds the 7 initial projects
│   ├── requirements.txt
│   └── Dockerfile
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## 3. Local development

### 3.1 PostgreSQL

Easiest: use Docker.

```bash
docker run --name portfolio-db -e POSTGRES_DB=portfolio \
  -e POSTGRES_USER=portfolio_app -e POSTGRES_PASSWORD=devpassword \
  -p 5432:5432 -d postgres:16-alpine
```

Or install PostgreSQL locally and create the database/user yourself
(see §8, principle of least privilege — do not use the superuser).

### 3.2 Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp ../.env.example ../.env
# Edit ../.env: set DATABASE_URL and a real SECRET_KEY
# Generate a secret with:
python -c "import secrets; print(secrets.token_urlsafe(64))"

# Run migrations
alembic upgrade head

# Create your admin account (no default credentials exist)
python create_admin.py

# (Optional) seed the 7 starter projects with placeholder URLs
python seed_projects.py

# Start the API
uvicorn app.main:app --reload
```

The API is now at `http://localhost:8000`. Interactive docs (dev only,
see §11) at `http://localhost:8000/docs`.

### 3.3 Frontend

The frontend is static, but must be served over HTTP (not opened as
`file://`) or `fetch()`/CORS will misbehave. From the `frontend/`
folder:

```bash
python -m http.server 5500 --bind 127.0.0.1
```

Then open `http://localhost:5500/index.html` and
`http://localhost:5500/admin.html`.

Edit `frontend/js/config.js` → `API_BASE_URL` if your backend runs
elsewhere. Make sure that origin is also listed in `ALLOWED_ORIGINS`
in your `.env`.

## 4. Database migrations (Alembic)

An initial migration (`alembic/versions/0001_initial_schema.py`) is
already included, creating `admin_users`, `projects`, and
`audit_logs`. To generate a new migration after changing
`app/models.py`:

```bash
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

You should never need to hand-edit tables in production — always go
through a migration.

## 5. Admin account creation

```bash
python create_admin.py
```

This prompts for a username, email, and password (hidden input, never
printed or logged), enforces a 12-character minimum, and stores only
an **Argon2id** hash. There is no `admin/admin` default account —
you must run this deliberately.

## 6. Rate limiting on login

`app/rate_limit.py` implements a simple in-memory sliding-window
limiter keyed on `IP + attempted username`: after
`LOGIN_RATE_LIMIT_ATTEMPTS` (default 5) failed attempts within
`LOGIN_RATE_LIMIT_WINDOW_SECONDS` (default 300s), further attempts get
`429 Too Many Requests` until the window rolls forward. A successful
login clears the counter. This resets on process restart and doesn't
share state across multiple backend instances — for a multi-instance
production deployment, swap it for a Redis-backed limiter (the
function signatures in `rate_limit.py` are intentionally small to
make that swap easy) or a rate-limit rule at your reverse proxy / WAF.

## 7. Database least privilege

Do **not** run the app as the PostgreSQL superuser. Create a scoped
user instead:

```sql
CREATE USER portfolio_app WITH PASSWORD 'a-strong-unique-password';
CREATE DATABASE portfolio OWNER portfolio_app;
-- If you provisioned the DB separately, grant only what's needed:
GRANT CONNECT ON DATABASE portfolio TO portfolio_app;
GRANT USAGE, CREATE ON SCHEMA public TO portfolio_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO portfolio_app;
```

This way, even if the application were compromised, the attacker
cannot, for example, create new roles, drop the database, or read
other databases on the same server.

## 8. Deployment

Frontend and backend are assumed to live on **different domains** —
configure accordingly.

1. **PostgreSQL**: use a managed provider (e.g. RDS, Cloud SQL,
   Supabase, Neon, Railway). Get the connection string.
2. **Backend (FastAPI)**: deploy to any ASGI-compatible host (e.g.
   Fly.io, Railway, Render, a VPS with `uvicorn`/`gunicorn` behind
   Nginx). Set environment variables:
   - `DATABASE_URL` — your managed Postgres URL
   - `SECRET_KEY` — a freshly generated, strong random value (never
     reuse the dev one)
   - `ENVIRONMENT=production`
   - `DEBUG=false`
   - `ALLOWED_ORIGINS` — your exact frontend origin(s), e.g.
     `https://yourdomain.com`
   - `ENABLE_DOCS=false` (recommended in production — see §11)
   Run `alembic upgrade head` and `python create_admin.py` once
   against production before going live.
3. **Frontend**: deploy the static `frontend/` folder to Vercel,
   Netlify, or similar. Set `API_BASE_URL` in `js/config.js` to your
   deployed backend's HTTPS URL before deploying.
4. **HTTPS everywhere**: never send the login request or admin
   dashboard over plain HTTP in production. Secure cookies
   (`Secure` flag) are only sent over HTTPS, and this app sets that
   flag automatically when `ENVIRONMENT=production`.
5. **CORS**: `ALLOWED_ORIGINS` must exactly match your deployed
   frontend origin(s), including scheme. `allow_origins=["*"]` is
   never used.

## 9. Development vs. production

| Setting | Development | Production |
|---|---|---|
| `DEBUG` | `true` | `false` (enforced at startup) |
| `ENABLE_DOCS` | `true` | `false` recommended |
| Cookies `Secure` flag | off (HTTP localhost) | on (HTTPS only) |
| `SECRET_KEY` | any 32+ char value | freshly generated, kept out of source control |
| `ALLOWED_ORIGINS` | localhost dev server | your real frontend domain only |

`app/config.py`'s `Settings.validate()` refuses to start the app in
production with `DEBUG=true`, a missing `ALLOWED_ORIGINS`, or a
missing/short `SECRET_KEY`.

## 10. API documentation exposure

FastAPI's Swagger UI (`/docs`) and ReDoc (`/redoc`) are useful in
development. Set `ENABLE_DOCS=false` in production if you'd rather not
expose your API's shape publicly — the routes above already disable
`docs_url`/`redoc_url`/`openapi_url` when that flag is off.

## 11. Reality check on security

Public visitors cannot modify the portfolio **through the
application** — every mutation requires a valid session cookie plus a
matching CSRF header, verified server-side, on every request. That is
what this system guarantees.

It does **not** guarantee that "nobody can modify the website" in an
absolute sense. Anyone with write access to your **GitHub repository**,
your **hosting/deployment account**, your **database credentials**, or
your **server**, can modify the system outside the application
entirely. Protect those accounts directly:

- Enable 2FA on GitHub and your hosting/database providers.
- Use a password manager and unique, strong passwords.
- Grant collaborator/deploy access on a least-privilege basis, and
  review it periodically.
- Rotate any credential immediately if you suspect it leaked.
- Never commit `.env` (see `.gitignore`) or paste secrets into issues,
  chat, or commit messages.

## 12. Audit logging

`audit_logs` records `LOGIN`, `LOGIN_FAILED`, `LOGOUT`,
`PROJECT_CREATED`, `PROJECT_UPDATED`, and `PROJECT_DELETED` events with
the acting admin's ID, timestamp, and (where relevant) project ID. No
passwords or secrets are ever written to this table or to application
logs.

## 13. Security checklist

- [ ] HTTPS enabled in production (frontend + backend)
- [ ] `SECRET_KEY` is a strong, freshly generated value, not the example
- [ ] `.env` is excluded from Git (`.gitignore` already covers it)
- [ ] No secrets present anywhere in `frontend/` code
- [ ] Passwords hashed with Argon2id (`security.py`) — never plaintext
- [ ] No default admin account exists — created deliberately via `create_admin.py`
- [ ] Admin endpoints require both session cookie and CSRF header
- [ ] Authorization is enforced server-side (`dependencies.py`), not just hidden UI
- [ ] `ALLOWED_ORIGINS` set to exact production origin(s), never `"*"`
- [ ] Login endpoint rate-limited (`rate_limit.py`)
- [ ] CSRF protection in place for state-changing requests (double-submit cookie)
- [ ] Cookies are `HttpOnly` (session) / `Secure` in production / `SameSite=Lax`
- [ ] All queries go through SQLAlchemy ORM — no string-built SQL
- [ ] All input validated with Pydantic (`schemas.py`), including URL scheme allow-lists
- [ ] Frontend never uses `innerHTML` for API/user-controlled data (uses `textContent`/DOM APIs)
- [ ] Security headers set (`CSP`, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy`, `HSTS` in prod)
- [ ] `DEBUG=false` in production (enforced at startup)
- [ ] PostgreSQL app user has least-privilege grants only, not superuser
- [ ] GitHub 2FA enabled
- [ ] Hosting provider 2FA enabled
- [ ] No sensitive data (passwords, tokens, stack traces) in logs
- [ ] Audit logging enabled for admin actions
- [ ] Database backups configured with your hosting/DB provider
- [ ] Dependencies kept up to date (`requirements.txt`)
- [ ] Error responses are sanitized — no stack traces or internals returned to clients

## 14. What you still need to fill in

- Real `GITHUB_URL`, `LINKEDIN_URL`, `FIVERR_URL`, and email in
  `frontend/js/config.js` and the contact/footer sections of
  `index.html`.
- Real `github_url` / `live_demo_url` / `image_url` per project via
  the admin dashboard — the seed script intentionally leaves these
  blank rather than inventing URLs.
- A real favicon/logo if you want something beyond the placeholder
  in `frontend/assets/icons/favicon.svg`.
