from pathlib import Path
from random import Random

import pytest
from streamlit.testing.v1 import AppTest

from game.content import load_boss, load_enemies, load_items
from game.engine import (
    BOSS_STEP, RUINS_STEP, attack, buy_item, challenge_boss, explore, flee, guard,
    leave_merchant, prepare, use_item, use_skill,
)
from game.jobs import JOBS, create_player
from game.models import GameState


def test_route_unlocks_on_exploration_count():
    state = GameState(create_player("ミナ", "戦士"))
    enemies, boss = load_enemies(), load_boss()
    challenge_boss(state, boss)
    assert state.battle is None

    state.steps = RUINS_STEP - 1
    state.player.hp = 1
    explore(state, enemies, Random(0))
    assert state.steps == RUINS_STEP
    assert state.player.hp == state.player.max_hp
    assert "忘れられた遺跡" in state.messages[-1]

    state.steps = BOSS_STEP - 1
    state.player.inventory["potion"] = 0
    state.player.mp = 0
    explore(state, enemies, Random(2))
    assert state.scene == "forest"
    assert state.player.inventory["potion"] == 2
    assert state.player.mp == state.player.max_mp
    challenge_boss(state, boss)
    assert state.battle.is_boss

    flee(state, Random(0))
    assert state.scene == "forest"
    assert state.battle is None
    challenge_boss(state, boss)
    assert state.battle.hp == boss.hp


def test_boss_warns_before_breath_and_guard_reduces_damage():
    boss = load_boss()
    for guarding in (False, True):
        state = GameState(create_player("ミナ", "戦士"), steps=BOSS_STEP)
        challenge_boss(state, boss)
        state.battle.hp = boss.hp // 2 + 1
        attack(state, Random(0))
        assert state.battle.charging
        assert state.player.hp == 32

        action = guard if guarding else attack
        action(state, Random(0))
        assert not state.battle.charging
        assert state.player.hp == (27 if guarding else 16)
        assert "闇のブレス！" in state.messages[-1]


def test_boss_finish_counts_rewards_and_prevents_other_actions():
    state = GameState(create_player("ミナ", "戦士"), steps=BOSS_STEP, gold_earned=6)
    state.player.gold = 6
    buy_item(state, "potion", load_items()["potion"])
    assert state.player.gold == 6
    state.scene = "merchant"
    buy_item(state, "potion", load_items()["potion"])
    leave_merchant(state)

    boss = load_boss()
    challenge_boss(state, boss)
    state.battle.hp = 1
    attack(state, Random(0))
    assert state.scene == "cleared"
    assert state.battle is None
    assert state.defeats == 1
    assert state.gold_earned == 6 + boss.gold
    assert state.player.gold == 1 + boss.gold

    explore(state, load_enemies(), Random(1))
    challenge_boss(state, boss)
    assert state.scene == "cleared"
    assert state.steps == BOSS_STEP


@pytest.mark.parametrize("job", JOBS)
@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
def test_full_adventure_with_basic_strategy(job, seed, record_property):
    state = GameState(create_player("ミナ", job))
    rng = Random(seed)
    enemies, boss, items = load_enemies(), load_boss(), load_items()

    for actions in range(1, 101):
        player, battle = state.player, state.battle
        if state.scene == "cleared":
            break
        assert state.scene != "game_over"
        if state.scene == "merchant":
            leave_merchant(state)
        elif battle is not None and battle.charging:
            guard(state, rng)
        elif player.hp <= 12 and player.inventory.get("potion", 0):
            use_item(state, "potion", items["potion"], rng)
        elif battle is not None:
            if player.mp >= JOBS[job].cost:
                use_skill(state, rng)
            elif battle.is_boss and player.inventory.get("ether", 0):
                use_item(state, "ether", items["ether"], rng)
            else:
                attack(state, rng)
        elif state.steps < BOSS_STEP:
            explore(state, enemies, rng)
        elif player.hp < player.max_hp or player.mp < player.max_mp:
            prepare(state)
        else:
            challenge_boss(state, boss)
    assert state.scene == "cleared"
    record_property("actions", actions - 1)


def test_ending_and_restart_from_ui():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    app.text_input[0].set_value("ミナ")
    app.button[0].click().run()
    state = app.session_state["adventure"]
    state.steps = BOSS_STEP
    app.run()
    next(button for button in app.button if button.label == "闇のドラゴンに挑む").click().run()
    state.battle.hp = 1
    app.button[0].click().run()

    assert app.success[0].value == "ゲームクリア"
    assert any("討伐数 1 体" in item.value for item in app.text)
    assert any("獲得ゴールド 25 G" in item.value for item in app.text)
    app.button[0].click().run()
    assert "adventure" not in app.session_state
    assert "rng" not in app.session_state
    assert app.text_input[0].value == ""
    assert not app.exception
