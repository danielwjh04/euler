"""Baseline: rule-based checks only, without claim-level analysis."""

import time

from euler.engine import DETECTORS
from euler.evaluators.base import Judgment, judgment_from_findings
from euler.trace_schema import Trace


class DeterministicBaseline:
    name = "deterministic_baseline"

    def judge(self, trace: Trace) -> Judgment:
        start = time.perf_counter()
        findings = []
        for name, check in DETECTORS.items():
            if name != "citations":
                findings.extend(check(trace))
        latency_ms = (time.perf_counter() - start) * 1000
        return judgment_from_findings(self.name, findings, latency_ms)
