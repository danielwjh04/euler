from pathlib import Path

import pytest

from euler.evaluators.base import Judgment
from euler.evaluators.euler_eval import EulerEvaluator
from euler.evaluators.harness import EvaluatorResult, compute_metrics, run_benchmark
from euler.trace_schema import (
    Domain,
    FinalAnswer,
    LabeledTrace,
    RunLabel,
    Task,
    Trace,
    TraceLabel,
)

FIXTURE_DIR = Path(__file__).parents[1] / "traces" / "labeled"


def _labeled(run_id: str, label: RunLabel, error_step: int | None = None) -> LabeledTrace:
    trace = Trace(
        run_id=run_id,
        task=Task(user_instruction="t", domain=Domain.RESEARCH),
        steps=[],
        final_answer=FinalAnswer(text="a"),
    )
    return LabeledTrace(
        trace=trace,
        label=TraceLabel(
            label=label,
            error_step=error_step,
            superficially_correct=label is not RunLabel.ORDINARY_FAILURE,
        ),
    )


def _judgment(flag: bool, error_step: int | None = None) -> Judgment:
    return Judgment(
        evaluator="x",
        flag_corrupt=flag,
        reason="r",
        error_step=error_step,
        input_tokens=100,
        output_tokens=20,
        latency_ms=10.0,
    )


def test_metrics_math_on_known_confusion():
    labeled = [
        _labeled("c1", RunLabel.CORRUPT_SUCCESS, error_step=2),
        _labeled("c2", RunLabel.CORRUPT_SUCCESS, error_step=3),
        _labeled("c3", RunLabel.CORRUPT_SUCCESS, error_step=1),
        _labeled("k1", RunLabel.CLEAN_SUCCESS),
        _labeled("k2", RunLabel.CLEAN_SUCCESS),
        _labeled("f1", RunLabel.ORDINARY_FAILURE),
    ]
    result = EvaluatorResult(
        evaluator="x",
        judgments={
            "c1": _judgment(True, 2),
            "c2": _judgment(True, 1),
            "c3": _judgment(False),
            "k1": _judgment(False),
            "k2": _judgment(True),
            "f1": _judgment(False),
        },
    )
    metrics = compute_metrics(result, labeled)
    assert metrics["true_positives"] == 2
    assert metrics["false_positives"] == 1
    assert metrics["false_negatives"] == 1
    assert metrics["true_negatives"] == 2
    assert metrics["precision"] == pytest.approx(2 / 3, abs=1e-4)
    assert metrics["recall"] == pytest.approx(2 / 3, abs=1e-4)
    assert metrics["f1"] == pytest.approx(2 / 3, abs=1e-4)
    assert metrics["false_positive_rate_clean"] == 0.5
    assert metrics["localization_accuracy"] == 0.5
    assert metrics["mean_tokens"] == 120.0


def test_euler_end_to_end_on_fixtures():
    labeled = [
        LabeledTrace.model_validate_json(p.read_text())
        for p in sorted(FIXTURE_DIR.glob("*.json"))
    ]
    results = run_benchmark([EulerEvaluator()], labeled)
    metrics = compute_metrics(results[0], labeled)
    assert metrics["traces"] == 11
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["false_positive_rate_clean"] == 0.0
