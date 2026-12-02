from pathlib import Path
from random import Random

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_adventure_flow_and_restart():
    app = AppTest.from_file(str(APP)).run()
    app.text_input[0].set_value("  ")
    app.button[0].click().run()
    assert app.warning[0].value == "冒険者の名前を入力してください。"

    app.text_input[0].set_value(" ミナ ")
    app.button[0].click().run()
    assert app.subheader[0].value == "ミナ"

    app.session_state["rng"].seed(1)
    app.button[0].click().run()
    assert app.subheader[1].value == "戦闘 · 苔ころがし"

    app.button[0].click().run()
    assert app.session_state["adventure"].player.hp == 30
    app.button[0].click().run()
    assert app.subheader[1].value == "森の小道"

    app.session_state["rng"].seed(1)
    app.button[0].click().run()
    app.session_state["adventure"].player.hp = 1
    app.session_state["rng"].setstate(Random(0).getstate())
    app.button[1].click().run()
    assert app.error[0].value == "ゲームオーバー"

    app.button[0].click().run()
    assert app.text_input[0].value == ""
    assert "adventure" not in app.session_state
    assert not app.exception
