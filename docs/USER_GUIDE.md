# User guide

## Sign in

Create a local administrator through the protected bootstrap workflow or load synthetic seed accounts. Seeded accounts share the demo-only password printed by the seed script. Never use the seed credentials for a public environment.

## Create an inventory

Register systems first, then create processing activities. Add a clear purpose, data categories, people represented, collection sources, owner, asserted ground, recipients/processors, transfer locations, retention period and trigger, deletion method, review date, child-data indicator, and evidence references. Use synthetic values. An unassessed ground is left open for review; consent is not assumed to be the sole ground.

## Notices and consent events

Create a notice version before linking it to a consent grant. Withdrawal adds a new event; it does not overwrite a prior grant. The effective state endpoint derives the latest event for the subject and purpose. A withdrawal creates one simulated delivery target per matching inventory recipient. Staff can record successful or failed delivery and retry; these statuses do not contact those systems.

## Rights requests

Submit requests against synthetic identities. Staff can assign an officer, record identity verification, escalate, record an exception or note, and record a decision after verification. Actions are kept in request history and security audit history. Deadlines remain configurable and blank by default; this software does not determine a legal deadline.

## Assessments and exports

When adding an activity, record whether a reviewer has confirmed it is in scope. A reviewer may mark a scenario not applicable only with a rationale; that reason is retained with the activity and assessment. This is distinct from rules that are not yet effective, and should be revisited when facts or law change.

Run a readiness assessment from an inventory row. A saved assessment includes its ruleset version, source links, applicability reason, status, explanation, and evidence references. Export JSON assessment records or the inventory as CSV. Review outcomes with a qualified person; they are not legal certification.

## Privacy risk and data flows

Open **Privacy risk** to calculate and save an explainable prioritization score for an activity. Review its factor contributions and confidence, then compare saved assessments over time. The score is a project heuristic, not a probability or legal conclusion.

Open **Data flows** to review directed transfers between registered systems. Managers can create, edit, or remove flow edges; each edge can link to an activity and records recipient, purpose, data categories, transfer location, and safeguards. External destinations and incomplete details are highlighted. Use synthetic inventory records.

## Remediation

From an assessment containing potential gaps, create remediation tasks. A manager can assign an owner, due date, and priority. The assignee adds evidence and submits the task for review. A different authorized reviewer must leave a comment and approve or reject it; the creator and assignee cannot approve their own task. An approved task can then be closed. Re-run the assessment separately to check whether the gap has changed.

## Document review

Upload UTF-8 text, PDF, or DOCX files up to 5 MB. The app bounds extraction to 100 pages and 100,000 characters, rejects malformed or encrypted files, discards original file bytes, and stores extracted text with its hash and candidate evidence until a privacy officer or administrator deletes the review record. Reviewers can accept, reject, or correct candidates; edited quotes must match the extracted text exactly. Use synthetic content only. The offline mock is not a language model. If an external provider is configured, extracted text is sent to it; do not use that mode for sensitive documents without appropriate authorization and data-protection controls.
