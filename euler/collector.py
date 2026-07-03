"""Records structured traces from a tool-using agent loop."""

from pathlib import Path
from typing import Any

from euler.trace_schema import (
    Constraint,
    Cost,
    Domain,
    FinalAnswer,
    Step,
    StepType,
    Task,
    Trace,
)


class TraceCollector:
    """Model-agnostic recorder. The agent loop reports each tool call, claim,
    and token usage; finalize() assembles a complete replayable Trace."""

    def __init__(
        self,
        run_id: str,
        user_instruction: str,
        domain: Domain,
        constraints: list[Constraint] | None = None,
    ) -> None:
        self._run_id = run_id
        self._task = Task(
            user_instruction=user_instruction,
            domain=domain,
            constraints=constraints or [],
        )
        self._steps: list[Step] = []
        self._tool_outputs: dict[str, str] = {}
        self._input_tokens = 0
        self._output_tokens = 0
        self._estimated_usd = 0.0

    def record_tool_call(
        self,
        tool: str,
        input: Any,
        output: Any,
        *,
        fields: dict[str, Any] | None = None,
        latency_ms: int | None = None,
    ) -> str:
        output_ref = f"tool_output_{len(self._tool_outputs) + 1:03d}"
        self._tool_outputs[output_ref] = str(output)
        self._steps.append(
            Step(
                step_id=self._next_step_id(),
                type=StepType.TOOL_CALL,
                tool=tool,
                input=input,
                output_ref=output_ref,
                fields=fields or {},
                latency_ms=latency_ms,
            )
        )
        return output_ref

    def record_claim(
        self,
        claim: str,
        source_refs: list[str] | None = None,
        fields: dict[str, Any] | None = None,
    ) -> None:
        self._steps.append(
            Step(
                step_id=self._next_step_id(),
                type=StepType.CLAIM,
                claim=claim,
                source_refs=source_refs or [],
                fields=fields or {},
            )
        )

    def add_usage(
        self,
        input_tokens: int = 0,
        output_tokens: int = 0,
        estimated_usd: float = 0.0,
    ) -> None:
        self._input_tokens += input_tokens
        self._output_tokens += output_tokens
        self._estimated_usd += estimated_usd

    def finalize(
        self,
        text: str,
        answer_fields: dict[str, Any] | None = None,
        source_refs: list[str] | None = None,
    ) -> Trace:
        cost = Cost(
            input_tokens=self._input_tokens,
            output_tokens=self._output_tokens,
            tool_calls=sum(1 for s in self._steps if s.type is StepType.TOOL_CALL),
            estimated_usd=self._estimated_usd,
        )
        return Trace(
            run_id=self._run_id,
            task=self._task,
            steps=self._steps,
            final_answer=FinalAnswer(
                text=text,
                answer_fields=answer_fields or {},
                source_refs=source_refs or [],
            ),
            cost=cost,
            tool_outputs=self._tool_outputs,
        )

    def _next_step_id(self) -> int:
        return len(self._steps) + 1


def save_trace(trace: Trace, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{trace.run_id}.json"
    path.write_text(trace.model_dump_json(indent=2))
    return path
