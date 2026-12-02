"""ゲームで使う敵の設定を JSON から読み込む。"""

import json
from dataclasses import dataclass
from pathlib import Path

from game.models import Enemy

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_enemies() -> tuple[Enemy, ...]:
    with (DATA_DIR / "enemies.json").open(encoding="utf-8") as file:
        return tuple(Enemy(**entry) for entry in json.load(file))


@dataclass(frozen=True)
class Item:
    name: str
    stat: str
    amount: int
    price: int


def load_items() -> dict[str, Item]:
    with (DATA_DIR / "items.json").open(encoding="utf-8") as file:
        return {key: Item(**entry) for key, entry in json.load(file).items()}


def load_boss() -> Enemy:
    with (DATA_DIR / "boss.json").open(encoding="utf-8") as file:
        return Enemy(**json.load(file))
