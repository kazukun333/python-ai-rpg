"""冒険中に変化する値と、敵の設定をまとめる。"""

from dataclasses import dataclass, field
from typing import Literal

Scene = Literal["forest", "battle", "merchant", "game_over", "cleared"]


@dataclass
class Player:
    name: str
    hp: int = 32
    max_hp: int = 32
    mp: int = 8
    max_mp: int = 8
    attack: int = 7
    defense: int = 2
    experience: int = 0
    gold: int = 0
    job: str = "戦士"
    level: int = 1
    inventory: dict[str, int] = field(default_factory=dict)

    @property
    def next_level_xp(self) -> int:
        # 次のレベルに必要な累計経験値は 8、24、48… と増える。
        return 4 * self.level * (self.level + 1)


@dataclass(frozen=True)
class Enemy:
    name: str
    hp: int
    attack: int
    defense: int
    experience: int
    gold: int


@dataclass
class Battle:
    enemy: Enemy
    hp: int
    is_boss: bool = False
    charging: bool = False
    enraged: bool = False
    turns_since_breath: int = 0


@dataclass
class GameState:
    player: Player
    scene: Scene = "forest"
    battle: Battle | None = None
    steps: int = 0
    defeats: int = 0
    gold_earned: int = 0
    exploration_art: str = ""
    # 冒険ごとに別のリストを作り、別のプレイヤーと共有しない。
    messages: list[str] = field(
        default_factory=lambda: ["森の入口に着いた。奪われた魔法の結晶を取り戻そう。"]
    )

    def log(self, message: str) -> None:
        self.messages.append(message)
        del self.messages[:-10]
