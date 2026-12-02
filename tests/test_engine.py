from random import Random

import pytest

from game.content import load_enemies
from game.engine import attack, explore, flee
from game.models import GameState, Player


@pytest.fixture
def state():
    return GameState(Player("ミナ"))


@pytest.fixture
def enemies():
    return load_enemies()


def test_quiet_exploration(state, enemies):
    explore(state, enemies, Random(0))

    assert state.scene == "forest"
    assert state.steps == 1
    assert state.battle is None


def test_attack_counterattack_and_victory(state, enemies):
    explore(state, enemies, Random(1))
    assert state.scene == "battle"
    assert state.battle.enemy == enemies[0]

    attack(state)
    assert state.battle.hp == 6
    assert state.player.hp == 30
    assert "6 ダメージ" in state.messages[-2]

    attack(state)
    assert state.scene == "forest"
    assert state.battle is None
    assert state.player.hp == 30
    assert (state.player.experience, state.player.gold) == (3, 4)
    attack(state)
    assert (state.player.experience, state.player.gold) == (3, 4)


def test_successful_escape(state, enemies):
    explore(state, enemies, Random(1))
    flee(state, Random(1))

    assert state.scene == "forest"
    assert state.battle is None
    assert state.player.hp == 32
    assert (state.player.experience, state.player.gold) == (0, 0)


def test_failed_escape_and_game_over(state, enemies):
    explore(state, enemies, Random(1))
    flee(state, Random(0))
    assert state.scene == "battle"
    assert state.player.hp == 30

    state.player.hp = 1
    flee(state, Random(0))
    assert state.scene == "game_over"
    assert state.player.hp == 0
    assert state.battle is None
    explore(state, enemies, Random(1))
    assert state.steps == 1
