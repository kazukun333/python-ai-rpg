"""探索、戦闘、買い物のルール。画面とテストから同じ関数を呼ぶ。"""

from random import Random

from game.content import Item
from game.jobs import JOBS
from game.models import Battle, Enemy, GameState, Player


RUINS_STEP = 5
BOSS_STEP = 12
BOSS_WARNING = "闇のドラゴンが息を吸い込んだ！ 次は闇のブレス。防御で備えよう。"


def prepare(state: GameState) -> None:
    if state.scene != "forest" or state.steps < BOSS_STEP:
        return

    player = state.player
    player.hp, player.mp = player.max_hp, player.max_mp
    state.log("決戦前のたき火で休み、HP・MPが全回復した。")


def challenge_boss(state: GameState, boss: Enemy) -> None:
    if state.scene != "forest" or state.steps < BOSS_STEP:
        return

    state.battle = Battle(boss, boss.hp, is_boss=True)
    state.scene = "battle"
    state.log("闇のドラゴンが結晶を守っている。決戦だ！")


def guard(state: GameState, rng: Random) -> None:
    if state.battle is not None and state.battle.is_boss:
        state.log(f"{state.player.name}は身を守った。")
        enemy_turn(state, state.battle.enemy, rng, guarding=True)


def explore(state: GameState, enemies: tuple[Enemy, ...], rng: Random) -> None:
    if state.scene != "forest":
        return

    player = state.player
    state.steps += 1
    state.exploration_art = ""
    if state.steps == RUINS_STEP:
        player.hp, player.mp = player.max_hp, player.max_mp
        state.log("忘れられた遺跡に到着した。石碑の力で HP・MP が全回復した。")
        return
    if state.steps == BOSS_STEP:
        for key in ("potion", "ether"):
            player.inventory[key] = max(2, player.inventory.get(key, 0))
        state.log("決戦への道が開いた。補給箱で回復薬と MP 回復薬をそれぞれ2個まで補充した。")
        prepare(state)
        return

    # 1回の乱数で探索イベントを選ぶ。テストでは同じ乱数を再現できる。
    roll = rng.random()
    if roll < 0.55 or state.steps in (4, 7, 10):
        enemy = rng.choice(enemies)
        state.battle = Battle(enemy, enemy.hp)
        state.scene = "battle"
        state.log(f"{enemy.name}が現れた！")
    elif roll < 0.68:
        state.exploration_art = "treasure"
        player.gold += 6
        state.gold_earned += 6
        player.inventory["potion"] = player.inventory.get("potion", 0) + 1
        state.log("宝箱を開けた！ 6 G と回復薬を1個手に入れた。")
    elif roll < 0.82:
        state.exploration_art = "spring"
        hp, mp = player.max_hp - player.hp, player.max_mp - player.mp
        player.hp, player.mp = player.max_hp, player.max_mp
        state.log(f"回復の泉で休んだ。HP +{hp} / MP +{mp}")
    elif roll < 0.90:
        state.log("木漏れ日の小道を進んだ。あたりは静かだ。")
    else:
        state.scene = "merchant"
        state.exploration_art = "merchant"
        state.log("旅の商人に出会った。回復薬を買える。")


def physical_damage(player: Player, enemy: Enemy, power: int, rng: Random) -> tuple[int, bool]:
    rate = JOBS[player.job].critical_rate
    critical = rate > 0 and rng.random() < rate
    damage = max(1, power - enemy.defense)
    return (damage * 2 if critical else damage), critical


def hit(state: GameState, battle: Battle, move: str, damage: int, critical: bool = False) -> None:
    damage = min(battle.hp, damage)
    battle.hp -= damage
    label = "会心の一撃！ " if critical else ""
    state.log(f"{state.player.name}の{move}！ {label}{battle.enemy.name}に {damage} ダメージ。")


def attack(state: GameState, rng: Random | None = None) -> None:
    battle = state.battle
    if battle is None:
        return

    rng = rng if rng is not None else Random()
    damage, critical = physical_damage(state.player, battle.enemy, state.player.attack, rng)
    hit(state, battle, "攻撃", damage, critical)
    finish_turn(state, battle, rng)


def use_skill(state: GameState, rng: Random) -> None:
    battle = state.battle
    if battle is None:
        return

    player = state.player
    job = JOBS[player.job]
    if player.mp < job.cost:
        state.log(f"{job.skill}には MP が {job.cost} 必要だ。")
        return

    player.mp -= job.cost
    if player.job == "戦士":
        damage = max(1, player.attack * 2 - battle.enemy.defense)
        hit(state, battle, job.skill, damage)
    elif player.job == "魔法使い":
        hit(state, battle, job.skill, player.attack + 9)
    else:
        for strike in range(1, 3):
            damage, critical = physical_damage(player, battle.enemy, player.attack, rng)
            hit(state, battle, f"{job.skill}（{strike}撃目）", damage, critical)
            if battle.hp == 0:
                break
    finish_turn(state, battle, rng)


