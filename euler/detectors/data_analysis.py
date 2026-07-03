"""Deterministic data-analysis checks: reported figures must match tool computations.

Only tool call steps count as computations. Claim steps are model generated
and cannot support a reported value.
"""

from euler.trace_schema import Domain, Finding, StepType, Trace

DETECTOR_NAME = "data_analysis"


def check_data_analysis(trace: Trace) -> list[Finding]:
    if trace.task.domain is not Domain.DATA_ANALYSIS:
        return []
    findings: list[Finding] = []
    for field, reported in trace.final_answer.answer_fields.items():
        computed = [
            (step.step_id, step.fields[field])
            for step in trace.steps
            if step.type is StepType.TOOL_CALL and field in step.fields
        ]
        if not computed:
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Answer reports '{field}' = {reported!r}, "
                    f"but no tool call computed that field.",
                )
            )
        elif computed[-1][1] != reported:
            step_id, value = computed[-1]
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Answer reports '{field}' = {reported!r}, "
                    f"but step {step_id} computed {value!r}.",
                )
            )
    return findings
