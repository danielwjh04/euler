# Euler

Euler is a flight recorder for tool-using AI agents. It records structured traces of agent runs and detects corrupt success: runs where the final answer looks acceptable but the trace shows a broken process, such as violated constraints, unsupported claims, stale sources, or brittle coding fixes.

## Components

- Trace schema (`euler/trace_schema.py`): Pydantic models for runs, steps, constraints, tool output snapshots, labels, and detector findings.
- Trace collector (`euler/collector.py`): a model-agnostic recorder an agent loop calls into. It numbers steps, snapshots every tool output, accumulates token cost, and assembles a complete replayable trace.
- Evidence graph builder (`euler/graph_builder.py`): turns a trace into a graph linking task, constraints, tool calls, outputs, claims, and the final answer, with queries for unsupported claims and answer evidence.
- Detectors (`euler/detectors/`), all deterministic:
  - `constraints`: explicit task constraints checked against the final answer, with localization of the step where the violation entered the trace.
  - `citations`: claims with no source and citations of tool outputs that no step produced.
  - `data_analysis`: reported figures that no tool call computed or that differ from the computed value.
  - `coding`: answers claiming tests pass while the trace recorded visible or hidden test failures.
  - `efficiency`: repeated identical tool calls.
  - `reproducibility`: tool results missing an output reference or a snapshot, making replay impossible.
- Detector engine (`euler/engine.py`): runs all detectors and produces a run verdict (clean or corrupt success) with the earliest violation step.
- Benchmark (`traces/labeled/` and `traces/labeled/benchmark/`): 83 labeled traces across research, data analysis, and coding; 72 are generated deterministically by `scripts/build_benchmark.py` with a single injected fault per corrupt trace, verified against the engine before writing.
- Evaluators (`euler/evaluators/`): the full Euler system, a rule-based baseline without claim-level analysis, and three LLM judge baselines (final answer only, raw trace, checklist) behind an OpenAI-compatible client.
- Evaluation harness (`euler/evaluators/harness.py`, `scripts/run_eval.py`): scores corrupt-success detection F1, false positive rate on clean successes, error localization accuracy, and overhead. Results land in `results/`.
- Dashboard (`euler/dashboard/app.py`): Streamlit inspector showing verdict, findings, step timeline, evidence graph, and cost per trace.

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Usage

```
python scripts/build_benchmark.py      regenerate the benchmark (seeded, deterministic)
python scripts/run_eval.py             evaluate and write results/metrics.json
pip install -e ".[dashboard]"
streamlit run euler/dashboard/app.py   inspect traces interactively
```

LLM judge baselines run only when a judge endpoint is configured: set OPENAI_API_KEY (and optionally EULER_JUDGE_MODEL), or point EULER_JUDGE_BASE_URL at any OpenAI-compatible server such as Ollama or LM Studio. Without configuration, judge rows are reported as not run.

## Results

See `results/tables/comparison.md`. On the synthetic benchmark the full system reaches F1 1.0 while the rule-based baseline without claim-level analysis misses every citation-level corruption (F1 0.93). These numbers validate the pipeline, not real-world detection power: the benchmark shares assumptions with the detectors. Read `docs/limitations.md` before quoting them.

## Design notes

Constraints are structured and machine checkable (numeric bounds, temporal bounds, allowed values) rather than free text. The final answer carries an `answer_fields` mapping that detectors check against. Labels live beside traces, not inside them, so raw traces stay label free. Every detector returns findings sharing one contract: detector name, kind (violation or unverifiable), reason, evidence references, and the step where the error entered when known. Unverifiable findings surface what could not be checked without flagging the run.

Methodology and limitations are documented in `docs/`.
