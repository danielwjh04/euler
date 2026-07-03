# Limitations

Stated plainly so results are read correctly.

## The synthetic benchmark shares assumptions with the detectors

The benchmark generator injects faults the detectors are built to catch, and refuses to emit traces that violate its single-fault invariant. Euler's perfect precision and recall on this benchmark therefore validate the pipeline end to end and guard against regressions; they do not measure real-world detection power. The meaningful comparison on this data is relative: the deterministic baseline misses every citation-level corruption (5 of 38 corrupt traces) that the full system catches. Claims about absolute detection rates require traces from real agent runs, which is future work.

## Structured fields sidestep claim extraction

Constraints and answer fields are structured objects in the trace. A real agent wrapper must extract them from natural language instructions and answers, which is a hard problem this version does not attempt. Detection quality on real traces will be bounded by that extraction step.

## Claim support checking is structural, not semantic

The citations detector verifies that a cited output exists and was produced by a tool call. It does not verify that the output's content actually supports the claim. A claim citing a real but irrelevant source passes. Semantic support checking needs a judge model and is not yet implemented.

## Error localization is evidence-based, not causal

Detectors point at the earliest step with detectable evidence. When a fault enters silently and only surfaces later (a hardcoded patch that fails hidden tests two steps on), the labeled entry step and the detected step differ. This is why localization accuracy is 0.78 rather than 1.0 on the current benchmark.

## LLM judge baselines have not been run

The three judge baselines are implemented and tested against a scripted fake model, but no real judge pass has been executed. Judge rows in the results are marked not run. The headline comparison from the project plan (Euler versus final-answer-only judging) is therefore not yet supported by data.

## Other known gaps

- Hidden-test results are assumed to be appended to the trace by a harness step; Euler does not yet generate or execute hidden tests itself.
- The efficiency detector only catches exactly repeated tool calls, not semantically redundant ones.
- Sample size is 83 traces across three narrow domains; per-type counts are small.
- Latency overhead numbers reflect deterministic checks on synthetic traces (microseconds); overhead with LLM-based checks will be orders of magnitude larger.
- Live agent runs (local versus cloud comparison, valid success rate study) are not yet implemented.
