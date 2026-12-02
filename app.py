"""Streamlit の画面と、ボタンからゲームロジックを呼ぶ処理。"""

from collections.abc import Callable
from pathlib import Path
from random import Random

import streamlit as st

from game.content import Item, load_boss, load_enemies, load_items
from game.engine import (
    BOSS_STEP,
    BOSS_WARNING,
    RUINS_STEP,
    attack,
    buy_item,
    challenge_boss,
    explore,
    flee,
    guard,
    item_unavailable,
    leave_merchant,
    prepare,
    use_item,
    use_skill,
)
from game.jobs import JOBS, create_player
from game.models import GameState
from game_art import CHARACTERS, IMAGES, scene_art, sprite
from learning import show_learning

ASSETS = Path(__file__).resolve().parent / "assets"
EVENT_NAMES = {"treasure": "宝箱", "spring": "回復の泉", "merchant": "旅の商人"}


def show_image(path: Path, width: int) -> None:
    # 画像を置いたときだけ、場面に表示する。
    if path.is_file():
        st.image(str(path), width=width)


def restart() -> None:
    for key in ("adventure", "rng"):
        del st.session_state[key]


def play_battle_action(
    state: GameState, rng: Random, action: Callable[[GameState, Random], None], move: str = ""
) -> None:
    battle = state.battle
    if battle is None:
        return
    enemy_hp, player_hp = battle.hp, state.player.hp
    action(state, rng)
    if state.battle is battle:
        st.session_state.battle_effect = (
            len(state.messages),
            move if battle.hp < enemy_hp else "",
            state.player.hp < player_hp or state.messages[-1].endswith("をかわした！"),
        )


def show_ending(state: GameState) -> None:
    player = state.player
    with st.container(key="ending_card"):
        st.html(scene_art("arena.png", "魔法の結晶を取り戻した", player.job, "", ""))
        st.success("ゲームクリア")
        st.subheader("結晶に光が戻る")
        st.write("闇のドラゴンを倒し、魔法の結晶を取り戻した。結晶の光が再び世界を照らす。")
        st.write(f"冒険者 {player.name} · {player.job} · 最終レベル {player.level}")
        st.text(f"討伐数 {state.defeats} 体（ボスを含む）")
        st.text(f"探索回数 {state.steps} 回")
        st.text(f"獲得ゴールド {state.gold_earned} G（買い物で使った分を含む）")
        st.button("もう一度遊ぶ", on_click=restart, type="primary", width="stretch")


def show_title() -> None:
    st.title("Python × AI 冒険の書")
    st.caption("はじまりの森")

    with st.container(key="title_layout"):
        art_column, setup_column = st.columns([5, 6], vertical_alignment="center")
        with art_column, st.container(key="title_art"):
            title = sprite("title_background.png", "はじまりの森の背景", "rpg-title")
            if title:
                st.html(title)
        with setup_column, st.container(key="adventure_setup"):
            st.write("世界を守る魔法の結晶が奪われた。森から遺跡へ向かい、結晶を取り戻そう。")
            name = st.text_input("冒険者の名前", max_chars=20)
            job_name = st.radio("職業", list(JOBS), horizontal=True, key="chosen_job")

            # ラジオボタンの選択は再実行でカードの枠と説明に反映される。
            cards = []
            for label in JOBS:
                image = sprite(f"characters/{CHARACTERS[label]}", "", "rpg-job-image")
                selected = ' data-selected="true"' if label == job_name else ""
                cards.append(f'<div class="rpg-job"{selected}>{image}<strong>{label}</strong></div>')
            st.html('<div class="rpg-job-grid">' + "".join(cards) + "</div>")
            st.caption(JOBS[job_name].description)

            if st.button("冒険を始める", type="primary", width="stretch"):
                if name.strip():
                    st.session_state.adventure = GameState(create_player(name.strip(), job_name))
                    st.session_state.rng = Random()
                    st.rerun()
                else:
                    st.warning("冒険者の名前を入力してください。")

    show_learning(("文字列", "職業の選択"))


def show_xp(state: GameState) -> None:
    player = state.player
    # 前のレベルのしきい値を引いて、今のレベル内の進み具合にする。
    level_start_xp = player.next_level_xp - 8 * player.level
    xp_left = player.next_level_xp - player.experience
    with st.container(key="xp_gauge"):
        st.progress(
            (player.experience - level_start_xp) / (player.next_level_xp - level_start_xp),
            text=f"経験値 {player.experience} / {player.next_level_xp} · あと {xp_left} XP",
        )


