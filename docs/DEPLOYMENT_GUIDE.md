# Deployment guide

## Local SQLite

1. Install Python 3.12+, Node 22+, npm.
2. Copy `.env.example` to `.env`; set a unique 32+ character `APP_SECRET` and a non-default bootstrap password of 14+ characters.
3. Create/activate a virtual environment and run `python -m pip install -e '.[dev]'`.
4. In PowerShell set `$env:PYTHONPATH='backend'`; run `python -m alembic upgrade head` then `python -m uvicorn app.main:app --reload`. The module form works when a moved virtual environment has stale `.exe` launchers.
5. Call `POST http://localhost:8000/api/dev/bootstrap` once from localhost, or use `python -m app.bootstrap` to create from the environment. Use `python -m app.seed` only for demo credentials.
6. In `frontend`, run `npm ci` then `npm run dev`.

## PostgreSQL with Compose

Set `.env` values for `APP_SECRET`, `BOOTSTRAP_ADMIN_PASSWORD`, and `POSTGRES_PASSWORD`. Start with `docker compose up --build -d`, migrate with `docker compose exec api python -m alembic upgrade head`, then create the first admin locally using `docker compose exec api python -m app.bootstrap`. To seed a local synthetic demo instead: `docker compose exec api python -m app.seed`. The Compose API is published on `http://localhost:8010` and the web UI on `http://localhost:5173`; the web image is built with the matching API URL.

Before a public deployment: use managed secret storage, HTTPS, `COOKIE_SECURE=true`, restrictive CORS, least-privilege database credentials, encrypted backups, restore drills, request throttling, CSRF protection, log redaction, monitoring, dependency scanning, and a reviewed retention/deletion schedule. The current Compose configuration is a development setup and is not production-hardened. No cloud deployment target is configured.

## Verification

`/api/health` checks database connectivity. Run the migration and all commands listed in `docs/TEST_PLAN.md`. Keep `.env`, database volumes, and real institutional data out of version control.
