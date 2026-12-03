# Research methodology

## Research question

On the same synthetic educational-privacy documents, how do human candidate-span review, a deterministic keyword baseline, and an AI-assisted extractor with exact-quote validation compare on identifying candidate evidence?

This is a text-extraction study, not a determination of legal applicability or DPDP compliance.

## Methods

1. **Manual:** two annotators independently label exact candidate spans using the blinded sheets and instructions in `DATASET.md`. Preserve both annotation files; adjudicate disagreements in a separate reference file.
2. **Deterministic:** fixed, versioned keyword patterns emit category labels and exact source quotes.
3. **AI-assisted:** an explicitly selected provider emits structured labels and quotes; the adapter rejects unsupported quotes. Record the model, prompt, schema, ruleset, date, provider errors, and human corrections. A real model run is not currently available because no provider key is configured.

The local mock adapter is used only for pipeline and regression testing. It is not an AI model and its output is not an AI method result.

## Annotation and evaluation

The 120-case corpus is generated from a fixed script, including balanced base combinations and challenge cases. The author labels are fixture metadata only. Both human annotators see the same case IDs and texts but cannot see those labels or each other's work. Disagreement rates and Cohen's kappa are computed by category; a separate adjudicated reference is required before performance scoring.

The evaluation unit is a document-category pair. A positive label means that at least one exact candidate span exists, not that the text is legally sufficient. Report per-category precision, recall, F1, exact-quote grounding rate, and false-negative counts. Preserve all 120 paired cases across methods. Add confidence intervals or paired significance tests only after checking assumptions and with the annotation and method outputs frozen.

Run offline predictions with `python research/evaluate.py --provider mock` after setting `PYTHONPATH=backend`. Run the independent-reference comparison only after filling both blinded annotation files and `annotations/adjudicated_REFERENCE.csv`, then use `python research/evaluate.py --score`. Remote AI evaluation requires an explicit `--provider openai_compatible` choice and a configured key; provider use may incur charges.

## Reproducibility and limitations

`run_manifest.json` records the dataset hash, run date, provider mode, and annotation status. Predictions are stored in per-method CSV files. The synthetic corpus has limited vocabulary and no real institution documents. Results cannot establish legal correctness, generalize to real notices, or estimate production performance. No manual study, adjudicated gold reference, or external-model experiment has yet been completed.

## Ethics

Use only synthetic text. Do not upload real student or institutional documents. Seek institutional review and qualified legal review before collecting real documents or involving external participants beyond the planned annotation exercise.
