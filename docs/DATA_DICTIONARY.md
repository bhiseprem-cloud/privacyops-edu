# Data dictionary

This dictionary reflects the SQLAlchemy models in `backend/app/models.py` and migrations in `backend/migrations/versions/`. Timestamps are UTC-aware application timestamps where the database supports timezone metadata. IDs are integer primary keys in this prototype.

## Entities

| Entity / table | Important fields | Meaning and handling |
|---|---|---|
| `User` / `users` | `id`, `email`, `display_name`, `password_hash`, `role`, `active` | Local account. `password_hash` stores a salted PBKDF2-HMAC-SHA256 verifier, never the submitted password. A user has one role string. |
| `System` / `systems` | `id`, `name`, `description`, `owner`, `created_at` | Institutional system catalogue entry. Seed examples are synthetic. |
| `Activity` / `activities` | `id`, `name`, `system_id`, `purpose`, `data_categories`, `data_subject_groups`, `collection_sources`, `asserted_ground`, `applicability_decision`, `applicability_note`, `owner`, `recipients`, `transfer_locations`, `retention_days`, `retention_trigger`, `deletion_method`, `includes_children_data`, `review_date`, `evidence`, `created_at` | Processing record. The system link is optional. Lists are JSON arrays to keep the student prototype's forms and exports simple. `asserted_ground` and applicability are documented user/reviewer assertions, not legal determinations. |
| `Notice` / `notices` | `id`, `title`, `version`, `purpose`, `body`, `published_at` | Immutable-by-workflow notice version. A repeated title/version pair is rejected. The text should be synthetic in demonstrations. |
| `ConsentEvent` / `consent_events` | `id`, `subject_ref`, `purpose`, `event`, `notice_id`, `occurred_at`, `propagation_status`, `note` | Append-only grant or withdrawal event. Effective state is derived from the latest event for a subject and purpose. Subject references must be synthetic. |
| `ConsentPropagation` / `consent_propagations` | `id`, `consent_event_id`, `target`, `status`, `attempts`, `note`, `updated_at` | Simulated downstream propagation outcome; no external processor is contacted. |
| `RightsRequest` / `rights_requests` | `id`, `requester_user_id`, `subject_ref`, `request_type`, `details`, `status`, `verification_status`, `assigned_to`, `deadline`, `decision`, `exception_reason`, `history`, `created_at` | Configurable request workflow. `history` is a JSON event snapshot for compatibility; detailed action rows are also stored separately. Deadlines are not automatically assigned. |
| `RequestAction` / `request_actions` | `id`, `rights_request_id`, `actor`, `action`, `note`, `details`, `occurred_at` | Append-style action record for assignment, verification, escalation, exception, decision, and notes. |
| `ReviewedDocument` / `reviewed_documents` | `id`, `filename`, `media_type`, `sha256`, `size_bytes`, `extracted_text`, `extraction`, `review_status`, `corrections`, `reviewed_by`, `review_note`, `created_at`, `updated_at` | Stores bounded extracted text and structured candidate evidence, not original upload bytes. `extraction` contains provider/model/prompt/schema metadata when returned by the adapter. Retention and deletion are explicit reviewer actions. |
| `Assessment` / `assessments` | `id`, `ruleset_version`, `evaluated_at`, `evaluated_by`, `activity_id`, `results` | Frozen finding snapshot with the rule IDs, outcomes, evidence references, and explanations used for that run. Historical results are not recomputed when rules change. |
| `AuditEvent` / `audit_events` | `id`, `actor`, `action`, `object_type`, `object_id`, `details`, `occurred_at` | Security and workflow event record. `actor` is a string so the record remains readable after account changes. Do not add secrets or unnecessary personal data to details. |

## Relationships and deliberate simplifications

- `System` has many `Activity` records; deleting a system leaves activities intact with a null system link.
- `Notice` can be referenced by many `ConsentEvent` records.
- A consent event can have multiple simulated propagation rows.
- `Activity` has many saved `Assessment` snapshots.
- A `User` may submit many rights requests; each request has many `RequestAction` rows.
- `User.role` is a single role column rather than separate `roles` and `user_roles` tables. This is sufficient for the current one-role prototype; multi-role assignment would need a migration.
- Data categories, recipients, collection sources, transfer locations, assessment results, action details, and corrections are JSON snapshots rather than normalized child tables. This is a documented scope choice, but it limits relational querying and should be revisited before production use.
- AI extraction metadata is embedded in `ReviewedDocument.extraction`; there is no separate `ai_extractions` table. The extraction output and review corrections are retained with the document review record.
- There is no separate `retention_policies` table: retention fields live on the processing activity because the current workflow models one policy summary per activity.

These simplifications are different from the fully normalized schema proposed in the original capstone prompt. They are visible in the ER diagram and should not be presented as separate normalized tables.

## Integrity and privacy notes

Foreign keys protect system, notice, request, propagation, assessment, and submitter relationships. Important changes write an audit record in the same request transaction. Demo identities and data are generated fiction. The app does not connect to institutional identity providers or source systems.
