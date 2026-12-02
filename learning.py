"""場面に合わせて表示する短い Python 教材。ゲーム状態の更新は行わない。"""

import streamlit as st

LESSONS = {
    "文字列": (
        "名前入力と変数",
        "入力された名前は文字列（str）です。name という変数に入れ、strip() で前後の空白を除きます。",
        'name = st.text_input("冒険者の名前")\nname = name.strip()',
        "app.py の show_title()",
    ),
    "職業の選択": (
        "職業と条件分岐",
        "選んだ職業は文字列で持ちます。戦闘中は if / elif / else で、使う技の処理を切り替えます。",
        'if player.job == "戦士":\n    damage = max(1, player.attack * 2 - enemy.defense)',
        "game/engine.py の use_skill()",
    ),
    "探索": (
        "random で探索イベントを選ぶ",
        "random() は 0 以上 1 未満の数を返します。実際の探索では数の範囲と探索回数からイベントを選びます。",
        'roll = rng.random()\nif roll < 0.55:\n    event = "敵と遭遇"',
        "game/engine.py の explore()",
    ),
    "戦闘": (
        "関数と勝利判定",
        "攻撃ボタンは attack() を呼びます。ダメージを処理した後、敵の HP に応じて反撃か勝利に進みます。",
        'attack(state, rng)\n# 戦闘処理の中で\nif battle.hp > 0:\n    enemy_turn(state, enemy, rng)',
        "game/engine.py の attack() と finish_turn()",
    ),
    "持ち物": (
        "辞書とリスト",
        "道具の個数は辞書に入れ、道具のキーで取り出します。冒険ログはリストに入れ、起きた順に保存します。",
        'count = player.inventory.get("potion", 0)\nstate.messages.append("回復薬を使った")',
        "game/engine.py の use_item() と game/models.py の log()",
    ),
    "クラス": (
        "キャラクターとクラス",
        "Player クラスは冒険者の名前や HP をまとめる型です。作ったインスタンスごとに別の値を持てます。",
        'hero = Player(name="ミナ")\nhero.hp -= 2',
        "game/models.py の Player",
    ),
    "ゲームの進行": (
        "再実行と session_state",
        "ボタンを押すとスクリプトが再実行されます。冒険を session_state に入れることで、その続きから描画できます。",
        'st.session_state.adventure = GameState(player)\n# 次の描画でも参照できる\nstate = st.session_state.adventure',
        "app.py の開始処理とプレイ画面",
    ),
}


def remember_learning_mode() -> None:
    st.session_state.learning_preference = st.session_state.learning_enabled


def show_learning(topics: tuple[str, ...], *, expanded: bool = True) -> None:
    # 画面遷移でウィジェットが一時的に消えても、選択を引き継ぐ。
    if "learning_enabled" not in st.session_state:
        st.session_state.learning_enabled = st.session_state.get("learning_preference", False)
    if not st.toggle("Python学習モード", key="learning_enabled", on_change=remember_learning_mode):
        return

    with st.expander("この場面の Python", expanded=expanded):
        for topic, tab in zip(topics, st.tabs(topics)):
            title, explanation, code, implementation = LESSONS[topic]
            with tab:
                st.markdown(f"**{title}**")
                st.write(explanation)
                st.code(code, language="python")
                st.caption(f"簡略化した例 · 実装は {implementation}")
