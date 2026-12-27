#!/usr/bin/env python3
import asyncio
import logging
from typing import Literal

import discord
import discord.ext.commands
from discord import app_commands
from discord.ext import commands
from discord.utils import get

import settings
from cogs import EXTENSIONS

log = logging.getLogger(__name__)

try:
    import p2client

    p2client.configure(settings)
except ImportError:
    p2client = None

############################################################################
# OTEL tracing
############################################################################


############################################################################
# local logging
############################################################################
# discord.log (rewritten each start): discord.py at DEBUG, the bot's own modules at INFO.
# Console: INFO and above. Turn on a module's debug lines with e.g.
# logging.getLogger("res.common").setLevel(logging.DEBUG).
_file_handler = logging.FileHandler(filename="discord.log", encoding="utf-8", mode="w")
_file_handler.setFormatter(
    logging.Formatter("%(asctime)s:%(levelname)s:%(name)s: %(message)s")
)
_console_handler = logging.StreamHandler()
_console_handler.setLevel(logging.INFO)
_console_handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[_file_handler, _console_handler])
logging.getLogger("discord").setLevel(logging.DEBUG)

intents = discord.Intents.all()

initial_extensions = list(EXTENSIONS)

# Private owner-only debug commands: present only where p2client is installed.
if p2client is not None:
    initial_extensions.append("p2client.discord_debug")


async def load():
    failed = []
    for extension in initial_extensions:
        try:
            await client.load_extension(extension)
        except Exception:
            log.exception("Failed to load extension %s", extension)
            failed.append(extension)
    loaded = len(initial_extensions) - len(failed)
    log.info(
        "Loaded %d/%d extensions, %d commands%s",
        loaded,
        len(initial_extensions),
        len(client.commands),
        f" (failed: {', '.join(failed)})" if failed else "",
    )


class RocBot(commands.Bot):
    def __init__(self) -> None:
        super().__init__(
            command_prefix="!",
            intents=discord.Intents.all(),
            # NinjaPanda ID, change to yours while running.
            description="Pheonix 2 iOS information bot",
            owner_ids=[getattr(settings, "BOT_OWNER_ID", 330274890802266112)],
        )

    async def setup_hook(self) -> None:
        await load()


client = RocBot()


# Here we load our extensions(cogs) listed above in [initial_extensions].
async def main():
    async with client:
        await client.start(settings.discordkey)


@client.event
async def on_ready():
    """http://discordpy.readthedocs.io/en/rewrite/api.html#discord.on_ready"""

    # Changes our bots Playing Status. type=1(streaming) for a standard game you could remove type and url.
    game = discord.Game("Flying Centurion")
    await client.change_presence(status=discord.Status.online, activity=game)
    # on_ready also fires after a reconnect, so this line can appear more than once.
    log.info("Ready as %s in %d servers", client.user, len(client.guilds))


################################################################
####                      Bot commands                      ####
################################################################


# If a message receives the :el: emoji, then the bot should add it's own :el: reaction
@client.event
async def on_reaction_add(reaction, user):
    # we do not want the bot to react to its own reaction
    if user == client.user:
        return
    elif str(reaction.emoji) == "<:el:373097097727049728>":
        emoji = get(client.emojis, name="el")
        await reaction.message.add_reaction(emoji)
        return
    elif str(reaction.emoji) == "<:ogonisfine:583241232768303105>":
        emoji = get(client.emojis, name="ogonisfine")
        await reaction.message.add_reaction(emoji)
        return


# If someone uses the :el: emoji in a message then the bot should add it's own :el: reaction to the message.
@client.event
async def on_message(message):
    await client.process_commands(message)
    # we do not want the bot to reply to itself
    if message.author == client.user:
        return
    if ":el:" in message.content:
        emoji = get(client.emojis, name="el")
        await message.add_reaction(emoji)
    elif "ogon is fine" in message.content:
        emoji = get(client.emojis, name="ogonisfine")
        await message.add_reaction(emoji)
        return


@client.hybrid_command(hidden=True)
@app_commands.default_permissions(
    administrator=True
)  # hidden from non-admins' slash list
@commands.is_owner()
async def test(ctx):
    """Owner-only check that hybrid (prefix and slash) commands work."""
    await ctx.send("This is a hybrid command!")


@client.command(name="sync")
@commands.guild_only()
@commands.is_owner()
async def sync(
    ctx: commands.Context,
    guilds: commands.Greedy[discord.Object],
    spec: Literal["~", "*", "^"] | None = None,
) -> None:
    """Sync slash commands.

    !sync        — global
    !sync ~      — this guild only
    !sync *      — copy global to guild, then sync guild
    !sync ^      — clear guild commands, then sync guild
    !sync <id>   — sync specific guild(s) by ID
    """
    if not guilds:
        match spec:
            case "~":
                synced = await ctx.bot.tree.sync(guild=ctx.guild)
            case "*":
                ctx.bot.tree.copy_global_to(guild=ctx.guild)
                synced = await ctx.bot.tree.sync(guild=ctx.guild)
            case "^":
                ctx.bot.tree.clear_commands(guild=ctx.guild)
                await ctx.bot.tree.sync(guild=ctx.guild)
                synced = []
            case _:
                synced = await ctx.bot.tree.sync()
        scope = "globally" if spec is None else "to this guild"
        await ctx.send(f"Synced {len(synced)} commands {scope}.")
        return

    succeeded = 0
    for guild in guilds:
        try:
            await ctx.bot.tree.sync(guild=guild)
            succeeded += 1
        except discord.HTTPException:
            pass
    await ctx.send(f"Synced {succeeded}/{len(guilds)} guilds.")


try:
    asyncio.run(main())
except KeyboardInterrupt:
    log.info("Stopped (Ctrl-C)")
