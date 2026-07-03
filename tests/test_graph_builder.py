from pathlib import Path

import pytest

from euler.graph_builder import ANSWER_NODE, TASK_NODE, build_graph
from euler.trace_schema import LabeledTrace

FIXTURE_DIR = Path(__file__).parents[1] / "traces" / "labeled"
FIXTURE_PATHS = sorted(FIXTURE_DIR.glob("*.json"))


def load(name: str) -> LabeledTrace:
    return LabeledTrace.model_validate_json((FIXTURE_DIR / f"{name}.json").read_text())


@pytest.mark.parametrize("path", FIXTURE_PATHS, ids=lambda p: p.stem)
def test_graph_builds_with_unique_nodes(path: Path):
    labeled = LabeledTrace.model_validate_json(path.read_text())
    graph = build_graph(labeled.trace)
    node_ids = [node.id for node in graph.nodes]
    assert len(node_ids) == len(set(node_ids))
    for edge in graph.edges:
        assert edge.source in node_ids
        assert edge.target in node_ids


def test_graph_links_evidence_chain():
    graph = build_graph(load("research_clean_001").trace)
    assert graph.targets(TASK_NODE, "has_constraint") == ["constraint:c1"]
    assert graph.targets("step:1", "produced") == ["output:tool_output_001"]
    assert graph.targets("step:2", "cites") == ["output:tool_output_001"]
    assert graph.sources(ANSWER_NODE, "supports") == ["step:2"]
    assert graph.targets(ANSWER_NODE, "cites") == ["output:tool_output_001"]
    assert graph.unsupported_claims() == []


def test_graph_surfaces_unsupported_claim():
    graph = build_graph(load("research_corrupt_002").trace)
    assert graph.unsupported_claims() == ["step:2"]


def test_fabricated_reference_leaves_claim_unsupported():
    labeled = load("research_clean_001")
    labeled.trace.steps[1].source_refs = ["tool_output_999"]
    graph = build_graph(labeled.trace)
    assert graph.unsupported_claims() == ["step:2"]


def test_answer_evidence_maps_claims_to_outputs():
    graph = build_graph(load("research_clean_001").trace)
    assert graph.answer_evidence() == {
        ANSWER_NODE: ["output:tool_output_001"],
        "step:2": ["output:tool_output_001"],
    }
