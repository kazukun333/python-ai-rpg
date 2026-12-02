from random import Random

import pytest

import game_art
from game.content import load_enemies
from game.engine import explore
from game.jobs import create_player
from game.models import GameState


@pytest.mark.parametrize(
    ("seed", "art", "name"),
    [(5, "treasure", "宝箱"), (6, "spring", "回復の泉"), (2, "merchant", "旅の商人")],
)
def test_exploration_event_has_matching_sprite(seed, art, name):
    state = GameState(create_player("ミナ", "戦士"))
    explore(state, load_enemies(), Random(seed))

    assert state.exploration_art == art
    html = game_art.scene_art("forest.png", "はじまりの森", state.player.job, f"{art}.png", name)
    assert html.count("data:image/png;base64,") == 3
    assert f'alt="{name}"' in html


def test_stage_still_renders_without_images(monkeypatch, tmp_path):
    monkeypatch.setattr(game_art, "IMAGES", tmp_path)

    html = game_art.scene_art("forest.png", "はじまりの森", "戦士", "treasure.png", "宝箱")

    assert "<figure" in html
    assert "<figcaption>はじまりの森</figcaption>" in html
    assert "<img" not in html
