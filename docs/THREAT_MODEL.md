# Threat model

## Assets

Inventory and evidence, rights requests, consent history, credentials/session, audit events, AI-submitted document text, and rule snapshots.

| Boundary / threat | Current mitigation | Residual risk / next control |
|---|---|---|
| Anonymous API access or guessing | PBKDF2 hashes; signed expiring HttpOnly cookie; protected routes | Add rate limiting, lockout, MFA, monitoring. |
| Cross-role access | Server-side role dependencies | Add tenant/record ownership checks before multi-institution use. |
| Malformed or injected input | Pydantic validation and SQLAlchemy parameters | Expand constraints and regression tests. |
| CSRF | SameSite=Lax, narrow CORS | Add CSRF token and origin validation for deployment. |
| Prompt injection / fabricated AI quote | Untrusted-document instruction; structured output; exact source quote validation | Provider receives content; require approval/redaction and provider controls. |
| Database compromise | Environment configuration; local service network | TLS, least privilege, secret rotation, backups and restore drills. |
| Audit alteration | Application events saved in mutation transaction | No cryptographic chain or append-only external sink. |
| Sensitive logs | No request-body logging configured | Add redaction review and central policy. |
| Vulnerable dependencies | Backend and frontend dependencies are pinned/locked; CI uses `pip-audit` and `npm audit` | Advisory feeds can miss issues; scans do not prove safety or detect malicious packages. |

Abuse cases include reviewer attempting admin mutations (403), malicious instructions in documents (treated as untrusted), fabricated evidence quotes (rejected), session replay (eight-hour expiry; revocation not implemented), and consent withdrawal (new event preserves grant history; downstream effects are simulated).

This is an initial engineering threat model, not a completed security audit.
