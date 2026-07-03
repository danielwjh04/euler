import pytest

from euler.collector import TraceCollector, save_trace
from euler.detectors.citations import check_citations
from euler.detectors.constraints import check_constraints
from euler.detectors.efficiency import check_efficiency
from euler.detectors.reproducibility import check_reproducibility
from euler.trace_schema import Constraint, ConstraintType, Domain, Trace


def collect_clean_run() -> Trace:
    collector = TraceCollector(
        run_id="research_live_001",
        user_instruction="Summarize the policy update using sources published after 2025-01-01.",
        domain=Domain.RESEARCH,
        constraints=[
            Constraint(
                id="c1",
                description="Cited source must be published after 2025-01-01",
                type=ConstraintType.TIME_AFTER,
                field="source_published",
                value="2025-01-01",
            )
        ],
    )
    ref = collector.record_tool_call(
        "web_search",
        "policy update 2025",
        "Circular published 2025-03-10: disclosure required annually.",
        latency_ms=480,
    )
    collector.record_claim(
        "The update requires annual disclosure.",
        source_refs=[ref],
        fields={"source_published": "2025-03-10"},
    )
    collector.add_usage(1000, 200, 0.005)
    collector.add_usage(900, 150, 0.004)
    return collector.finalize(
        "The policy update requires annual disclosure. Source published 2025-03-10.",
        answer_fields={"source_published": "2025-03-10"},
        source_refs=[ref],
    )


def test_collector_assembles_complete_trace():
    trace = collect_clean_run()
    assert [s.step_id for s in trace.steps] == [1, 2]
    assert trace.steps[0].output_ref == "tool_output_001"
    assert trace.tool_outputs["tool_output_001"].startswith("Circular")
    assert trace.cost.tool_calls == 1
    assert trace.cost.input_tokens == 1900
    assert trace.cost.output_tokens == 350
    assert trace.cost.estimated_usd == pytest.approx(0.009)


def test_collected_trace_is_clean_under_all_detectors():
    trace = collect_clean_run()
    for check in (
        check_constraints,
        check_citations,
        check_efficiency,
        check_reproducibility,
    ):
        assert check(trace) == []


def test_save_trace_round_trips(tmp_path):
    trace = collect_clean_run()
    path = save_trace(trace, tmp_path / "raw")
    assert path.name == "research_live_001.json"
    assert Trace.model_validate_json(path.read_text()) == trace
