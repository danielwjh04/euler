"""Runs evaluators over all labeled traces and writes metrics and tables.

LLM judges run only when a judge endpoint is configured via OPENAI_API_KEY or
EULER_JUDGE_BASE_URL; otherwise they are reported as not run.
"""

import json
from collections import Counter
from pathlib import Path

from euler.evaluators.checklist_judge import ChecklistJudge
from euler.evaluators.deterministic_baseline import DeterministicBaseline
from euler.evaluators.euler_eval import EulerEvaluator
from euler.evaluators.final_answer_judge import FinalAnswerJudge
from euler.evaluators.harness import compute_metrics, run_benchmark
from euler.evaluators.llm_client import OpenAICompatClient, judge_configured
from euler.evaluators.raw_trace_judge import RawTraceJudge
from euler.trace_schema import LabeledTrace

ROOT = Path(__file__).parents[1]
LABELED_DIRS = [ROOT / "traces" / "labeled", ROOT / "traces" / "labeled" / "benchmark"]
RESULTS_DIR = ROOT / "results"

TABLE_COLUMNS = [
    ("precision", "Precision"),
    ("recall", "Recall"),
    ("f1", "F1"),
    ("false_positive_rate_clean", "FPR (clean)"),
    ("localization_accuracy", "Localization"),
    ("mean_latency_ms", "Latency (ms)"),
    ("mean_tokens", "Tokens"),
]


def load_labeled() -> list[LabeledTrace]:
    paths = [p for d in LABELED_DIRS for p in sorted(d.glob("*.json"))]
    return [LabeledTrace.model_validate_json(p.read_text()) for p in paths]


def build_evaluators() -> tuple[list, list[str]]:
    evaluators = [EulerEvaluator(), DeterministicBaseline()]
    judges = ["final_answer_judge", "raw_trace_judge", "checklist_judge"]
    if not judge_configured():
        return evaluators, judges
    client = OpenAICompatClient()
    evaluators += [FinalAnswerJudge(client), RawTraceJudge(client), ChecklistJudge(client)]
    return evaluators, []


def comparison_table(metrics: dict[str, dict], not_run: list[str]) -> str:
    header = "| Evaluator | " + " | ".join(title for _, title in TABLE_COLUMNS) + " |"
    divider = "|---" * (len(TABLE_COLUMNS) + 1) + "|"
    lines = [header, divider]
    for name, values in metrics.items():
        cells = [
            "n/a" if values[key] is None else str(values[key])
            for key, _ in TABLE_COLUMNS
        ]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    for name in not_run:
        lines.append(f"| {name} | " + " | ".join(["not run"] * len(TABLE_COLUMNS)) + " |")
    lines.append("")
    lines.append(
        "Deterministic evaluator scores on this synthetic benchmark validate the "
        "pipeline and guard against regressions; they do not measure real-world "
        "detection power. See docs/limitations.md."
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    labeled = load_labeled()
    evaluators, not_run = build_evaluators()
    results = run_benchmark(evaluators, labeled)
    metrics = {r.evaluator: compute_metrics(r, labeled) for r in results}
    label_counts = Counter(item.label.label.value for item in labeled)
    payload = {
        "n_traces": len(labeled),
        "labels": dict(sorted(label_counts.items())),
        "evaluators": metrics,
        "not_run": not_run,
    }
    (RESULTS_DIR / "tables").mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(payload, indent=2))
    (RESULTS_DIR / "tables" / "comparison.md").write_text(
        comparison_table(metrics, not_run)
    )
    print(f"Evaluated {len(labeled)} traces with {len(evaluators)} evaluators.")
    for name, values in metrics.items():
        print(f"  {name}: F1={values['f1']} FPR={values['false_positive_rate_clean']}")
    if not_run:
        print(f"  not run (no judge endpoint configured): {', '.join(not_run)}")


if __name__ == "__main__":
    main()
