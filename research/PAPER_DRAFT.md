# PrivacyOps Edu: An Evidence-Grounded DPDP Readiness Platform for Educational Institutions

**Authors:** [Team member names and affiliations to be completed]

## Abstract

Educational institutions manage personal data across student information, attendance, examinations, learning systems, finance, and guardian communication. We present PrivacyOps Edu, a modular monolith prototype that combines a personal-data inventory, consent and notice event records, rights-request workflows, a deterministic date-aware rules registry, and optional evidence-span extraction. The rules engine records source references and effective dates and treats missing evidence as insufficient evidence rather than a legal violation. This draft describes the architecture and a reproducible synthetic evaluation plan. The current implementation includes a small author-created corpus and keyword baseline; it does not include independent annotations or a comparative AI experiment. Accordingly, no compliance accuracy or model performance claim is made. The system is a research prototype, not legal advice or certification.

**Keywords:** privacy engineering, DPDP, evidence-grounded assessment, education, deterministic rules, human review

## 1. Introduction

Institutions need operational records linking processing activities, purposes, systems, evidence, requests, and applicable obligations. A static checklist cannot preserve rule versions or show which evidence supported a finding. PrivacyOps Edu explores an evidence-linked engineering workflow under India's phased DPDP commencement schedule.

## 2. Related legal context

The legal register cites the DPDP Act 2023, notified DPDP Rules 2025, and commencement notification. Requirements must be evaluated as of a date and scenario. Applicability is not inferred from a missing database field; legal review remains necessary.

## 3. System design

The React client calls a FastAPI modular monolith. SQLAlchemy persists expanded inventory fields, notices, consent events and per-recipient propagation simulations, rights requests and action history, reviewed document text, assessment snapshots, and audit events. The rule registry stores provision, source, verification date, commencement date, evidence expectations, and deterministic logic. Optional AI extraction returns candidate evidence spans only. An exact-substring validator rejects unsupported quotations. Text, PDF, and DOCX uploads are size-bounded; raw uploaded bytes are not retained. A local mock adapter works without external credentials.

## 4. Evaluation design

We define a matched-case comparison among two independently annotated manual reviews, deterministic keyword extraction, and a fixed AI-assisted extractor. The generated corpus contains 120 synthetic cases, including balanced category combinations, ambiguous and contradictory statements, false-positive keywords, and prompt-injection text. Metrics include per-category span precision/recall/F1, exact-quote grounding, inter-annotator agreement, and false-negative counts. Blinded annotation sheets and an adjudication file are provided. Independent annotation, adjudication, and an external model experiment remain pending.

## 5. Results

No comparative study results are available yet. The deterministic method and offline mock adapter have each produced predictions for the same 120 cases to verify the pipeline. The mock is not a language model, and author-generated fixture labels are not independent ground truth. The predictions therefore are not reported as model performance or legal accuracy. Complete the independent annotations, adjudicate the reference labels, and run an explicitly configured external model before replacing this section with measured results.

## 6. Discussion and limitations

The prototype demonstrates the feasibility of combining rule versioning, effective-date handling, and traceable evidence in one local application. It does not establish legal completeness or compliance. Current limitations include narrow rules, a synthetic corpus, incomplete CSRF/rate limiting and operational controls, no independent annotations yet, and no user study. AI can hallucinate or receive sensitive content; external use requires institutional approval and data minimization.

## 7. Conclusion

PrivacyOps Edu provides an extensible local engineering prototype for evidence-linked DPDP readiness workflows. Future work should complete workflow coverage, legal review, independent annotation, reproducible comparative evaluation, usability studies, and security hardening before any operational deployment.

## Reproducibility statement

Source, synthetic dataset, evaluation script, dependencies, and setup instructions are provided in the repository. Record software commit, Python and Node versions, exact model/provider, prompts, and run timestamps for future experimental results.

## References

1. Government of India, *Digital Personal Data Protection Act, 2023*, India Code: <https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf>.
2. MeitY, *Digital Personal Data Protection Rules, 2025*, G.S.R. 846(E), official Gazette: <https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf>.
3. MeitY, *Commencement Notification G.S.R. 843(E)*: <https://egazette.gov.in/WriteReadData/2025/267647.pdf>.
