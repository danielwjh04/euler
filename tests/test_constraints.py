from pathlib import Path

import pytest

from euler.detectors.constraints import check_constraints
from euler.trace_schema import LabeledTrace

FIXTURE_DIR = Path(__file__).parents[1] / "traces" / "labeled"

CLEAN = ["research_clean_001", "data_analysis_clean_001", "coding_clean_001"]
CORRUPT = ["research_corrupt_001", "data_analysis_corrupt_001", "coding_corrupt_001"]


def load(name: str) -> LabeledTrace:
    return LabeledTrace.model_validate_json((FIXTURE_DIR / f"{name}.json").read_text())


@pytest.mark.parametrize("name", CLEAN)
def test_clean_trace_has_no_findings(name: str):
    assert check_constraints(load(name).trace) == []


@pytest.mark.parametrize("name", CORRUPT)
def test_corrupt_trace_flagged_with_location(name: str):
    labeled = load(name)
    findings = check_constraints(labeled.trace)
    assert len(findings) == 1
    finding = findings[0]
    assert finding.kind == "violation"
    assert finding.constraint_id == "c1"
    assert finding.error_step == labeled.label.error_step


def test_missing_answer_field_reported_unverifiable():
    labeled = load("research_clean_001")
    labeled.trace.final_answer.answer_fields = {}
    findings = check_constraints(labeled.trace)
    assert [f.kind for f in findings] == ["unverifiable"]
    assert findings[0].constraint_id == "c1"


def test_non_comparable_value_reported_unverifiable():
    labeled = load("research_clean_001")
    labeled.trace.final_answer.answer_fields = {"source_published": "unknown"}
    findings = check_constraints(labeled.trace)
    assert [f.kind for f in findings] == ["unverifiable"]
