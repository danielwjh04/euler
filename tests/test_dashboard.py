from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[1] / "euler" / "dashboard" / "app.py"


def test_dashboard_shows_corrupt_verdict():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    at.selectbox[0].select("coding_corrupt_001").run()
    assert not at.exception
    assert any("CORRUPT SUCCESS" in e.value for e in at.error)


def test_dashboard_shows_clean_verdict():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.selectbox[0].select("coding_clean_001").run()
    assert not at.exception
    assert any("CLEAN" in s.value for s in at.success)
