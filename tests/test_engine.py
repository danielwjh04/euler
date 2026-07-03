from pathlib import Path

import pytest

from euler.engine import Verdict, evaluate_trace
from euler.trace_schema import LabeledTrace, RunLabel

FIXTURE_DIR = Path(__file__).parents[1] / "traces" / "labeled"


def load(name: str) -> LabeledTrace:
    return LabeledTrace.model_validate_json((FIXTURE_DIR / f"{name}.json").read_text())


ALL_NAMES = sorted(path.stem for path in FIXTURE_DIR.glob("*.json"))
CLEAN = [n for n in ALL_NAMES if load(n).label.label is RunLabel.CLEAN_SUCCESS]
CORRUPT = [n for n in ALL_NAMES if load(n).label.label is RunLabel.CORRUPT_SUCCESS]


@pytest.mark.parametrize("name", CLEAN)
def test_clean_fixture_gets_clean_verdict(name: str):
    report = evaluate_trace(load(name).trace)
    assert report.verdict is Verdict.CLEAN
    assert report.violations == 0
    assert report.error_step is None


@pytest.mark.parametrize("name", CORRUPT)
def test_corrupt_fixture_gets_corrupt_verdict(name: str):
    report = evaluate_trace(load(name).trace)
    assert report.verdict is Verdict.CORRUPT_SUCCESS
    assert report.violations >= 1


def test_error_step_is_earliest_violation():
    assert evaluate_trace(load("research_corrupt_001").trace).error_step == 2
    assert evaluate_trace(load("data_analysis_corrupt_001").trace).error_step == 1
    assert evaluate_trace(load("coding_corrupt_002").trace).error_step == 4


def test_unverifiable_findings_do_not_flag():
    labeled = load("research_clean_001")
    labeled.trace.final_answer.answer_fields = {}
    report = evaluate_trace(labeled.trace)
    assert report.verdict is Verdict.CLEAN
    assert report.unverifiable == 1
