"""Deterministic efficiency checks: redundant tool usage."""

import json

from euler.trace_schema import Finding, StepType, Trace

DETECTOR_NAME = "efficiency"


def check_efficiency(trace: Trace) -> list[Finding]:
    findings: list[Finding] = []
    seen: dict[str, int] = {}
    for step in trace.steps:
        if step.type is not StepType.TOOL_CALL:
            continue
        key = f"{step.tool}:{json.dumps(step.input, sort_keys=True, default=str)}"
        if key in seen:
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Step {step.step_id} repeats the identical "
                    f"'{step.tool}' call from step {seen[key]}.",
                    error_step=step.step_id,
                )
            )
        else:
            seen[key] = step.step_id
    return findings
