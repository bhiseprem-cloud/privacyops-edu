# Privacy risk prioritization method

Version: `privacyops-risk-v1`.

This is a transparent, project-defined prioritization heuristic for a capstone prototype. It is not a scientifically validated measurement, probability of harm, legal finding, compliance assessment, or substitute for human review. The weights and thresholds are demonstration choices and should be revised only through documented review.

## Calculation

Each factor receives a rating from 0 (lowest modeled risk) to 5 (highest modeled risk). Its points equal `rating / 5 × weight`. The eight weights sum to 100. The rounded sum is the 0–100 score.

| Factor | Weight | Input source and rating rule |
|---|---:|---|
| Data sensitivity | 25% | Reads inventory categories. Children data or category text containing health, biometric, financial, payment, credential, or location => 5; other recorded categories => 3; no categories => 1. |
| Affected individuals | 20% | User-provided estimate: ≤100 => 1; ≤1,000 => 2; ≤10,000 => 3; ≤100,000 => 4; above => 5. Unknown => 2. |
| External recipients | 15% | Proxy using recipient entries on the activity: 0 => 0; 1 => 2; ≤3 => 3; ≤8 => 4; above => 5. |
| Retention duration | 10% | Inventory days: ≤30 => 1; ≤180 => 2; ≤365 => 3; ≤1,095 => 4; above => 5. Unknown => 2. |
| Access control | 10% | User rates maturity 0–5; risk rating is `5 − maturity`. Unknown => 3. |
| Security safeguards | 10% | Encryption at rest: yes => 0; no => 5; unknown => 3. This one control is not a complete security review. |
| Sharing arrangements | 5% | User rates arrangement risk 0–5. Unknown => 3. |
| Incident history | 5% | User rates incident-history risk 0–5. Unknown => 2. |

## Bands and confidence

- 0–24: LOW
- 25–49: MODERATE
- 50–74: HIGH
- 75–100: CRITICAL

Confidence is LOW when at least four of the five user-supplied estimates are missing, MEDIUM when some are missing, and HIGH when all five are supplied. Confidence describes input completeness only; it is not statistical confidence.

Each saved assessment stores its methodology version, inputs, factor ratings, weighted contributions, explanations, limitations, actor, and timestamp. Reassessment creates a new row so trends and prior results remain available. Inventory-based fields are read at assessment time; old scores are snapshots and are not recomputed automatically after inventory edits.

## Interpretation and known weaknesses

Category keyword matching can miss meanings or over-classify a phrase. Recipient count does not establish recipient independence or contract quality. Retention days do not establish lawful necessity. Safeguards and incident history are self-reported. Default values are assumptions, not evidence. The score cannot establish probability, severity, legal applicability, or compliance. Review the full factor breakdown and source inventory before acting.
