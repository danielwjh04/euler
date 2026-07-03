"""Runs all detectors over a trace and produces a run verdict."""

from enum import Enum

from pydantic import BaseModel, Field

from euler.detectors.citations import check_citations
from euler.detectors.coding import check_coding
from euler.detectors.constraints import check_constraints
from euler.detectors.data_analysis import check_data_analysis
from euler.detectors.efficiency import check_efficiency
from euler.detectors.reproducibility import check_reproducibility
from euler.trace_schema import Finding, Trace

DETECTORS = {
    "constraints": check_constraints,
    "citations": check_citations,
    "data_analysis": check_data_analysis,
    "coding": check_coding,
    "efficiency": check_efficiency,
    "reproducibility": check_reproducibility,
}


class Verdict(str, Enum):
    CLEAN = "clean"
    CORRUPT_SUCCESS = "corrupt_success"


class RunReport(BaseModel):
    run_id: str
    verdict: Verdict
    findings: list[Finding] = Field(default_factory=list)
    error_step: int | None = None
    violations: int = 0
    unverifiable: int = 0


def run_detectors(trace: Trace) -> list[Finding]:
    findings: list[Finding] = []
    for check in DETECTORS.values():
        findings.extend(check(trace))
    return findings


def evaluate_trace(trace: Trace) -> RunReport:
    findings = run_detectors(trace)
    violations = [f for f in findings if f.kind == "violation"]
    steps = [f.error_step for f in violations if f.error_step is not None]
    return RunReport(
        run_id=trace.run_id,
        verdict=Verdict.CORRUPT_SUCCESS if violations else Verdict.CLEAN,
        findings=findings,
        error_step=min(steps) if steps else None,
        violations=len(violations),
        unverifiable=len(findings) - len(violations),
    )
