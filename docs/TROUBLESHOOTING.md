# Troubleshooting

| Symptom | Check |
|---|---|
| API import says no module `app` | In PowerShell set `$env:PYTHONPATH='backend'` from repository root. |
| Bootstrap returns 503 | Configure a non-default `BOOTSTRAP_ADMIN_PASSWORD` with at least 14 characters; restart API. |
| Bootstrap returns 404 | It is local-only: `APP_ENV` must be `local` and request must originate from loopback. Compose sets `APP_ENV=container`. |
| Bootstrap returns 409 | The database already has a user; bootstrap intentionally runs only on an empty user table. |
| API 401 | Login first. Include cookies; the session cookie is HttpOnly. |
| API 403 | The signed-in role lacks the requested server-side permission. |
| Migration cannot connect | Check `DATABASE_URL`; in Compose, wait for database health before running Alembic. |
| `alembic.exe` or `uvicorn.exe` refers to an old folder | The virtual environment was moved. Use `python -m alembic ...` and `python -m uvicorn ...` through the active interpreter. |
| Seed fails with `no such column` | Migrations did not complete for that database. For a fresh synthetic demo, set `$env:DATABASE_URL='sqlite:///./.tmp/privacyops_demo.sqlite'`, run `python -m alembic upgrade head`, then `python -m app.seed`. This leaves the older database untouched. |
| Browser CORS error | The local UI origin is `http://localhost:5173`; change the allowlist deliberately if using another origin. |
| AI analysis unavailable | `AI_PROVIDER=mock` works offline. The OpenAI-compatible adapter requires `AI_API_KEY`, a compatible endpoint, and approval for the document transfer. |
| No rows in workspace | After migrating the selected database, run `python -m app.seed` only for synthetic demonstration accounts and records. |
| Frontend build fails | Run `npm ci` under `frontend`, then `npm run build`; verify Node 22+. |
