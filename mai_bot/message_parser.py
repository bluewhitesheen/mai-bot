from typing import AbstractSet, NamedTuple, Optional

PREFIXES = ("!", "！")


class Command(NamedTuple):
    name: str
    args: str


class SongSearch(NamedTuple):
    keyword: str


def parse_message(
    content: str,
    command_names: AbstractSet[str],
) -> Optional[Command | SongSearch]:
    """解析訊息。

    - `!指令 參數` → Command（指令名稱不分大小寫）
    - `!歌名` → SongSearch（第一個字不是已知指令時）
    - `! 歌名`（前綴後緊接空白）→ 一律 SongSearch，可用來搜尋與指令同名的歌
    - 其他 → None
    """
    if not content.startswith(PREFIXES):
        return None

    body = content[1:]
    if not body.strip():
        return None

    if not body[0].isspace():
        # split() 也會切全形空白、換行
        parts = body.split(maxsplit=1)
        head = parts[0]
        rest = parts[1] if len(parts) > 1 else ""
        if head.lower() in command_names:
            return Command(head.lower(), rest.strip())

    return SongSearch(body.strip())
