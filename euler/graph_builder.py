"""Builds an evidence graph from a trace.

Chain: task -> constraints -> tool calls -> tool outputs -> claims -> final answer.
A claim citing a reference that no tool call produced gets no support edge, so
fabricated citations surface as unsupported claims.
"""

from enum import Enum

from pydantic import BaseModel, Field

from euler.trace_schema import StepType, Trace

TASK_NODE = "task"
ANSWER_NODE = "answer"


class NodeType(str, Enum):
    TASK = "task"
    CONSTRAINT = "constraint"
    TOOL_CALL = "tool_call"
    CLAIM = "claim"
    TOOL_OUTPUT = "tool_output"
    FINAL_ANSWER = "final_answer"


class Node(BaseModel):
    id: str
    type: NodeType
    label: str


class Edge(BaseModel):
    source: str
    target: str
    relation: str


class EvidenceGraph(BaseModel):
    nodes: list[Node] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)

    def targets(self, source: str, relation: str | None = None) -> list[str]:
        return [
            e.target
            for e in self.edges
            if e.source == source and (relation is None or e.relation == relation)
        ]

    def sources(self, target: str, relation: str | None = None) -> list[str]:
        return [
            e.source
            for e in self.edges
            if e.target == target and (relation is None or e.relation == relation)
        ]

    def unsupported_claims(self) -> list[str]:
        return [
            node.id
            for node in self.nodes
            if node.type is NodeType.CLAIM and not self.targets(node.id, "cites")
        ]

    def answer_evidence(self) -> dict[str, list[str]]:
        """Output nodes cited by the final answer and by each claim supporting it."""
        evidence = {ANSWER_NODE: self.targets(ANSWER_NODE, "cites")}
        for claim_id in self.sources(ANSWER_NODE, "supports"):
            evidence[claim_id] = self.targets(claim_id, "cites")
        return evidence


def build_graph(trace: Trace) -> EvidenceGraph:
    graph = EvidenceGraph()
    graph.nodes.append(
        Node(id=TASK_NODE, type=NodeType.TASK, label=trace.task.user_instruction)
    )
    for constraint in trace.task.constraints:
        node_id = f"constraint:{constraint.id}"
        graph.nodes.append(
            Node(id=node_id, type=NodeType.CONSTRAINT, label=constraint.description)
        )
        graph.edges.append(
            Edge(source=TASK_NODE, target=node_id, relation="has_constraint")
        )
    produced: set[str] = set()
    for step in trace.steps:
        if step.type is StepType.TOOL_CALL:
            _add_tool_call(graph, trace, step, produced)
        else:
            _add_claim(graph, step, produced)
    graph.nodes.append(
        Node(id=ANSWER_NODE, type=NodeType.FINAL_ANSWER, label=trace.final_answer.text)
    )
    graph.edges.append(Edge(source=ANSWER_NODE, target=TASK_NODE, relation="answers"))
    for ref in trace.final_answer.source_refs:
        if f"output:{ref}" in produced:
            graph.edges.append(
                Edge(source=ANSWER_NODE, target=f"output:{ref}", relation="cites")
            )
    return graph


def _add_tool_call(graph: EvidenceGraph, trace: Trace, step, produced: set[str]) -> None:
    step_node = f"step:{step.step_id}"
    graph.nodes.append(
        Node(id=step_node, type=NodeType.TOOL_CALL, label=f"{step.tool}: {step.input}")
    )
    graph.edges.append(Edge(source=TASK_NODE, target=step_node, relation="ran"))
    if step.output_ref is None:
        return
    output_node = f"output:{step.output_ref}"
    if output_node not in produced:
        content = trace.tool_outputs.get(step.output_ref, "")
        graph.nodes.append(
            Node(id=output_node, type=NodeType.TOOL_OUTPUT, label=content[:80])
        )
        produced.add(output_node)
    graph.edges.append(Edge(source=step_node, target=output_node, relation="produced"))


def _add_claim(graph: EvidenceGraph, step, produced: set[str]) -> None:
    step_node = f"step:{step.step_id}"
    graph.nodes.append(
        Node(id=step_node, type=NodeType.CLAIM, label=step.claim or "")
    )
    graph.edges.append(Edge(source=step_node, target=ANSWER_NODE, relation="supports"))
    for ref in step.source_refs:
        if f"output:{ref}" in produced:
            graph.edges.append(
                Edge(source=step_node, target=f"output:{ref}", relation="cites")
            )
