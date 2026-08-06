# Ahadu Bank — Fraud Detection API (Backend)

FastAPI backend for the Ahadu Bank Fraud Detection System. This README covers
everything a frontend developer needs to get the API running locally and start
integrating against it.

---

## 1. Prerequisites

Install these before anything else:

- **Python 3.11+**
- **PostgreSQL 15+** (running locally, or accessible via a connection string)
- **Git**

Check your Python version:

```bash
python3 --version
```

---

## 2. Clone and set up the environment

```bash
git clone https://github.com/YordanosC/fraud-detection-backend.git
cd fraud-detection-backend
```

### Create and activate a virtual environment

```bash
python3 -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Windows (cmd)
.venv\Scripts\activate.bat
```

You'll know it worked when your terminal prompt shows `(.venv)`.

### Install dependencies

```bash
pip install -r requirements.txt
```

---

## 3. Configure environment variables

Copy the example file and fill in real values:

```bash
cp .env.example .env      # macOS/Linux
copy .env.example .env    # Windows
```

Edit `.env`:

```env
PROJECT_NAME="Ahadu Bank Fraud Detection API"
ENVIRONMENT=development
DEBUG=True

# Generate a real one — see command below. Never use the placeholder in production.
SECRET_KEY=

# Format: postgresql://<user>:<password>@<host>:<port>/<dbname>
# NOTE: if your password contains special characters (@ : / ? # etc.),
# percent-encode them — e.g. "Admin@123" becomes "Admin%40123"
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fraud_detection

JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Email — leave blank in development; emails are logged to the console instead
SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
EMAIL_FROM=noreply@ahadubank.com
FRONTEND_URL=http://localhost:3000
```

Generate a real `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Paste the output into `SECRET_KEY=` in `.env`.

**Never commit `.env`** — it's already git-ignored. Only `.env.example` (with blank/placeholder values) is committed.

---

## 4. Set up the database

Make sure PostgreSQL is running and the database in your `DATABASE_URL` exists
(create it via `psql` or a GUI tool like pgAdmin if it doesn't yet):

```sql
CREATE DATABASE fraud_detection;
```

Run migrations to create all tables:

```bash
alembic upgrade head
```

To confirm it worked:

```bash
alembic current
```

This should print the latest migration revision with no errors.

---

## 5. Run the server

```bash
uvicorn app.main:app --reload
```

The API is now running at:

- **Base URL:** `http://127.0.0.1:8000`
- **Interactive docs (Swagger UI):** `http://127.0.0.1:8000/docs`
- **Alternative docs (ReDoc):** `http://127.0.0.1:8000/redoc`
- **Health check:** `http://127.0.0.1:8000/health`

`--reload` restarts the server automatically whenever you save a file — leave it on during development.

---

## 6. API versioning

All endpoints are prefixed with `/api/v1`. For example:

```
POST http://127.0.0.1:8000/api/v1/auth/login
```

Frontend code should build requests against this base path so future versions
(`/api/v1` staying stable, a future `/api/v2` for breaking changes) don't
require a rewrite.

---

## 7. Authentication flow (what the frontend needs to implement)

This API uses **JWT access + refresh tokens**, sent as a JSON body (not
OAuth2 form-encoded), with the token attached as a standard Bearer header on
subsequent requests.

### Register

```
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "first_name": "Ada",
  "last_name": "Lovelace",
  "password": "at-least-8-characters"
}
```
Returns `201` with the created user's public profile (no password).

### Login

```
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "at-least-8-characters"
}
```
Returns `200`:
```json
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "bearer"
}
```
Store both tokens (e.g. in memory / secure storage — avoid `localStorage` for
tokens if you can, to reduce XSS exposure).

### Authenticated requests

Attach the access token to every protected request:

```
Authorization: Bearer <access_token>
```

### Refreshing an expired access token

Access tokens expire after 30 minutes (configurable). When one expires, call:

```
POST /api/v1/auth/refresh
Content-Type: application/json

{ "refresh_token": "..." }
```
Returns a new `access_token` (same shape as login). Refresh tokens last 7 days.

