import json
import random
import re
from pathlib import Path
from typing import Optional

from mai_bot.util import abbr_difficulty, is_utage

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_JSON = BASE_DIR / "data.json"

USAGE_MESSAGE = "用法：!random 或 !random <等級/定數>，例如 !random 13、!random 13+、!random 13.6"
NO_MATCH_MESSAGE = "找不到符合條件的譜面"

_LEVEL_RE = re.compile(r"^(\d{1,2})(\+|\.\d)?$")


def parse_level_range(arg: str) -> Optional[tuple[float, float]]:
    """把參數轉成定數範圍（含兩端）；格式不合時回傳 None。

    - `13`   → 13.0 ~ 13.5（7 以下沒有 +，整個 x.0 ~ x.9）
    - `13+`  → 13.6 ~ 13.9
    - `13.6` → 13.6
    """
    m = _LEVEL_RE.match(arg.strip().replace("＋", "+"))
    if not m:
        return None
    base = int(m.group(1))
    suffix = m.group(2)
    if suffix is None:
        return (base, base + (0.5 if base >= 7 else 0.9))
    if suffix == "+":
        return (base + 0.6, base + 0.9)
    value = float(f"{base}{suffix}")
    return (value, value)


def _is_intl_sheet(sheet) -> bool:
    return sheet.get("regions", {}).get("intl") is True


def format_song(song) -> str:
    name = song.get("songId", "")
    artist = song.get("artist", "")
    version = song.get("version", "")
    return f"{name} - {artist} - {version}"


def format_sheet(song, sheet) -> str:
    chart_type = "DX" if sheet.get("type") == "dx" else "ST"
    level = sheet.get("internalLevelValue") or 0
    return f"{song.get('songId', '')} [{chart_type}] / {abbr_difficulty(sheet)} ({level:.1f})"


def random_song(arg: str = "", json_path: Path = DATA_JSON) -> str:
    """隨機抽歌（排除日本限定與宴譜）；有參數時依定數抽譜面。"""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    songs = [song for song in data.get("songs", []) if not is_utage(song)]

    if not arg.strip():
        candidates = [
            format_song(song)
            for song in songs
            if any(_is_intl_sheet(sheet) for sheet in song.get("sheets", []))
        ]
    else:
        level_range = parse_level_range(arg)
        if level_range is None:
            return USAGE_MESSAGE
        low, high = level_range
        candidates = [
            format_sheet(song, sheet)
            for song in songs
            for sheet in song.get("sheets", [])
            if sheet.get("type") != "utage"
            and _is_intl_sheet(sheet)
            and low <= round(sheet.get("internalLevelValue") or 0, 1) <= high
        ]

    if not candidates:
        return NO_MATCH_MESSAGE
    return random.choice(candidates)
