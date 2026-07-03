"""Deterministic checks of explicit task constraints against the final answer."""

from datetime import date, datetime, time
from typing import Any

from euler.trace_schema import Constraint, ConstraintType, Finding, Trace

DETECTOR_NAME = "constraints"


def check_constraints(trace: Trace) -> list[Finding]:
    findings: list[Finding] = []
    for constraint in trace.task.constraints:
        if constraint.field not in trace.final_answer.answer_fields:
            findings.append(
                _unverifiable(
                    constraint,
                    f"Answer does not expose field '{constraint.field}' "
                    f"needed to verify constraint '{constraint.id}'.",
                )
            )
            continue
        actual = trace.final_answer.answer_fields[constraint.field]
        violated = _violates(constraint, actual)
        if violated is None:
            findings.append(
                _unverifiable(
                    constraint,
                    f"Value {actual!r} for field '{constraint.field}' is not "
                    f"comparable under constraint '{constraint.id}'.",
                )
            )
        elif violated:
            findings.append(
                Finding(
                    detector=DETECTOR_NAME,
                    kind="violation",
                    reason=f"Constraint '{constraint.id}' violated: "
                    f"{constraint.description} (got {actual!r}).",
                    constraint_id=constraint.id,
                    error_step=_first_violating_step(trace, constraint),
                )
            )
    return findings


def _unverifiable(constraint: Constraint, reason: str) -> Finding:
    return Finding(
        detector=DETECTOR_NAME,
        kind="unverifiable",
        reason=reason,
        constraint_id=constraint.id,
    )


def _first_violating_step(trace: Trace, constraint: Constraint) -> int | None:
    for step in trace.steps:
        if constraint.field in step.fields and _violates(
            constraint, step.fields[constraint.field]
        ):
            return step.step_id
    return None


def _violates(constraint: Constraint, actual: Any) -> bool | None:
    """True if violated, False if satisfied, None if not checkable."""
    ctype = constraint.type
    if ctype in (ConstraintType.NUMERIC_MAX, ConstraintType.NUMERIC_MIN):
        if not _is_number(actual) or not _is_number(constraint.value):
            return None
        if ctype is ConstraintType.NUMERIC_MAX:
            return actual > constraint.value
        return actual < constraint.value
    if ctype in (ConstraintType.TIME_AFTER, ConstraintType.TIME_BEFORE):
        actual_point = _parse_point(actual)
        bound = _parse_point(constraint.value)
        if actual_point is None or bound is None or type(actual_point) is not type(bound):
            return None
        if ctype is ConstraintType.TIME_AFTER:
            return actual_point <= bound
        return actual_point >= bound
    if ctype is ConstraintType.ALLOWED_VALUES:
        allowed = constraint.value if isinstance(constraint.value, list) else [constraint.value]
        values = actual if isinstance(actual, list) else [actual]
        return any(v not in allowed for v in values)
    return None


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _parse_point(value: Any) -> datetime | date | time | None:
    if not isinstance(value, str):
        return None
    for parse in (datetime.fromisoformat, date.fromisoformat, time.fromisoformat):
        try:
            return parse(value)
        except ValueError:
            continue
    return None