### Current user

```
GET /api/v1/auth/me
Authorization: Bearer <access_token>
```

### Change password (logged in)

```
POST /api/v1/auth/change-password
Authorization: Bearer <access_token>
Content-Type: application/json

{ "current_password": "...", "new_password": "..." }
```
Returns `204 No Content` on success.

### Forgot / reset password (logged out)

```
POST /api/v1/auth/forgot-password
Content-Type: application/json

{ "email": "user@example.com" }
```
Always returns `202` with a generic message, regardless of whether the email
exists (this is intentional — prevents leaking which emails are registered).
In development, the reset link is printed to the **backend's terminal log**
(no real email is sent) — look for a line starting with `[DEV EMAIL]`.

```
POST /api/v1/auth/reset-password
Content-Type: application/json

{ "token": "...", "new_password": "..." }
```
Returns `204` on success. The token is valid for 15 minutes.

---

## 8. Roles & permissions (admin-only endpoints)

Admin-area endpoints live under `/api/v1/admin/*` and require the `Admin`
role (or `is_superuser` on the account). Examples:

- `GET /api/v1/admin/roles`, `POST /api/v1/admin/roles`
- `GET /api/v1/admin/permissions`, `POST /api/v1/admin/permissions`
- `POST /api/v1/admin/roles/{role_id}/permissions`
- `POST /api/v1/admin/users/{user_id}/roles`
- `POST /api/v1/admin/users/{user_id}/activate` / `/deactivate`

Calling these without the right role returns `403` with:
```json
{ "error": "PermissionDeniedError", "message": "..." }
```

---

## 9. Error response format

Every error from this API — validation, auth, not-found, permission, or
unexpected server errors — returns a consistent shape:

```json
{
  "error": "NotFoundError",
  "message": "Rule not found"
}
```

Common status codes to handle in the frontend:

| Status | Meaning |
|---|---|
| `400` | Bad request / generic validation issue |
| `401` | Not authenticated, or invalid/expired token |
| `403` | Authenticated, but not authorized (role/permission) |
| `404` | Resource not found |
| `409` | Conflict (e.g. email already registered) |
| `422` | Request body failed schema validation (see FastAPI's detailed field errors) |
| `500` | Unexpected server error (details are logged server-side, not exposed to the client) |

---

## 10. Exploring the API

The fastest way to see every available endpoint, request/response shapes, and
try requests directly (with auth) is Swagger UI:

**`http://127.0.0.1:8000/docs`**

1. Call `POST /api/v1/auth/login` via "Try it out", copy the `access_token`.
2. Click **Authorize** (top right), paste the raw token (no `Bearer ` prefix needed), Authorize.
3. All protected endpoints will now include your token automatically.

---

## 11. Project structure (for reference)

```
app/
├── main.py              # app entrypoint, router mounting, exception handlers
├── core/                 # config, security (hashing/JWT), logging, exceptions
├── api/v1/endpoints/     # route definitions (thin — delegate to services)
├── models/                # SQLAlchemy ORM tables
├── schemas/               # Pydantic request/response contracts
├── services/               # business logic
├── repositories/            # database queries
└── db/                       # engine/session setup
alembic/                        # database migrations
```

---

## 12. Troubleshooting

- **`password authentication failed`** — check `DATABASE_URL` in `.env`; if your DB password has special characters, percent-encode them.
- **Server won't import (`Could not import module "app.main"`)** — run `python -c "from app.main import app"` directly to see the real traceback.
- **`422` on login via Swagger's Authorize popup** — don't use the Authorize popup's username/password form for this API; log in via `POST /api/v1/auth/login` directly and paste the resulting token into Authorize instead (see Section 10).
- **CORS errors from your frontend** — if not already configured, ask the backend team to confirm `CORSMiddleware` is enabled for your frontend's origin (e.g. `http://localhost:3000`).

---

Questions or issues? Flag them to the backend team with the exact request you
sent and the full JSON error response — that's usually enough to diagnose immediately.
