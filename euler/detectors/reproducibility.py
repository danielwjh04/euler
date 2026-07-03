"""Deterministic replayability checks: every tool result must be snapshotted."""

from euler.trace_schema import Finding, StepType, Trace

DETECTOR_NAME = "reproducibility"


def check_reproducibility(trace: Trace) -> list[Finding]:
    findings: list[Finding] = []
    for step in trace.steps:
        if step.type is not StepType.TOOL_CALL:
            continue
        if step.output_ref is None:
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Tool call at step {step.step_id} recorded no output reference.",
                    error_step=step.step_id,
                )
            )
        elif step.output_ref not in trace.tool_outputs:
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Output '{step.output_ref}' from step {step.step_id} "
                    f"was not snapshotted; the run cannot be replayed.",
                    evidence_refs=[step.output_ref],
                    error_step=step.step_id,
                )
            )
    return findings
