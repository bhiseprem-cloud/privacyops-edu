# Entity relationship diagram

```mermaid
erDiagram
  SYSTEM ||--o{ ACTIVITY : contains
  NOTICE ||--o{ CONSENT_EVENT : referenced_by
  CONSENT_EVENT ||--o{ CONSENT_PROPAGATION : fans_out_to
  ACTIVITY ||--o{ ASSESSMENT : assessed_in
  USER ||--o{ RIGHTS_REQUEST : submits
  RIGHTS_REQUEST ||--o{ REQUEST_ACTION : records
  SYSTEM { int id PK; string name; string owner }
  ACTIVITY { int id PK; int system_id FK; string name; json data_categories; json data_subject_groups; json collection_sources; json recipients; json transfer_locations; int retention_days; string retention_trigger; string deletion_method; bool includes_children_data; json evidence }
  NOTICE { int id PK; string title; string version; string purpose }
  CONSENT_EVENT { int id PK; string subject_ref; string purpose; string event; int notice_id FK; string propagation_status }
  CONSENT_PROPAGATION { int id PK; int consent_event_id FK; string target; string status; int attempts; string note }
  RIGHTS_REQUEST { int id PK; int requester_user_id FK; string subject_ref; string request_type; string status; date deadline; string decision; string exception_reason; json history }
  REQUEST_ACTION { int id PK; int rights_request_id FK; string actor; string action; string note; json details; datetime occurred_at }
  REVIEWED_DOCUMENT { int id PK; string filename; string sha256; string review_status; json extraction; json corrections; text extracted_text }
  ASSESSMENT { int id PK; int activity_id FK; string ruleset_version; json results }
  USER { int id PK; string email; string role }
  AUDIT_EVENT { int id PK; string actor; string action; string object_type; string object_id }
```

Assessment and optional request-submitter links are enforced by foreign keys. `AuditEvent.actor` remains an email string rather than a user FK so log entries survive account changes.
