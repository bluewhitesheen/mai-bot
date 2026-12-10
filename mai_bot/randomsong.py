import json
import random
import re
from pathlib import Path
from typing import Optional

from mai_bot.find_song import chart_label, song_header
from mai_bot.util import abbr_difficulty, get_level, is_utage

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


def format_sheet(song, sheet) -> str:
    """與歌曲查詢相同的格式，但只列出抽到的那張譜面。"""
    label = chart_label(sheet.get("type", ""), sheet.get("version", ""))
    return f"{song_header(song)}\n{label}: {abbr_difficulty(sheet)} {get_level(sheet)}"


def _playable_sheets(song) -> list:
    """國際版有收錄、且不是宴譜的譜面。"""
    return [
        sheet
        for sheet in song.get("sheets", [])
        if sheet.get("type") != "utage" and _is_intl_sheet(sheet)
    ]


def random_song(arg: str = "", json_path: Path = DATA_JSON) -> str:
    """隨機抽一張譜面（排除日本限定與宴譜）。

    沒有參數時先隨機抽歌，再從該歌抽一個難度；有參數時從符合定數的譜面中抽。
    """
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    songs = [
        (song, sheets)
        for song in data.get("songs", [])
        if not is_utage(song) and (sheets := _playable_sheets(song))
    ]

    if not arg.strip():
        if not songs:
            return NO_MATCH_MESSAGE
        song, sheets = random.choice(songs)
        return format_sheet(song, random.choice(sheets))

    level_range = parse_level_range(arg)
    if level_range is None:
        return USAGE_MESSAGE
    low, high = level_range
    candidates = [
        (song, sheet)
        for song, sheets in songs
        for sheet in sheets
        if low <= round(sheet.get("internalLevelValue") or 0, 1) <= high
    ]
    if not candidates:
        return NO_MATCH_MESSAGE
    return format_sheet(*random.choice(candidates))
