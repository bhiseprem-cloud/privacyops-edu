"""Run matched-case candidate extraction; only adjudicated labels support study metrics."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from app.ai import (
    EXTRACTION_PROMPT_VERSION,
    EXTRACTION_SCHEMA_VERSION,
    analyze_document,
)
from app.rules import RULESET_VERSION

ROOT = Path(__file__).parent
CATEGORIES = ("notice", "retention", "ground")
GOLD_COLUMNS = {
    "notice": "gold_notice_evidence",
    "retention": "gold_retention_evidence",
    "ground": "gold_ground_evidence",
}
RULE_PATTERNS = {
    "notice": re.compile(r"purpose", re.I),
    "retention": re.compile(r"retain|retention|delete", re.I),
    "ground": re.compile(r"consent|withdraw|legitimate use", re.I),
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def split_spans(text: str):
    for match in re.finditer(r"[^\n.!?]+(?:[.!?]+|$)", text):
        quote = match.group().strip()
        if quote:
            start = text.find(quote, match.start(), match.end())
            yield quote, start


def blank_prediction(case_id: str, method: str) -> dict[str, str]:
    row = {"case_id": case_id, "method": method}
    for category in CATEGORIES:
        row[f"{category}_label"] = "0"
        row[f"{category}_quote"] = ""
    return row


def predict_deterministic(row: dict[str, str]) -> dict[str, str]:
    result = blank_prediction(row["case_id"], "deterministic_keyword")
    for quote, _ in split_spans(row["document_text"]):
        for category, pattern in RULE_PATTERNS.items():
            key = f"{category}_label"
            if result[key] == "0" and pattern.search(quote):
                result[key], result[f"{category}_quote"] = "1", quote[:500]
    return result


def predict_ai(row: dict[str, str], provider: str) -> dict[str, str]:
    previous = os.environ.get("AI_PROVIDER")
    os.environ["AI_PROVIDER"] = provider
    try:
        extracted = analyze_document(row["document_text"])
    finally:
        if previous is None:
            os.environ.pop("AI_PROVIDER", None)
        else:
            os.environ["AI_PROVIDER"] = previous
    result = blank_prediction(row["case_id"], f"ai_{provider}")
    for item in extracted.get("evidence", []):
        label = item.get("label")
        if label in CATEGORIES and result[f"{label}_label"] == "0":
            quote = item.get("quote", "")
            result[f"{label}_label"], result[f"{label}_quote"] = "1", quote[:500]
    return result


def metric(gold: list[int], predicted: list[int]) -> dict:
    tp = sum(g == 1 and p == 1 for g, p in zip(gold, predicted))
    fp = sum(g == 0 and p == 1 for g, p in zip(gold, predicted))
    fn = sum(g == 1 and p == 0 for g, p in zip(gold, predicted))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}


def bootstrap_f1_ci(gold: list[int], predicted: list[int], seed: int) -> list[float]:
    rng = random.Random(seed)
    scores = []
    size = len(gold)
    for _ in range(2000):
        indices = [rng.randrange(size) for _ in range(size)]
        scores.append(metric([gold[i] for i in indices], [predicted[i] for i in indices])["f1"])
    scores.sort()
    return [
        scores[int(0.025 * len(scores))],
        scores[min(int(0.975 * len(scores)), len(scores) - 1)],
    ]


def validate_annotation(case: dict, row: dict, label_key: str, quote_key: str) -> tuple[int, str]:
    value = row.get(label_key, "").strip()
    if value not in {"0", "1"}:
        raise ValueError(f"{case['case_id']}: {label_key} must be 0 or 1")
    quote = row.get(quote_key, "").strip()
    if value == "1" and (not quote or quote not in case["document_text"]):
        raise ValueError(f"{case['case_id']}: positive {label_key} needs an exact source quote")
    if value == "0" and quote:
        raise ValueError(f"{case['case_id']}: negative {label_key} must have an empty quote")
    return int(value), quote


def complete_annotation(path: Path, cases: dict[str, dict], kind: str) -> dict[str, dict]:
    rows = read_csv(path)
    found = {row["case_id"]: row for row in rows}
    if set(found) != set(cases):
        raise ValueError(f"{path.name}: expected exactly the {len(cases)} benchmark case IDs")
    for case_id, row in found.items():
        for category in CATEGORIES:
            label_key = f"{category}_label"
            quote_key = f"{category}_quote"
            validate_annotation(cases[case_id], row, label_key, quote_key)
    return found


def cohen_kappa(left: list[int], right: list[int]) -> float | None:
    if not left:
        return None
    observed = sum(a == b for a, b in zip(left, right)) / len(left)
    counts_left, counts_right = Counter(left), Counter(right)
    expected = sum((counts_left[v] / len(left)) * (counts_right[v] / len(right)) for v in (0, 1))
    return None if expected == 1 else (observed - expected) / (1 - expected)


def score_human_study(dataset: list[dict], reference_path: Path, output_path: Path) -> dict:
    cases = {row["case_id"]: row for row in dataset}
    reference = complete_annotation(reference_path, cases, "reference")
    methods: dict[str, dict[str, dict[str, str]]] = {}
    for method_file in (
        ROOT / "annotations" / "annotator_a_BLINDED.csv",
        ROOT / "annotations" / "annotator_b_BLINDED.csv",
    ):
        annotations = complete_annotation(method_file, cases, "manual")
        methods[method_file.stem] = annotations
    predictions = {}
    for method_file in (
        ROOT / "predictions_deterministic.csv",
        ROOT / "predictions_ai_mock.csv",
        ROOT / "predictions_ai_openai_compatible.csv",
    ):
        if method_file.exists():
            found = {row["case_id"]: row for row in read_csv(method_file)}
            if set(found) != set(cases):
                raise ValueError(f"{method_file.name}: prediction IDs do not match the corpus")
            predictions[method_file.stem] = found
    report = {
        "dataset_cases": len(dataset),
        "reference": str(reference_path.name),
        "study_claim": "Exploratory synthetic candidate-span comparison; not legal accuracy or compliance.",
        "methods": {},
        "inter_annotator": {},
    }
    for category in CATEGORIES:
        reference_values = [int(reference[row["case_id"]][f"{category}_label"]) for row in dataset]
        annotator_values = {}
        for annotator_name, annotation in methods.items():
            values = [int(annotation[row["case_id"]][f"{category}_label"]) for row in dataset]
            annotator_values[annotator_name] = values
            manual_metrics = metric(reference_values, values)
            manual_metrics["kappa_vs_adjudication"] = cohen_kappa(values, reference_values)
            manual_metrics["f1_ci_95_bootstrap"] = bootstrap_f1_ci(
                reference_values, values, 2601 + len(category)
            )
            manual_positives = sum(values)
            grounded_manual = sum(
                annotation[row["case_id"]][f"{category}_quote"] in row["document_text"]
                for row in dataset
                if annotation[row["case_id"]][f"{category}_label"] == "1"
            )
            manual_metrics["evidence_grounding_rate"] = (
                grounded_manual / manual_positives if manual_positives else 1.0
            )
            report["methods"].setdefault(annotator_name, {})[category] = manual_metrics
        left_name, right_name = list(annotator_values)
        left, right = annotator_values[left_name], annotator_values[right_name]
        report["inter_annotator"][category] = {
            "annotators": [left_name, right_name],
            "agreement": sum(a == b for a, b in zip(left, right)) / len(left),
            "cohen_kappa": cohen_kappa(left, right),
        }
        for method_name, predictions_by_id in predictions.items():
            predicted = [
                int(predictions_by_id[row["case_id"]][f"{category}_label"]) for row in dataset
            ]
            metrics = metric(reference_values, predicted)
            metrics["f1_ci_95_bootstrap"] = bootstrap_f1_ci(
                reference_values, predicted, 2601 + len(category)
            )
            grounded = sum(
                bool(predictions_by_id[row["case_id"]][f"{category}_quote"])
                and predictions_by_id[row["case_id"]][f"{category}_quote"] in row["document_text"]
                for row in dataset
                if predictions_by_id[row["case_id"]][f"{category}_label"] == "1"
            )
            positive_predictions = sum(value == 1 for value in predicted)
            metrics["evidence_grounding_rate"] = (
                grounded / positive_predictions if positive_predictions else 1.0
            )
            report["methods"].setdefault(method_name, {})[category] = metrics
    report["manual_time_seconds"] = {}
    for annotator_name, annotation in methods.items():
        try:
            durations = [float(annotation[row["case_id"]]["time_seconds"]) for row in dataset]
        except (KeyError, TypeError, ValueError):
            continue
        report["manual_time_seconds"][annotator_name] = {
            "total": sum(durations),
            "mean_per_case": statistics.mean(durations),
            "median_per_case": statistics.median(durations),
        }
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("mock", "openai_compatible"), default="mock")
    parser.add_argument(
        "--score",
        action="store_true",
        help="Score completed blinded annotations against the adjudicated reference",
    )
    args = parser.parse_args()
    dataset_path = ROOT / "dataset.csv"
    dataset = read_csv(dataset_path)
    if args.score:
        report = score_human_study(
            dataset,
            ROOT / "annotations" / "adjudicated_REFERENCE.csv",
            ROOT / "comparative_results.json",
        )
        print(json.dumps(report, indent=2))
        return
    if args.provider == "openai_compatible" and not os.getenv("AI_API_KEY"):
        raise SystemExit(
            "AI_API_KEY is not configured; no remote AI calls were made. Use --provider mock for offline pipeline checks."
        )
    deterministic = [predict_deterministic(row) for row in dataset]
    ai_rows = [predict_ai(row, args.provider) for row in dataset]
    fields = [
        "case_id",
        "method",
        *(f"{category}_{suffix}" for category in CATEGORIES for suffix in ("label", "quote")),
    ]
    for name, predictions in (
        ("predictions_deterministic.csv", deterministic),
        (f"predictions_ai_{args.provider}.csv", ai_rows),
    ):
        with (ROOT / name).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(predictions)
    manifest = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_cases": len(dataset),
        "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
        "provider": args.provider,
        "model": "local-deterministic-v1"
        if args.provider == "mock"
        else os.getenv("AI_MODEL", "gpt-4o-mini"),
        "prompt_version": EXTRACTION_PROMPT_VERSION,
        "schema_version": EXTRACTION_SCHEMA_VERSION,
        "ruleset_version": RULESET_VERSION,
        "provider_note": "mock is a deterministic offline adapter and is not a language model experiment"
        if args.provider == "mock"
        else "external provider invoked by explicit request",
        "manual_labels": "pending independent human annotation",
        "metrics": "not computed; adjudicated reference labels are incomplete",
    }
    (ROOT / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
