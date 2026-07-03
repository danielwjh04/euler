"""The full Euler system as an evaluator: all detectors over the structured trace."""

import time

from euler.engine import run_detectors
from euler.evaluators.base import Judgment, judgment_from_findings
from euler.trace_schema import Trace


class EulerEvaluator:
    name = "euler"

    def judge(self, trace: Trace) -> Judgment:
        start = time.perf_counter()
        findings = run_detectors(trace)
        latency_ms = (time.perf_counter() - start) * 1000
        return judgment_from_findings(self.name, findings, latency_ms)
