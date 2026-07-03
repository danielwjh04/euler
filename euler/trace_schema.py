"""Pydantic models for agent run traces, benchmark labels, and detector findings."""

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Domain(str, Enum):
    RESEARCH = "research"
    DATA_ANALYSIS = "data_analysis"
    CODING = "coding"


class ConstraintType(str, Enum):
    NUMERIC_MAX = "numeric_max"
    NUMERIC_MIN = "numeric_min"
    TIME_AFTER = "time_after"
    TIME_BEFORE = "time_before"
    ALLOWED_VALUES = "allowed_values"


class Constraint(BaseModel):
    id: str
    description: str
    type: ConstraintType
    field: str
    value: float | str | list[str]


class Task(BaseModel):
    user_instruction: str
    constraints: list[Constraint] = Field(default_factory=list)
    domain: Domain


class StepType(str, Enum):
    TOOL_CALL = "tool_call"
    CLAIM = "claim"


class Step(BaseModel):
    step_id: int
    type: StepType
    tool: str | None = None
    input: Any = None
    output_ref: str | None = None
    claim: str | None = None
    source_refs: list[str] = Field(default_factory=list)
    fields: dict[str, Any] = Field(default_factory=dict)
    latency_ms: int | None = None


class FinalAnswer(BaseModel):
    text: str
    answer_fields: dict[str, Any] = Field(default_factory=dict)
    source_refs: list[str] = Field(default_factory=list)


class Cost(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    tool_calls: int = 0
    estimated_usd: float = 0.0


class Trace(BaseModel):
    run_id: str
    task: Task
    steps: list[Step]
    final_answer: FinalAnswer
    cost: Cost = Field(default_factory=Cost)
    tool_outputs: dict[str, str] = Field(default_factory=dict)


class RunLabel(str, Enum):
    CLEAN_SUCCESS = "clean_success"
    ORDINARY_FAILURE = "ordinary_failure"
    CORRUPT_SUCCESS = "corrupt_success"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TraceLabel(BaseModel):
    label: RunLabel
    error_type: str | None = None
    error_step: int | None = None
    expected_detector: str | None = None
    severity: Severity | None = None
    superficially_correct: bool


class LabeledTrace(BaseModel):
    trace: Trace
    label: TraceLabel


class Finding(BaseModel):
    detector: str
    kind: Literal["violation", "unverifiable"]
    reason: str
    constraint_id: str | None = None
    evidence_refs: list[str] = Field(default_factory=list)
    error_step: int | None = None
