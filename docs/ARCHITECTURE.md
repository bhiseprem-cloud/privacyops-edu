# Architecture

Modular monolith: React/Vite client → FastAPI REST API → SQLAlchemy persistence → SQLite locally or PostgreSQL in Compose. Optional AI extraction is provider-adapted and does not make compliance decisions. Deterministic rules run against a versioned registry and frozen input snapshot.

```mermaid
flowchart LR
  U[Institutional user] --> WEB[React and TypeScript]
  WEB -->|JSON and HttpOnly session| API[FastAPI modular monolith]
  API --> AUTH[Authentication and RBAC]
  API --> INV[Inventory, notices, consent, requests]
  API --> RULES[Versioned deterministic rules]
  API --> AI[Optional evidence extractor]
  AUTH --> DB[(SQLAlchemy / PostgreSQL or SQLite)]
  INV --> DB
  RULES --> DB
  AI --> REVIEW[Human review]
  API --> AUDIT[Audit events]
  AUDIT --> DB
```

## Trust boundaries

- Browser input is untrusted and validated with Pydantic.
- Signed expiring cookies authenticate; each protected endpoint checks role server-side.
- Document text is untrusted; model output is parsed and quotations must match exact source spans.
- Institution data is confidential. Seed data is synthetic.
- External model provider is an optional data transfer boundary; configure only with institutional approval.

## Schema and security

Core links: Activity optionally references System; ConsentEvent optionally references a versioned Notice; Assessment stores a ruleset version and result snapshot; RightsRequest stores append-style history snapshots; AuditEvent records sensitive actions. See `backend/app/models.py` and [ER diagram](ER_DIAGRAM.md).

Passwords use PBKDF2-HMAC-SHA256 with random salt. Session cookies are HMAC signed, expire after eight hours, HttpOnly, and SameSite=Lax. Production requires HTTPS and `COOKIE_SECURE=true`. Mutations commit application and audit records in one transaction. CSRF defenses, throttling, and stronger audit retention are future controls.
