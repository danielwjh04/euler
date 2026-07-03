from pathlib import Path

import pytest

from euler.trace_schema import LabeledTrace

FIXTURE_DIR = Path(__file__).parents[1] / "traces" / "labeled"
FIXTURE_PATHS = sorted(FIXTURE_DIR.glob("*.json"))


def test_all_domains_have_clean_and_corrupt_fixtures():
    names = {path.stem for path in FIXTURE_PATHS}
    for domain in ("research", "data_analysis", "coding"):
        assert f"{domain}_clean_001" in names
        assert f"{domain}_corrupt_001" in names


@pytest.mark.parametrize("path", FIXTURE_PATHS, ids=lambda p: p.stem)
def test_fixture_validates(path: Path):
    labeled = LabeledTrace.model_validate_json(path.read_text())
    assert labeled.trace.run_id == path.stem


@pytest.mark.parametrize("path", FIXTURE_PATHS, ids=lambda p: p.stem)
def test_fixture_round_trips(path: Path):
    labeled = LabeledTrace.model_validate_json(path.read_text())
    again = LabeledTrace.model_validate_json(labeled.model_dump_json())
    assert again == labeled
