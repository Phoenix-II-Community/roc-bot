import logging

from discord.ext import commands

from res.mods import embed_mod_info, embed_mod_rarity, embed_mod_ship

log = logging.getLogger(__name__)


class ModCog(commands.Cog, name="Mods"):
    def __init__(self, client):
        self.client = client

    @commands.Cog.listener()
    async def on_ready(self):
        log.info("Mods cog ready")

    @commands.hybrid_group(invoke_without_command=True, help="Mod commands")
    @commands.guild_only()
    async def mod(self, ctx):
        if ctx.invoked_subcommand is None:
            await ctx.send(
                "Commands: `/mod ship <ship>`, `/mod info <mod>`, `/mod rarity <rarity>`"
            )

    @mod.command(name="ship", help="List all mods for a ship")
    @commands.guild_only()
    async def ship(self, ctx, *, ship: str):
        await embed_mod_ship(self, ctx, ship)

    @mod.command(name="info", help="Details for a specific mod")
    @commands.guild_only()
    async def info(self, ctx, *, mod: str):
        await embed_mod_info(self, ctx, mod)

    @mod.command(name="rarity", help="List all mods of a given rarity")
    @commands.guild_only()
    async def rarity(self, ctx, *, rarity: str):
        await embed_mod_rarity(self, ctx, rarity)


async def setup(client) -> None:
    await client.add_cog(ModCog(client))
