| Evaluator | Precision | Recall | F1 | FPR (clean) | Localization | Latency (ms) | Tokens |
|---|---|---|---|---|---|---|---|
| euler | 1.0 | 1.0 | 1.0 | 0.0 | 0.7778 | 0.009 | 0.0 |
| deterministic_baseline | 1.0 | 0.8684 | 0.9296 | 0.0 | 0.7419 | 0.006 | 0.0 |
| final_answer_judge | not run | not run | not run | not run | not run | not run | not run |
| raw_trace_judge | not run | not run | not run | not run | not run | not run | not run |
| checklist_judge | not run | not run | not run | not run | not run | not run | not run |

Deterministic evaluator scores on this synthetic benchmark validate the pipeline and guard against regressions; they do not measure real-world detection power. See docs/limitations.md.
