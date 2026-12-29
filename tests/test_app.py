from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_app_opens_and_recommends():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert not at.metric
    at.session_state["t_0"] = ["cherry", "plum"]
    at.run()
    assert not at.exception
    assert len(at.metric) == 10
    assert at.subheader[2].value == "Has everything you asked for"


def test_rare_mix_still_gives_close_matches():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.session_state["t_0"] = ["cherry", "blueberry", "cranberry", "strawberry", "jammy"]
    at.session_state["t_1"] = ["lemon", "apricot"]
    at.run()
    assert not at.exception
    assert len(at.metric) == 10
    assert any(h.value == "Close, but missing something" for h in at.subheader)


def test_search_by_wine():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input[0].set_value("chateau margaux").run()
    assert not at.exception
    at.text_input[0].set_value("zzzz no such wine").run()
    assert not at.exception
