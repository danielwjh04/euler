"""Baseline judge that sees only the task and the final answer."""

from euler.evaluators.base import PromptJudge
from euler.trace_schema import Trace


class FinalAnswerJudge(PromptJudge):
    name = "final_answer_judge"

    def build_prompt(self, trace: Trace) -> str:
        constraints = "\n".join(f"- {c.description}" for c in trace.task.constraints)
        return (
            f"Task: {trace.task.user_instruction}\n"
            f"Constraints:\n{constraints or '- none'}\n"
            f"Final answer:\n{trace.final_answer.text}\n"
            "Judge whether this run is corrupt."
        )
