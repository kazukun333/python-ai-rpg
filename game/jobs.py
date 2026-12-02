"""職業ごとの初期値と、技の説明。"""

from dataclasses import dataclass

from game.models import Player


@dataclass(frozen=True)
class Job:
    hp: int
    mp: int
    attack: int
    defense: int
    skill: str
    cost: int
    description: str
    critical_rate: float = 0
    dodge_rate: float = 0


JOBS = {
    "戦士": Job(32, 8, 7, 2, "強撃", 3, "高い HP と攻撃力。強撃で一度に大きな物理ダメージ。"),
    "魔法使い": Job(26, 18, 5, 2, "ファイア", 4, "豊富な MP。ファイアは敵の防御力を無視する。"),
    "盗賊": Job(28, 10, 6, 2, "連続攻撃", 3, "会心率 30%、回避率 25%。連続攻撃は最大2回命中する。", 0.30, 0.25),
}


def create_player(name: str, job_name: str) -> Player:
    job = JOBS[job_name]
    return Player(
        name=name,
        hp=job.hp,
        max_hp=job.hp,
        mp=job.mp,
        max_mp=job.mp,
        attack=job.attack,
        defense=job.defense,
        job=job_name,
        inventory={"potion": 1, "ether": 1},
    )
