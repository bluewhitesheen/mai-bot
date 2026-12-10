import os
from typing import Awaitable, Callable

import discord
from dotenv import load_dotenv

from mai_bot.find_song import find_songs_by_keyword, NO_MATCH_MESSAGE
from mai_bot.choujoukyuu import MasterChoujoukyuu
from mai_bot.message_parser import Command, SongSearch, parse_message
from mai_bot.randomsong import random_song
from mai_bot.rating import rating_message

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

Handler = Callable[[discord.Message, str], Awaitable[None]]
COMMANDS: dict[str, Handler] = {}


def command(*names: str) -> Callable[[Handler], Handler]:
    """註冊指令；第一個名稱為主要名稱，其餘為別名（不分大小寫）。"""
    def decorator(func: Handler) -> Handler:
        for name in names:
            key = name.lower()
            if key in COMMANDS:
                raise ValueError(f"duplicate command name: {name}")
            COMMANDS[key] = func
        return func
    return decorator


async def reply_songs(message: discord.Message, keyword: str, difficulty_filter=None) -> None:
    if not keyword:
        await message.reply("請在指令後面加上歌名關鍵字")
        return
    results = find_songs_by_keyword(keyword, difficulty_filter=difficulty_filter)
    await message.reply("\n\n".join(results))


@command("find", "f", "find_simple")
async def find(message: discord.Message, args: str) -> None:
    await reply_songs(message, args)


@command("find_mas_exp", "fme")
async def find_mas_exp(message: discord.Message, args: str) -> None:
    await reply_songs(message, args, difficulty_filter={"Re:MAS", "MAS", "EXP"})


@command("find_mas", "fm")
async def find_mas(message: discord.Message, args: str) -> None:
    await reply_songs(message, args, difficulty_filter={"Re:MAS", "MAS"})


@command("超上級", "choujoukyuu", "cj")
async def choujoukyuu(message: discord.Message, args: str) -> None:
    await message.reply("\n".join(MasterChoujoukyuu()))


@command("random")
async def random(message: discord.Message, args: str) -> None:
    await message.reply(random_song(args))


@command("greet")
async def greet(message: discord.Message, args: str) -> None:
    channel_name = getattr(message.channel, "name", "DM")
    await message.channel.send(f"Hi {message.author.mention}, welcome to {channel_name}!")


@command("rating", "rat", "r")
async def rating(message: discord.Message, args: str) -> None:
    await message.reply(rating_message(args))


@client.event
async def on_ready() -> None:
    print(f"{client.user}")


@client.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot:
        return

    parsed = parse_message(message.content, COMMANDS.keys())
    if isinstance(parsed, Command):
        await COMMANDS[parsed.name](message, parsed.args)
    elif isinstance(parsed, SongSearch):
        # 快速找歌；找不到時不回應，避免誤觸洗版
        results = find_songs_by_keyword(parsed.keyword)
        if results != [NO_MATCH_MESSAGE]:
            await message.reply("\n\n".join(results))


if __name__ == "__main__":
    client.run(TOKEN)
