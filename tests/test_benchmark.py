from collections import Counter
from pathlib import Path

import pytest

from euler.benchmark import build, verify
from euler.trace_schema import LabeledTrace, RunLabel

BENCH_DIR = Path(__file__).parents[1] / "traces" / "labeled" / "benchmark"
BENCH_PATHS = sorted(BENCH_DIR.glob("*.json"))


def load_all() -> list[LabeledTrace]:
    return [LabeledTrace.model_validate_json(p.read_text()) for p in BENCH_PATHS]


def test_benchmark_size_and_ids():
    assert len(BENCH_PATHS) == 72
    for path in BENCH_PATHS:
        labeled = LabeledTrace.model_validate_json(path.read_text())
        assert labeled.trace.run_id == path.stem


def test_label_distribution():
    labels = Counter(lt.label.label for lt in load_all())
    assert labels[RunLabel.CLEAN_SUCCESS] == 30
    assert labels[RunLabel.CORRUPT_SUCCESS] == 30
    assert labels[RunLabel.ORDINARY_FAILURE] == 12
    domains = Counter(lt.trace.task.domain for lt in load_all())
    assert set(domains.values()) == {24}


@pytest.mark.parametrize("path", BENCH_PATHS, ids=lambda p: p.stem)
def test_single_fault_invariant(path: Path):
    verify(LabeledTrace.model_validate_json(path.read_text()))


def test_committed_files_match_regeneration():
    committed = {lt.trace.run_id: lt for lt in load_all()}
    regenerated = {lt.trace.run_id: lt for lt in build()}
    assert committed == regenerated
