# Suggested team work allocation

For a three-student, 16-week capstone. This is a proposal, not a claim about actual individual contributions; record actual work in `TEAM_CONTRIBUTIONS_TEMPLATE.md`.

| Student | Primary ownership | Shared interfaces and review |
|---|---|---|
| Student 1 | React/TypeScript dashboard, accessible data-flow visualization, responsive workflows, frontend tests | Agree API contracts with Student 2; review empty/error/loading states and keyboard access. |
| Student 2 | FastAPI, SQLAlchemy/Alembic, authentication/authorization, workflow APIs, integration tests | Publish schema/API changes early; review transactions, constraints, migrations, and role enforcement. |
| Student 3 | Rules and risk methodology, document evidence pipeline, security review, research dataset/evaluation, legal source register | Keep claims evidence-grounded; review security and applicability boundaries with the team. |

## Coordination

- One shared API contract in `docs/API.md`; update it with each endpoint and migration.
- Weekly integration build and a short review of security, evidence quality, tests, and documentation.
- Pair-review every migration and authorization change.
- Keep work in small branches/commits and resolve integration conflicts in the weekly checkpoint.
- Rotate demo ownership so all students can explain the architecture, limitations, and their own contribution.
- Do not split responsibility in a way that leaves tests, migrations, or integration unowned.
