import pytest

from research.evaluate import predict_ai, predict_deterministic, read_csv, score_human_study
from research.generate_dataset import make_cases


def test_generated_corpus_has_balanced_core_and_challenge_scenarios():
    rows = make_cases()
    assert len(rows) == 120
    assert {row["case_type"] for row in rows} >= {
        "factorial_base",
        "inconsistent",
        "ambiguous",
        "injection",
        "negative_keyword",
    }
    for category in ("notice", "retention", "ground"):
        positive = sum(row[f"gold_{category}_evidence"] == "1" for row in rows[:96])
        assert positive == 48


def test_local_methods_emit_matched_case_ids_and_exact_quotes(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    monkeypatch.delenv("AI_API_KEY", raising=False)
    rows = make_cases()
    deterministic = [predict_deterministic(row) for row in rows]
    offline_mock = [predict_ai(row, "mock") for row in rows]
    assert {row["case_id"] for row in deterministic} == {row["case_id"] for row in offline_mock}
    for source, prediction in zip(rows, offline_mock):
        for category in ("notice", "retention", "ground"):
            quote = prediction[f"{category}_quote"]
            if prediction[f"{category}_label"] == "1":
                assert quote and quote in source["document_text"]


def test_comparative_scoring_refuses_incomplete_human_reference(tmp_path):
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    dataset = read_csv(root / "research" / "dataset.csv")
    with pytest.raises(ValueError, match="must be 0 or 1"):
        score_human_study(
            dataset,
            root / "research" / "annotations" / "adjudicated_REFERENCE.csv",
            tmp_path / "results.json",
        )
    assert not (tmp_path / "results.json").exists()
