import json
from pathlib import Path
from typing import AbstractSet, Callable, Optional

from mai_bot.normalize import normalize_title
from mai_bot.util import get_level, is_intl, is_jp, is_utage, abbr_difficulty, abbr_version, abbr_variety

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_JSON = BASE_DIR / "data.json"
# 人工維護的別名：{"songId": ["別名一", "別名二", ...]}
ALIASES_JSON = BASE_DIR / "aliases.json"
NO_MATCH_MESSAGE = "No matches found"


def song_header(song) -> str:
    """歌名 (分類, BPM xxx)"""
    tags = abbr_variety(song.get("category", ""))
    bpm = song.get("bpm")
    if bpm is not None:
        tags += f", BPM {bpm}"
    # 有一首歌的歌名就是一個全形空白，直接輸出會看不到
    name = song.get("songId", "")
    return f"{name if name.strip() else '（空白）'} ({tags})"


def chart_label(sheet_type: str, version: str) -> str:
    """ST(版本) 或 DX(版本)"""
    prefix = "DX" if sheet_type == "dx" else "ST"
    return f"{prefix}({abbr_version(version)})"


def find_difficulties(
    song,
    difficulty_filter: Optional[AbstractSet[str]] = None,
) -> str:
    dif_st = []
    dif_dx = []
    version_std = ""
    version_dx = ""
    for sheet in song.get("sheets", []):
        version = sheet.get("version", "")
        sheet_type = sheet.get("type", "")
        difficulty = abbr_difficulty(sheet)
        if difficulty_filter is not None and difficulty not in difficulty_filter:
            continue
        level = get_level(sheet)

        if sheet_type == "std":
            if not version_std:
                version_std = version
            dif_st.append(f"{difficulty} {level}")
        elif sheet_type == "dx":
            if not version_dx:
                version_dx = version
            dif_dx.append(f"{difficulty} {level}")

    dif_results = []
    if dif_st:
        dif_st = dif_st[::-1]
        dif_results.append(f"{chart_label('std', version_std)}: " + " / ".join(dif_st))
    if dif_dx:
        dif_dx = dif_dx[::-1]
        dif_results.append(f"{chart_label('dx', version_dx)}: " + " / ".join(dif_dx))

    return "\n".join(dif_results) if dif_results else "none"


def is_subsequence(needle: str, haystack: str) -> bool:
    """needle 的每個字元都依序出現在 haystack 中（不必相連）。"""
    it = iter(haystack)
    return all(c in it for c in needle)


def find_songs_by_keyword(
    keyword: str,
    difficulty_filter: Optional[AbstractSet[str]] = None,
    json_path=DATA_JSON,
) -> list[str]:
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(ALIASES_JSON, "r", encoding="utf-8") as f:
        aliases = json.load(f)

    # 比對用正規化後的字串，輸出仍用原歌名
    keyword_norm = normalize_title(keyword)

    def collect(is_match: Callable[[str], bool]) -> list:
        found = []
        for song in data.get("songs", []):
            song_id = song.get("songId", "")
            song_norm = normalize_title(song_id)
            # 別名與歌名同一層比對，否則 cosmic 會先被其他歌名攔截，找不到 CO5M1C R4ILR0AD
            names = [song_norm, *map(normalize_title, aliases.get(song_id, []))]
            if any(map(is_match, names)) and not is_utage(song):
                difficulties = find_difficulties(song, difficulty_filter=difficulty_filter)
                if difficulty_filter is not None and difficulties == "none":
                    continue
                if is_intl(song):
                    found.append((names, song_header(song), difficulties, 0))
                elif is_jp(song):
                    found.append((names, song_header(song), difficulties, 1))
        return found

    matches = collect(lambda song_norm: keyword_norm in song_norm)
    if not matches:
        # 子字串找不到時，改用縮寫比對：關鍵字的字元依序出現即可（例：幸隱 → 幸せになれる隠し…）
        matches = collect(lambda song_norm: is_subsequence(keyword_norm, song_norm))

    def sort_key(names: list[str]) -> tuple[int, str]:
        is_prefix = any(name.startswith(keyword_norm) for name in names)
        return (0 if is_prefix else 1, names[0])

    # item list: [normalized song_id + aliases, header, difficulties, 0=intl/1=jp]
    matches.sort(key=lambda item: (sort_key(item[0]), item[3]))

    max_results = 5
    results = []

    for _names, header, difficulties, region_type in matches[:max_results]:
        if region_type == 1:
            header = f"[JAPAN_ONLY] {header}"
        results.append(f"{header}\n{difficulties}")

    if len(matches) > max_results:
        results.append(f"符合條件之歌曲有 {len(matches)} 筆，僅顯示前五筆結果")

    if not results:
        return [NO_MATCH_MESSAGE]
    return results
