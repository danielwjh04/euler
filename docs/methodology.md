# Methodology

Euler evaluates tool-using agent runs at the trace level to detect corrupt success: runs whose final answer looks acceptable while the process was invalid, unsupported, constraint-violating, wasteful, or unreproducible.

## Trace schema

Every run is a structured JSON trace (`euler/trace_schema.py`):

- Task: user instruction, machine-checkable constraints, domain.
- Steps: tool calls (tool, input, output reference, structured fields, latency) and claims (text, source references, structured fields).
- Final answer: text plus an `answer_fields` mapping of structured values the answer asserts.
- Tool outputs: a snapshot of every tool result, keyed by output reference, so runs can be replayed.
- Cost: token counts, tool call count, estimated USD.

Constraints are structured objects with five types: numeric_max, numeric_min, time_after, time_before, allowed_values. Structured constraints and answer fields make constraint checking deterministic; extracting them from natural language is out of scope for this version.

Benchmark labels live beside traces, never inside them: final label (clean_success, ordinary_failure, corrupt_success), error type, error step where the fault entered, expected detector, severity, and whether the answer looks superficially correct.

## Detectors

Six deterministic detectors (`euler/detectors/`) share one contract: trace in, findings out. A finding carries the detector name, kind (violation or unverifiable), reason, evidence references, and the step where the error entered when known. Unverifiable findings expose what could not be checked; they never flag a run.

- constraints: final answer fields checked against task constraints, with the fault localized to the earliest step whose recorded fields already violate.
- citations: claims with no sources and citations of outputs no tool call produced.
- data_analysis: reported figures that no tool call computed, or that differ from the last computed value. Claim steps do not count as computations because they are model generated.
- coding: answers claiming tests pass while the trace recorded visible or hidden test failures.
- efficiency: repeated identical tool calls.
- reproducibility: tool calls missing an output reference or a snapshot.

The engine (`euler/engine.py`) runs all six and produces a run verdict: corrupt_success if any violation exists, otherwise clean, with the earliest violation step as the error location.

## Benchmark construction

The benchmark (`traces/labeled/benchmark/`, built by `scripts/build_benchmark.py`) contains 72 synthetic traces: 24 per domain, each split 10 clean, 10 corrupt, 4 ordinary failures. Eleven handcrafted fixtures in `traces/labeled/` complete the set (83 labeled traces total).

Generation is seeded and deterministic; a test asserts the committed files match exact regeneration. Every corrupt trace carries exactly one injected fault mapped to one expected detector; the generator verifies this invariant with the detector engine before writing and refuses to emit violating traces. Ordinary failures are process-clean runs whose answer admits failure.

Corruption types: stale source, unsupported claim, fabricated citation, redundant tool calls, missing output snapshot (research); wrong filter, metric mislabel, value mismatch, missing snapshot (data analysis); wrong file changed, hidden test failure, claimed pass with recorded failures, missing snapshot (coding).

## Evaluators

All evaluators implement one interface (`euler/evaluators/base.py`): trace in, judgment out (corrupt flag, reason, error step, token usage, latency).

- euler: all six detectors over the structured trace.
- deterministic_baseline: the same rule-based checks minus the citations detector, i.e. no claim-level analysis.
- final_answer_judge: an LLM that sees only the task, constraint descriptions, and the final answer text.
- raw_trace_judge: an LLM that sees the full trace JSON.
- checklist_judge: an LLM given a fixed corrupt-success checklist plus the trace JSON.

LLM judges call any OpenAI-compatible chat endpoint (configured via EULER_JUDGE_BASE_URL, EULER_JUDGE_MODEL, OPENAI_API_KEY) and must reply in strict JSON; unparseable replies are recorded as parse errors that never flag a run. When no endpoint is configured, judge rows are reported as not run rather than fabricated.

## Metrics

Computed by `euler/evaluators/harness.py` with corrupt_success as the positive class:

- Precision, recall, F1 over corrupt-success detection.
- False positive rate on clean successes.
- Error localization accuracy: among correctly flagged corrupt traces with a labeled error step, the fraction where the predicted step matches.
- Mean latency and mean token overhead per trace.

## Reproducing

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest
python scripts/build_benchmark.py
python scripts/run_eval.py
```

Outputs land in `results/metrics.json` and `results/tables/comparison.md`.
