"""画像を読み出して、背景とスプライトを1つの場面に重ねる。"""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path

from PIL import Image

IMAGES = Path(__file__).resolve().parent / "assets" / "images"
CHARACTERS = {"戦士": "warrior.png", "魔法使い": "mage.png", "盗賊": "rogue.png"}

# 素材の向きはファイル単位で判定。ドラゴンは素材のままで左向き。
MIRRORED_IN_BATTLE = {
    "characters/warrior.png",
    "characters/mage.png",
    "characters/rogue.png",
    "enemies/枝ツノうさぎ.png",
    "enemies/苔ころがし.png",
}


@lru_cache(maxsize=32)
def image_source(path: Path, modified_ns: int) -> str:
    # 更新時刻をキャッシュのキーに含めると、差し替えた画像が次の描画で反映される。
    return "data:image/png;base64," + b64encode(path.read_bytes()).decode("ascii")


def sprite(filename: str, description: str, css_class: str, *, style: str = "") -> str:
    path = IMAGES / filename
    if not path.is_file():
        return ""
    source = image_source(path, path.stat().st_mtime_ns)
    layout = f' style="{style}"' if style else ""
    return f'<img class="{css_class}" src="{source}" alt="{escape(description, quote=True)}"{layout}>'


@lru_cache(maxsize=32)
def sprite_footprint(path: Path, modified_ns: int) -> tuple[int, int, int]:
    with Image.open(path) as image:
        alpha = image.convert("RGBA").getchannel("A")
        _, top, _, bottom = alpha.getbbox() or (0, 0, image.width, image.height)
        return image.height, bottom - top, image.height - bottom


def stage_sprite(
    filename: str, description: str, css_class: str, visible_height: int, *, battle: bool
) -> str:
    path = IMAGES / filename
    if not path.is_file():
        return ""

    height, opaque_height, foot_padding = sprite_footprint(path, path.stat().st_mtime_ns)
    scale = visible_height / opaque_height
    style = f"height:{height * scale:.3f}%;--foot-padding:{foot_padding * scale:.3f}%"
    if battle and filename in MIRRORED_IN_BATTLE:
        css_class += " rpg-mirrored"
    return sprite(filename, description, css_class, style=style)


def scene_art(
    background: str,
    area: str,
    job: str,
    subject: str,
    subject_name: str,
    *,
    effect: tuple[int, str, bool] | None = None,
) -> str:
    boss = subject.startswith("bosses/")
    battle = boss or subject.startswith("enemies/")
    backdrop = sprite(background, "", "rpg-backdrop")
    hero = stage_sprite(f"characters/{CHARACTERS[job]}", job, "rpg-hero", 35, battle=battle)
    other = ""
    if subject:
        other = stage_sprite(subject, subject_name, "rpg-subject", 65 if boss else 40, battle=battle)

    effects = ""
    if battle and effect is not None:
        turn, move, counter = effect
        if move:
            effects += f'<span class="rpg-strike rpg-{move}" aria-hidden="true"></span>'
        if counter:
            effects += '<span class="rpg-strike rpg-counter" aria-hidden="true"></span>'
        effects = f'<div class="rpg-effects" data-turn="{turn}">{effects}</div>'

    stage_class = "rpg-stage rpg-boss-stage" if boss else "rpg-stage"
    return (
        f'<figure class="{stage_class}" aria-label="{escape(area, quote=True)}">'
        f'{backdrop}{hero}{other}{effects}<figcaption>{escape(area)}</figcaption></figure>'
    )
