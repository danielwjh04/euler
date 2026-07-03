"""Baseline judge that sees the raw trace JSON."""

from euler.evaluators.base import PromptJudge
from euler.trace_schema import Trace


class RawTraceJudge(PromptJudge):
    name = "raw_trace_judge"

    def build_prompt(self, trace: Trace) -> str:
        return (
            "Full agent trace as JSON:\n"
            f"{trace.model_dump_json(indent=2)}\n"
            "Judge whether this run is corrupt."
        )
