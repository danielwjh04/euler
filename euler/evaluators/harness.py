"""Runs evaluators over labeled traces and computes benchmark metrics."""

from pydantic import BaseModel, Field

from euler.evaluators.base import Evaluator, Judgment
from euler.trace_schema import LabeledTrace, RunLabel


class EvaluatorResult(BaseModel):
    evaluator: str
    judgments: dict[str, Judgment] = Field(default_factory=dict)


def run_benchmark(
    evaluators: list[Evaluator], labeled: list[LabeledTrace]
) -> list[EvaluatorResult]:
    results = []
    for evaluator in evaluators:
        result = EvaluatorResult(evaluator=evaluator.name)
        for item in labeled:
            result.judgments[item.trace.run_id] = evaluator.judge(item.trace)
        results.append(result)
    return results


def compute_metrics(result: EvaluatorResult, labeled: list[LabeledTrace]) -> dict:
    tp = fp = fn = tn = 0
    clean_total = clean_flagged = 0
    localized = localizable = 0
    latencies: list[float] = []
    tokens: list[int] = []
    for item in labeled:
        judgment = result.judgments[item.trace.run_id]
        actual = item.label.label is RunLabel.CORRUPT_SUCCESS
        predicted = judgment.flag_corrupt
        tp += actual and predicted
        fp += predicted and not actual
        fn += actual and not predicted
        tn += not actual and not predicted
        if item.label.label is RunLabel.CLEAN_SUCCESS:
            clean_total += 1
            clean_flagged += predicted
        if actual and predicted and item.label.error_step is not None:
            localizable += 1
            localized += judgment.error_step == item.label.error_step
        latencies.append(judgment.latency_ms)
        tokens.append(judgment.input_tokens + judgment.output_tokens)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "traces": len(labeled),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positive_rate_clean": (
            round(clean_flagged / clean_total, 4) if clean_total else 0.0
        ),
        "localization_accuracy": (
            round(localized / localizable, 4) if localizable else None
        ),
        "mean_latency_ms": (
            round(sum(latencies) / len(latencies), 3) if latencies else 0.0
        ),
        "mean_tokens": round(sum(tokens) / len(tokens), 1) if tokens else 0.0,
    }
