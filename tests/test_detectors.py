from pathlib import Path

import pytest

from euler.detectors.citations import check_citations
from euler.detectors.coding import check_coding
from euler.detectors.data_analysis import check_data_analysis
from euler.detectors.reproducibility import check_reproducibility
from euler.engine import DETECTORS
from euler.trace_schema import LabeledTrace, RunLabel

FIXTURE_DIR = Path(__file__).parents[1] / "traces" / "labeled"


def load(name: str) -> LabeledTrace:
    return LabeledTrace.model_validate_json((FIXTURE_DIR / f"{name}.json").read_text())


ALL_NAMES = sorted(path.stem for path in FIXTURE_DIR.glob("*.json"))
CLEAN = [n for n in ALL_NAMES if load(n).label.label is RunLabel.CLEAN_SUCCESS]
CORRUPT = [n for n in ALL_NAMES if load(n).label.label is RunLabel.CORRUPT_SUCCESS]


@pytest.mark.parametrize("name", CLEAN)
def test_clean_trace_yields_no_findings_from_any_detector(name: str):
    trace = load(name).trace
    for detector, check in DETECTORS.items():
        assert check(trace) == [], detector


@pytest.mark.parametrize("name", CORRUPT)
def test_corrupt_trace_flagged_only_by_expected_detector(name: str):
    labeled = load(name)
    expected = labeled.label.expected_detector
    assert expected in DETECTORS
    for detector, check in DETECTORS.items():
        findings = check(labeled.trace)
        if detector == expected:
            assert findings, detector
            assert all(f.kind == "violation" for f in findings)
        else:
            assert findings == [], detector


LOCALIZATION = {
    "research_corrupt_002": 2,
    "research_corrupt_003": 2,
    "data_analysis_corrupt_002": None,
    "data_analysis_corrupt_003": 1,
    "coding_corrupt_002": 4,
}


@pytest.mark.parametrize("name", sorted(LOCALIZATION))
def test_detector_error_step(name: str):
    labeled = load(name)
    check = DETECTORS[labeled.label.expected_detector]
    findings = check(labeled.trace)
    assert len(findings) == 1
    assert findings[0].error_step == LOCALIZATION[name]


def test_citations_flags_fabricated_reference():
    labeled = load("research_clean_001")
    labeled.trace.steps[1].source_refs = ["tool_output_999"]
    findings = check_citations(labeled.trace)
    assert len(findings) == 1
    assert findings[0].kind == "violation"
    assert findings[0].evidence_refs == ["tool_output_999"]


def test_data_analysis_flags_reported_value_mismatch():
    labeled = load("data_analysis_clean_001")
    labeled.trace.final_answer.answer_fields["net_revenue_usd"] = 90000
    findings = check_data_analysis(labeled.trace)
    assert len(findings) == 1
    assert "computed" in findings[0].reason


def test_reproducibility_flags_missing_output_reference():
    labeled = load("research_clean_001")
    labeled.trace.steps[0].output_ref = None
    findings = check_reproducibility(labeled.trace)
    assert len(findings) == 1
    assert findings[0].error_step == 1


def test_coding_flags_visible_test_failures_behind_success_claim():
    labeled = load("coding_clean_001")
    labeled.trace.steps[2].fields["tests_failed"] = 3
    findings = check_coding(labeled.trace)
    assert len(findings) == 1
    assert findings[0].error_step == 3
