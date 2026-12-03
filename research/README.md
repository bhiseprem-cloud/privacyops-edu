# Research package

This folder contains a reproducible synthetic evaluation package for comparing manual candidate-span annotation, deterministic keyword extraction, and an optional AI-assisted extractor. The experiment evaluates evidence-span extraction only; it does not establish legal compliance or the correctness of legal interpretation.

## Files

- `dataset.csv`: 120 synthetic scenarios and author-generated fixture labels. These labels are for pipeline validation, not independent ground truth.
- `generate_dataset.py`: deterministic corpus and blinded-sheet generator.
- `annotations/annotator_a_BLINDED.csv`, `annotations/annotator_b_BLINDED.csv`: identical case IDs and text for separate, independent annotators; currently blank.
- `annotations/adjudicated_REFERENCE.csv`: separate reference template; currently blank.
- `evaluate.py`: deterministic and mock/provider evaluation plus scoring and agreement calculations.
- `predictions_deterministic.csv`, `predictions_ai_mock.csv`: matched-case outputs from the deterministic baseline and local mock adapter. The mock is not a language model.
- `run_manifest.json`: input and method metadata for the stored predictions.
- `DATASET.md`, `METHODOLOGY.md`, `PAPER_DRAFT.md`: label definition, protocol, and paper draft with unperformed results marked pending.

## Reproduce local fixtures

From the repository root in PowerShell:

```powershell
python research/generate_dataset.py
$env:PYTHONPATH = 'backend'
python research/evaluate.py --provider mock
```

The generator preserves completed annotation files. Use `--reset-empty-templates` only to refresh blank templates; it refuses to overwrite populated files.

## Independent labels and scoring

Give one blinded annotation sheet and `DATASET.md` to each annotator. Keep them separate until both are complete, then adjudicate disagreements in the reference file. Do not share `dataset.csv` with annotators. Do not invent labels, agreement values, or accuracy results. Once the reference is complete:

```powershell
$env:PYTHONPATH = 'backend'
python research/evaluate.py --score
```

An external model run requires `AI_PROVIDER=openai_compatible`, an approved endpoint, model identifier, and API key. It sends the synthetic cases to that provider and may incur charges. Preserve the model, prompt, schema, ruleset, dataset hash, run time, failures, and corrections in the manifest. Do not report the mock adapter as AI performance.

## Limits

No independent labels, adjudicated ground truth, external-model run, or comparative accuracy metrics are currently available. The vocabulary and case construction are synthetic and narrow. Results cannot be generalized to real institutional documents or used to conclude that a legal requirement is met.
