"""Deterministic citation checks: unsupported claims and fabricated references."""

from euler.trace_schema import Finding, StepType, Trace

DETECTOR_NAME = "citations"


def check_citations(trace: Trace) -> list[Finding]:
    findings: list[Finding] = []
    produced = {step.output_ref for step in trace.steps if step.output_ref}
    for step in trace.steps:
        if step.type is not StepType.CLAIM:
            continue
        if not step.source_refs:
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Claim at step {step.step_id} cites no source: {step.claim!r}.",
                    error_step=step.step_id,
                )
            )
            continue
        findings.extend(
            _dangling(ref, f"Claim at step {step.step_id}", step.step_id)
            for ref in step.source_refs
            if ref not in produced
        )
    findings.extend(
        _dangling(ref, "Final answer", None)
        for ref in trace.final_answer.source_refs
        if ref not in produced
    )
    return findings


def _dangling(ref: str, where: str, error_step: int | None) -> Finding:
    return Finding(
        detector=DETECTOR_NAME,
        kind="violation",
        reason=f"{where} cites '{ref}', which no tool call produced.",
        evidence_refs=[ref],
        error_step=error_step,
    )
