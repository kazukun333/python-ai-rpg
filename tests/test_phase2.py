from pathlib import Path
from random import Random

import pytest
from streamlit.testing.v1 import AppTest

from game.content import load_enemies, load_items
from game.engine import attack, buy_item, explore, leave_merchant, use_item, use_skill
from game.jobs import JOBS, create_player
from game.models import Battle, Enemy, GameState


def in_battle(job):
    enemy = Enemy("試練の木人", 35, 6, 4, 3, 4)
    return GameState(create_player("ミナ", job), "battle", Battle(enemy, enemy.hp))


@pytest.mark.parametrize(
    ("job", "damage"),
    [("戦士", 10), ("魔法使い", 14), ("盗賊", 4)],
)
def test_each_job_skill(job, damage):
    state = in_battle(job)
    use_skill(state, Random(0))

    assert state.battle.hp == 35 - damage
    assert state.player.mp == JOBS[job].mp - JOBS[job].cost
    assert state.player.hp == JOBS[job].hp - 4
    if job == "盗賊":
        assert any("1撃目" in message for message in state.messages)
        assert any("2撃目" in message for message in state.messages)


def test_rogue_critical_and_dodge():
    state = in_battle("盗賊")
    attack(state, Random(4))

    assert state.battle.hp == 31
    assert state.player.hp == state.player.max_hp
    assert any("会心の一撃" in message for message in state.messages)
    assert "かわした" in state.messages[-1]


def test_insufficient_mp_does_not_spend_turn():
    state = in_battle("魔法使い")
    state.player.mp = 3

    use_skill(state, Random(0))

    assert state.player.hp == state.player.max_hp
    assert state.player.mp == 3
    assert state.battle.hp == 35
    assert "MP" in state.messages[-1]


def test_chest_spring_and_shop():
    state = GameState(create_player("ミナ", "戦士"))
    enemies = load_enemies()
    items = load_items()

    explore(state, enemies, Random(5))
    assert state.player.gold == 6
    assert state.player.inventory["potion"] == 2

    state.player.hp, state.player.mp = 2, 0
    explore(state, enemies, Random(6))
    assert (state.player.hp, state.player.mp) == (32, 8)

    explore(state, enemies, Random(2))
    assert state.scene == "merchant"
    buy_item(state, "ether", items["ether"])
    buy_item(state, "ether", items["ether"])
    assert state.player.gold == 1
    assert state.player.inventory["ether"] == 2

    leave_merchant(state)
    assert state.scene == "forest"


def test_items_cap_recovery_and_consume_a_battle_turn():
    state = in_battle("戦士")
    items = load_items()
    player = state.player
    use_item(state, "potion", items["potion"], Random(0))
    assert player.inventory["potion"] == 1
    assert player.hp == 32

    player.hp = 30
    use_item(state, "potion", items["potion"], Random(0))
    assert player.inventory["potion"] == 0
    assert player.hp == 28
    use_item(state, "potion", items["potion"], Random(0))
    assert player.hp == 28

    state.scene, state.battle = "forest", None
    player.mp = 2
    use_item(state, "ether", items["ether"], Random(0))
    assert player.mp == 8
    assert player.inventory["ether"] == 0


def test_level_up_after_victory():
    state = in_battle("戦士")
    player = state.player
    player.experience = 5
    player.hp, player.mp = 6, 0
    state.battle.hp = 1

    attack(state, Random(0))

    assert state.scene == "forest"
    assert (player.experience, player.level, player.next_level_xp) == (8, 2, 24)
    assert (player.hp, player.max_hp, player.mp, player.max_mp) == (37, 37, 10, 10)
    assert (player.attack, player.defense) == (8, 3)
    assert "レベルアップ！" in state.messages[-1]


def test_job_selection_fire_and_merchant_from_ui():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    app.text_input[0].set_value("ミナ")
    app.radio[0].set_value("魔法使い")
    app.button[0].click().run()
    app.session_state["rng"].seed(1)
    app.button[0].click().run()

    assert app.button[2].label == "ファイア · MP 4"
    assert app.button(key="use_potion").disabled
    app.button[2].click().run()
    assert app.subheader[1].value == "森の小道"
    assert app.session_state["adventure"].player.mp == 14

    app.session_state["rng"].seed(2)
    app.button[0].click().run()
    assert app.subheader[1].value == "旅の商人"
    assert app.button(key="buy_potion").disabled
    app.session_state["adventure"].player.gold = 5
    app.run()
    app.button(key="buy_potion").click().run()
    assert app.session_state["adventure"].player.inventory["potion"] == 2
    assert app.button(key="buy_potion").disabled
    assert not app.exception
