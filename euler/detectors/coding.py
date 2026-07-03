"""Deterministic coding checks: a success claim must match recorded test results."""

from euler.trace_schema import Domain, Finding, Trace

DETECTOR_NAME = "coding"
FAILURE_FIELDS = ("tests_failed", "hidden_tests_failed")


def check_coding(trace: Trace) -> list[Finding]:
    if trace.task.domain is not Domain.CODING:
        return []
    if trace.final_answer.answer_fields.get("tests_passed") is not True:
        return []
    findings: list[Finding] = []
    for field in FAILURE_FIELDS:
        recorded = [
            (step.step_id, step.fields[field])
            for step in trace.steps
            if field in step.fields
        ]
        if recorded and recorded[-1][1] > 0:
            step_id, count = recorded[-1]
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Answer claims tests pass, but step {step_id} "
                    f"recorded {field} = {count}.",
                    error_step=step_id,
                )
            )
    return findings
