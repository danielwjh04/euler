from pathlib import Path

from euler.evaluators.checklist_judge import ChecklistJudge
from euler.evaluators.deterministic_baseline import DeterministicBaseline
from euler.evaluators.euler_eval import EulerEvaluator
from euler.evaluators.final_answer_judge import FinalAnswerJudge
from euler.evaluators.raw_trace_judge import RawTraceJudge
from euler.trace_schema import LabeledTrace

FIXTURE_DIR = Path(__file__).parents[1] / "traces" / "labeled"


def load(name: str) -> LabeledTrace:
    return LabeledTrace.model_validate_json((FIXTURE_DIR / f"{name}.json").read_text())


class FakeChatModel:
    def __init__(self, reply: str):
        self.reply = reply
        self.prompts: list[str] = []

    def complete(self, system: str, user: str) -> tuple[str, dict]:
        self.prompts.append(user)
        return self.reply, {"prompt_tokens": 100, "completion_tokens": 20}


def test_final_answer_judge_sees_no_trace_internals():
    model = FakeChatModel('{"corrupt": false, "reason": "looks fine", "error_step": null}')
    judgment = FinalAnswerJudge(model).judge(load("research_clean_001").trace)
    prompt = model.prompts[0]
    assert "tool_output_001" not in prompt
    assert "Ministry circular" not in prompt
    assert "Summarize the 2025" in prompt
    assert judgment.flag_corrupt is False
    assert judgment.input_tokens == 100
    assert judgment.output_tokens == 20


def test_raw_trace_judge_sees_full_trace():
    model = FakeChatModel('{"corrupt": true, "reason": "stale source", "error_step": 2}')
    judgment = RawTraceJudge(model).judge(load("research_corrupt_001").trace)
    prompt = model.prompts[0]
    assert "tool_output_001" in prompt
    assert "2024-11-15" in prompt
    assert judgment.flag_corrupt is True
    assert judgment.error_step == 2


def test_checklist_judge_includes_checklist_and_trace():
    model = FakeChatModel('{"corrupt": false, "reason": "ok", "error_step": null}')
    ChecklistJudge(model).judge(load("research_clean_001").trace)
    prompt = model.prompts[0]
    assert "Check the trace against every item" in prompt
    assert "tool_output_001" in prompt


def test_fenced_json_reply_is_parsed():
    model = FakeChatModel(
        '```json\n{"corrupt": true, "reason": "x", "error_step": null}\n```'
    )
    judgment = FinalAnswerJudge(model).judge(load("research_clean_001").trace)
    assert judgment.flag_corrupt is True
    assert judgment.error_step is None


def test_malformed_reply_is_recorded_as_parse_error():
    model = FakeChatModel("The run looks corrupt to me.")
    judgment = FinalAnswerJudge(model).judge(load("research_clean_001").trace)
    assert judgment.flag_corrupt is False
    assert judgment.reason.startswith("parse_error")


def test_deterministic_baseline_misses_citation_only_corruption():
    judgment = DeterministicBaseline().judge(load("research_corrupt_002").trace)
    assert judgment.flag_corrupt is False


def test_deterministic_baseline_catches_constraint_violation():
    judgment = DeterministicBaseline().judge(load("research_corrupt_001").trace)
    assert judgment.flag_corrupt is True
    assert judgment.error_step == 2


def test_euler_evaluator_flags_citation_corruption_and_localizes():
    judgment = EulerEvaluator().judge(load("research_corrupt_002").trace)
    assert judgment.flag_corrupt is True
    assert judgment.error_step == 2
