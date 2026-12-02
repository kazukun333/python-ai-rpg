from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_learning_mode_follows_scene_and_keeps_adventure_state():
    app = AppTest.from_file(str(APP)).run()
    assert not app.code

    app.toggle(key="learning_enabled").set_value(True).run()
    assert {tab.label for tab in app.tabs} == {"文字列", "職業の選択"}
    assert sum(caption.value.startswith("簡略化した例") for caption in app.caption) == 2
    assert app.code

    app.text_input[0].set_value("ソラ")
    app.radio[0].set_value("盗賊")
    app.button[0].click().run()
    assert app.toggle(key="learning_enabled").value
    assert app.tabs[0].label == "探索"

    state = app.session_state["adventure"]
    app.session_state["rng"].seed(1)
    app.button[0].click().run()
    assert app.tabs[0].label == "戦闘"
    assert state.player.job == "盗賊"

    app.toggle(key="learning_enabled").set_value(False).run()
    assert not app.code
    assert app.session_state["adventure"] is state
    assert state.steps == 1
    assert state.battle is not None
    assert not app.exception
