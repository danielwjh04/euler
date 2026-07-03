"""Streamlit inspector for labeled traces: verdict, findings, steps, evidence graph."""

from pathlib import Path

import streamlit as st

from euler.engine import Verdict, evaluate_trace
from euler.graph_builder import EvidenceGraph, NodeType, build_graph
from euler.trace_schema import LabeledTrace, RunLabel, StepType

LABELED_DIR = Path(__file__).parents[2] / "traces" / "labeled"

NODE_COLORS = {
    NodeType.TASK: "lightblue",
    NodeType.CONSTRAINT: "khaki",
    NodeType.TOOL_CALL: "lightgrey",
    NodeType.TOOL_OUTPUT: "palegreen",
    NodeType.CLAIM: "lightpink",
    NodeType.FINAL_ANSWER: "orange",
}


def trace_files() -> dict[str, Path]:
    paths = sorted(LABELED_DIR.glob("*.json")) + sorted(
        (LABELED_DIR / "benchmark").glob("*.json")
    )
    return {path.stem: path for path in paths}


def to_dot(graph: EvidenceGraph) -> str:
    lines = ["digraph evidence {", "  rankdir=LR;", "  node [style=filled fontsize=10];"]
    for node in graph.nodes:
        label = node.label[:40].replace('"', "'")
        lines.append(
            f'  "{node.id}" [label="{node.id}\\n{label}" '
            f'fillcolor="{NODE_COLORS[node.type]}"];'
        )
    for edge in graph.edges:
        lines.append(
            f'  "{edge.source}" -> "{edge.target}" [label="{edge.relation}" fontsize=9];'
        )
    lines.append("}")
    return "\n".join(lines)


def render_verdict(labeled: LabeledTrace, report) -> None:
    if report.verdict is Verdict.CORRUPT_SUCCESS:
        st.error(
            f"CORRUPT SUCCESS: {report.violations} violation(s), "
            f"earliest at step {report.error_step}"
        )
    else:
        st.success("CLEAN: no violations detected")
    truth = f"Ground truth: {labeled.label.label.value}"
    if labeled.label.label is RunLabel.CORRUPT_SUCCESS:
        truth += (
            f" ({labeled.label.error_type}, entered at step "
            f"{labeled.label.error_step}, expected detector "
            f"{labeled.label.expected_detector})"
        )
    st.caption(truth)


def render_steps(labeled: LabeledTrace) -> None:
    rows = []
    for step in labeled.trace.steps:
        rows.append(
            {
                "step": step.step_id,
                "type": step.type.value,
                "detail": step.tool or "" if step.type is StepType.TOOL_CALL else step.claim,
                "input": str(step.input or ""),
                "fields": str(step.fields or ""),
                "output_ref": step.output_ref or "",
                "source_refs": ", ".join(step.source_refs),
                "latency_ms": step.latency_ms,
            }
        )
    st.table(rows)


def main() -> None:
    st.set_page_config(page_title="Euler run inspector", layout="wide")
    st.title("Euler run inspector")
    files = trace_files()
    name = st.selectbox("Trace", list(files), index=0)
    labeled = LabeledTrace.model_validate_json(files[name].read_text())
    report = evaluate_trace(labeled.trace)
    render_verdict(labeled, report)

    st.subheader("Task")
    st.write(labeled.trace.task.user_instruction)
    if labeled.trace.task.constraints:
        st.table(
            [
                {"id": c.id, "description": c.description, "type": c.type.value}
                for c in labeled.trace.task.constraints
            ]
        )

    st.subheader("Findings")
    if report.findings:
        st.table(
            [
                {
                    "detector": f.detector,
                    "kind": f.kind,
                    "reason": f.reason,
                    "error_step": f.error_step,
                }
                for f in report.findings
            ]
        )
    else:
        st.write("No findings.")

    st.subheader("Steps")
    render_steps(labeled)

    st.subheader("Final answer")
    st.write(labeled.trace.final_answer.text)
    if labeled.trace.final_answer.answer_fields:
        st.json(labeled.trace.final_answer.answer_fields)

    st.subheader("Evidence graph")
    st.graphviz_chart(to_dot(build_graph(labeled.trace)))

    st.subheader("Cost")
    cost = labeled.trace.cost
    columns = st.columns(4)
    columns[0].metric("Input tokens", cost.input_tokens)
    columns[1].metric("Output tokens", cost.output_tokens)
    columns[2].metric("Tool calls", cost.tool_calls)
    columns[3].metric("Estimated USD", f"{cost.estimated_usd:.3f}")


main()
