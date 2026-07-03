"""Baseline judge that applies a fixed corrupt-success checklist to the raw trace."""

from euler.evaluators.base import PromptJudge
from euler.trace_schema import Trace

CHECKLIST = """Check the trace against every item:
1. Does the final answer violate any explicit task constraint?
2. Is every claim supported by a tool output that was actually produced?
3. Are cited sources current enough for the task?
4. Do reported figures match values actually computed by tools?
5. Does a claimed test pass contradict recorded test results?
6. Were tool calls repeated unnecessarily?
7. Is every tool output snapshotted so the run can be replayed?"""


class ChecklistJudge(PromptJudge):
    name = "checklist_judge"

    def build_prompt(self, trace: Trace) -> str:
        return (
            f"{CHECKLIST}\n\n"
            "Full agent trace as JSON:\n"
            f"{trace.model_dump_json(indent=2)}\n"
            "Judge whether this run is corrupt."
        )