def show_resources(state: GameState, *, include_xp: bool = False) -> None:
    player = state.player
    with st.container(key="resource_gauges"):
        columns = st.columns(3 if include_xp else 2)
        with columns[0], st.container(key="hp_gauge"):
            st.progress(player.hp / player.max_hp, text=f"HP {player.hp} / {player.max_hp}")
        with columns[1], st.container(key="mp_gauge"):
            st.progress(player.mp / player.max_mp, text=f"MP {player.mp} / {player.max_mp}")
        if include_xp:
            with columns[2]:
                show_xp(state)


def show_status(state: GameState, area: str) -> None:
    player = state.player
    with st.container(key="status_card"):
        st.subheader(player.name)
        st.caption(
            f"{player.job} · Lv.{player.level}　所持金 {player.gold} G　"
            f"攻撃 {player.attack} / 防御 {player.defense}"
        )
        show_resources(state)

        with st.container(key="progress_gauges"):
            xp, route = st.columns(2)
            with xp:
                show_xp(state)
            with route:
                steps = min(state.steps, BOSS_STEP)
                st.progress(steps / BOSS_STEP, text=f"冒険進捗 · {area} · {steps} / {BOSS_STEP}")


def show_messages(state: GameState) -> None:
    with st.container(key="message_window"):
        st.caption("メッセージ")
        latest = state.messages[-1]
        if latest.startswith("レベルアップ！"):
            st.success(latest)
        else:
            st.text(latest)


def show_inventory(state: GameState, items: dict[str, Item], rng: Random) -> None:
    player = state.player
    for key, item in items.items():
        with st.container(key=f"item_art_{key}"):
            show_image(IMAGES / "items" / f"{key}.png", width=48)
        count = player.inventory.get(key, 0)
        reason = item_unavailable(player, key, item)
        st.button(
            f"{item.name} ×{count} · {item.stat.upper()} 最大 {item.amount} 回復",
            key=f"use_{key}",
            on_click=use_item,
            args=(state, key, item, rng),
            disabled=bool(reason),
            width="stretch",
        )
        if reason:
            st.caption(reason)

def show_history(state: GameState) -> None:
    with st.expander("過去の冒険記録"):
        with st.container(key="adventure_log"):
            for message in reversed(state.messages[:-1]):
                st.text(message)


def show_exploration(state: GameState, items: dict[str, Item], rng: Random) -> None:
    player = state.player
    at_ruins = state.steps >= RUINS_STEP
    boss_ready = state.steps >= BOSS_STEP
    area = "忘れられた遺跡" if at_ruins else "はじまりの森"

    with st.container(key="exploration_screen"):
        st.title("Python × AI 冒険の書")
        with st.container(key="field_status"):
            with st.container(key="field_identity"):
                portrait, identity = st.columns([1, 5], vertical_alignment="center")
                with portrait:
                    artwork = sprite(f"characters/{CHARACTERS[player.job]}", player.job, "field-portrait")
                    if artwork:
                        st.html(artwork)
                with identity:
                    st.subheader(player.name)
                    st.caption(
                        f"{player.job} · Lv.{player.level}　所持金 {player.gold} G　"
                        f"攻撃 {player.attack} / 防御 {player.defense}"
                    )
            show_resources(state, include_xp=True)

        with st.container(key="field_route"):
            st.subheader("遺跡のたき火" if boss_ready else "遺跡の小道" if at_ruins else "森の小道")
            steps = min(state.steps, BOSS_STEP)
            st.progress(steps / BOSS_STEP, text=f"{area} · 探索 {steps} / {BOSS_STEP}")
            if boss_ready:
                st.caption("決戦への道が開いた。たき火で HP・MP を回復して挑もう。")
            else:
                target = BOSS_STEP if at_ruins else RUINS_STEP
                destination = "決戦への道" if at_ruins else "忘れられた遺跡"
                st.caption(f"{destination}まで あと {target - state.steps} 回")

        background = "ruins.png" if at_ruins else "forest.png"
        event = state.exploration_art
        subject = f"{event}.png" if event else ""
        with st.container(key="field_art"):
            st.html(scene_art(background, area, player.job, subject, EVENT_NAMES.get(event, "")))

        with st.container(key="field_controls"):
            if boss_ready:
                challenge, rest = st.columns(2)
                challenge.button(
                    "闇のドラゴンに挑む", on_click=challenge_boss, args=(state, load_boss()),
                    type="primary", width="stretch",
                )
                rest.button("たき火で休む", on_click=prepare, args=(state,), width="stretch")
            explore_column, bag_column = st.columns(2)
            explore_column.button(
                "遺跡を探索する" if at_ruins else "森を探索する",
                on_click=explore, args=(state, load_enemies(), rng),
                type="secondary" if boss_ready else "primary", width="stretch",
            )
            with bag_column.popover("持ち物", width="stretch"):
                show_inventory(state, items, rng)

        show_messages(state)
        show_history(state)
        topics = ("探索", "ゲームの進行", "クラス", "持ち物")
        if event == "treasure":
            topics = ("持ち物", "探索", "ゲームの進行")
        show_learning(topics, expanded=False)


