"""Every extension loads into a bot that never connects, and registers its commands."""

import discord
import pytest
from discord.ext import commands, tasks

from cogs import EXTENSIONS

NEEDS_P2CLIENT = {"cogs.firi", "cogs.leaderboard", "cogs.daily"}


@pytest.fixture
def offline(monkeypatch):
    """No sign-in and no background loops while cogs load."""
    monkeypatch.setattr(tasks.Loop, "start", lambda self, *a, **k: None)
    try:
        import p2client
    except ImportError:
        return False

    async def no_login(*a, **k):
        return None

    monkeypatch.setattr(p2client, "login", no_login)
    return True


async def test_all_extensions_load(offline):
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    wanted = [e for e in EXTENSIONS if offline or e not in NEEDS_P2CLIENT]
    try:
        for ext in wanted:
            await bot.load_extension(ext)
        names = {c.name for c in bot.commands}
        for expected in ("apex", "mod", "ship", "zen", "aura", "weapon", "price"):
            assert expected in names, f"/{expected} missing"
        if offline:
            for expected in (
                "daily",
                "community",
                "vip",
                "leaderboard",
                "firi",
                "next",
            ):
                assert expected in names, f"/{expected} missing"
    finally:
        for ext in list(bot.extensions):
            await bot.unload_extension(ext)
        await bot.close()


async def test_weapon_subcommands():
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    try:
        await bot.load_extension("cogs.weapon")
        group = bot.get_command("weapon")
        assert isinstance(group, commands.Group)
        subs = {c.name for c in group.commands}
        assert subs == {
            "affinity",
            "damage",
            "highimpact",
            "armorpiercing",
            "shieldbreaker",
        }
    finally:
        await bot.close()


async def test_owner_cog_loads():
    """Not in EXTENSIONS (off by default), but it must still load cleanly."""
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    try:
        await bot.load_extension("cogs.owner")
        names = {c.name for c in bot.commands}
        assert {"load", "unload", "reload", "shutdown", "me"} <= names
    finally:
        await bot.close()