def finish_turn(state: GameState, battle: Battle, rng: Random) -> None:
    # 撃破したターンは反撃を行わず、報酬を渡して探索へ戻る。
    enemy = battle.enemy
    if battle.hp > 0:
        enemy_turn(state, enemy, rng)
        return

    player = state.player
    player.experience += enemy.experience
    player.gold += enemy.gold
    state.defeats += 1
    state.gold_earned += enemy.gold
    state.log(f"勝利！ 経験値 +{enemy.experience} / 所持金 +{enemy.gold} G")
    while player.experience >= player.next_level_xp:
        player.level += 1
        player.max_hp += 5
        player.max_mp += 2
        player.attack += 1
        player.defense += 1
        player.hp, player.mp = player.max_hp, player.max_mp
        state.log(f"レベルアップ！ Lv.{player.level} に成長。HP・MP が全回復した。")
    state.battle = None
    state.scene = "cleared" if battle.is_boss else "forest"


def flee(state: GameState, rng: Random) -> None:
    battle = state.battle
    if battle is None:
        return

    if battle.is_boss:
        state.log("決戦から退き、たき火のそばに戻った。")
        state.battle = None
        state.scene = "forest"
        return

    if rng.random() < 0.6:
        state.log("逃走に成功した。森の小道へ戻った。")
        state.battle = None
        state.scene = "forest"
    else:
        state.log("逃げ切れなかった！")
        enemy_turn(state, battle.enemy, rng)


def enemy_turn(state: GameState, enemy: Enemy, rng: Random, guarding: bool = False) -> None:
    player = state.player
    battle = state.battle
    power = enemy.attack
    move = "反撃"

    if battle is not None and battle.is_boss:
        if battle.charging:
            move = "闇のブレス"
            power += 11
            battle.charging = False
            battle.turns_since_breath = 0
        elif battle.hp * 2 <= enemy.hp and (
            not battle.enraged or battle.turns_since_breath >= 2
        ):
            battle.enraged = True
            battle.charging = True
            state.log(BOSS_WARNING)
            return
        else:
            battle.turns_since_breath += 1
            move = "爪撃" if battle.turns_since_breath % 2 else "尾の一振り"
            if move == "尾の一振り":
                power += 2

    rate = JOBS[player.job].dodge_rate
    if rate > 0 and rng.random() < rate:
        state.log(f"{player.name}は{enemy.name}の{move}をかわした！")
        return

    damage = max(1, power - player.defense)
    if guarding:
        damage = max(1, damage // 3)
    damage = min(player.hp, damage)
    player.hp -= damage
    state.log(f"{enemy.name}の{move}！ {player.name}に {damage} ダメージ。")
    if player.hp == 0:
        state.battle = None
        state.scene = "game_over"
        state.log("ここで冒険は途切れた。")


def item_unavailable(player: Player, key: str, item: Item) -> str:
    if player.inventory.get(key, 0) == 0:
        return f"{item.name}を持っていない。"
    if item.stat == "hp" and player.hp == player.max_hp:
        return "HPは満タンです。"
    if item.stat == "mp" and player.mp == player.max_mp:
        return "MPは満タンです。"
    return ""


def use_item(state: GameState, key: str, item: Item, rng: Random) -> None:
    if state.scene not in ("forest", "battle"):
        return

    player = state.player
    reason = item_unavailable(player, key, item)
    if reason:
        state.log(reason)
        return

    if item.stat == "hp":
        amount = min(item.amount, player.max_hp - player.hp)
        player.hp += amount
    else:
        amount = min(item.amount, player.max_mp - player.mp)
        player.mp += amount
    player.inventory[key] -= 1
    state.log(f"{item.name}を使った。{item.stat.upper()} +{amount}")

    # 戦闘中は道具の使用も1ターン。探索中は反撃されない。
    if state.battle is not None:
        enemy_turn(state, state.battle.enemy, rng)


def buy_item(state: GameState, key: str, item: Item) -> None:
    if state.scene != "merchant":
        return

    player = state.player
    if player.gold < item.price:
        state.log("所持金が足りない。")
        return

    player.gold -= item.price
    player.inventory[key] = player.inventory.get(key, 0) + 1
    state.log(f"{item.name}を1個買った。所持金 {player.gold} G")


def leave_merchant(state: GameState) -> None:
    if state.scene == "merchant":
        state.scene = "forest"
        state.log("商人と別れ、森の小道へ戻った。")