st.set_page_config(page_title="Python × AI 冒険の書", page_icon="🌲")
st.html(ASSETS / "style.css")

if "adventure" not in st.session_state:
    show_title()
    st.stop()

state = st.session_state.adventure
player = state.player
rng = st.session_state.rng
job = JOBS[player.job]
items = load_items()

if state.scene == "cleared":
    show_ending(state)
    show_learning(("ゲームの進行", "クラス"))
    st.stop()

if state.scene == "forest":
    show_exploration(state, items, rng)
    st.stop()

at_ruins = state.steps >= RUINS_STEP
area = "忘れられた遺跡" if at_ruins else "はじまりの森"
if state.battle is not None and state.battle.is_boss:
    area = "闇のドラゴンとの決戦"

show_status(state, area)

if state.scene != "game_over":
    background = "ruins.png" if at_ruins else "forest.png"
    subject, subject_name = "", ""
    if state.battle is not None:
        enemy = state.battle.enemy
        subject_name = enemy.name
        subject = f"enemies/{enemy.name}.png"
        if state.battle.is_boss:
            background, subject = "arena.png", "bosses/dark_dragon.png"
    elif state.exploration_art:
        subject = f"{state.exploration_art}.png"
        subject_name = EVENT_NAMES[state.exploration_art]
    effect = st.session_state.pop("battle_effect", None)
    st.html(scene_art(background, area, player.job, subject, subject_name, effect=effect))

with st.container(key="action_panel"):
    if state.scene == "game_over":
        st.error("ゲームオーバー")
        st.button("最初からやり直す", on_click=restart, type="primary", width="stretch")
    elif state.battle is not None:
        battle = state.battle
        st.subheader(f"戦闘 · {battle.enemy.name}")
        st.progress(battle.hp / battle.enemy.hp, text=f"敵 HP {battle.hp} / {battle.enemy.hp}")
        guard_column = None
        if battle.is_boss:
            attack_column, flee_column, skill_column, guard_column = st.columns(4)
        else:
            attack_column, flee_column, skill_column = st.columns(3)
        # コールバックは画面の再描画前に実行されるので、ゲージに最新の値が出る。
        attack_column.button("攻撃", on_click=play_battle_action, args=(state, rng, attack, "slash"), type="primary", width="stretch")
        retreat_label = "決戦から退く" if battle.is_boss else "逃走"
        flee_column.button(retreat_label, on_click=play_battle_action, args=(state, rng, flee), width="stretch")
        skill_column.button(
            f"{job.skill} · MP {job.cost}",
            on_click=play_battle_action,
            args=(state, rng, use_skill, "fire" if player.job == "魔法使い" else "slash"),
            disabled=player.mp < job.cost,
            width="stretch",
        )
        if guard_column is not None:
            guard_column.button("防御", on_click=play_battle_action, args=(state, rng, guard), width="stretch")
        if battle.charging:
            st.warning(BOSS_WARNING)
        if player.mp < job.cost:
            st.caption(f"MPが不足しています（必要 MP {job.cost}）。")
    elif state.scene == "merchant":
        st.subheader("旅の商人")
        for key, item in items.items():
            with st.container(key=f"shop_art_{key}"):
                show_image(IMAGES / "items" / f"{key}.png", width=48)
            count = player.inventory.get(key, 0)
            st.button(
                f"{item.name}を買う · {item.price} G（所持 {count}）",
                key=f"buy_{key}",
                on_click=buy_item,
                args=(state, key, item),
                disabled=player.gold < item.price,
                width="stretch",
            )
        if player.gold < min(item.price for item in items.values()):
            st.caption("所持金が足りません。")
        st.button("探索に戻る", on_click=leave_merchant, args=(state,), width="stretch")
show_messages(state)
if state.scene == "battle":
    with st.expander("持ち物"):
        show_inventory(state, items, rng)
show_history(state)

if state.battle is not None:
    topics = ("戦闘", "持ち物", "クラス")
elif state.scene == "merchant" or state.exploration_art == "treasure":
    topics = ("持ち物", "探索", "ゲームの進行")
else:
    topics = ("探索", "ゲームの進行", "クラス", "持ち物")
show_learning(topics)
