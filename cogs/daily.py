import logging

from discord.ext import commands

from res.firi import embed_community_mission, embed_daily_missions, embed_vip_mission

log = logging.getLogger(__name__)


class DailyCog(commands.Cog, name="Daily Commands"):
    def __init__(self, client):
        self.client = client

    @commands.Cog.listener()
    async def on_ready(self):
        log.info("Daily cog ready")

    def _http(self):
        cog = self.client.get_cog("Firi")
        return cog.http if cog else None

    @commands.hybrid_command(
        name="daily", description="Current daily missions (SS / SSS / SSSS)"
    )
    @commands.guild_only()
    async def daily(self, ctx):
        http = self._http()
        if not http:
            await ctx.send("Mission data unavailable — Firi session not loaded.")
            return
        await ctx.defer()
        await embed_daily_missions(ctx, http)

    @commands.hybrid_command(name="community", description="Current community mission")
    @commands.guild_only()
    async def community(self, ctx):
        http = self._http()
        if not http:
            await ctx.send("Mission data unavailable — Firi session not loaded.")
            return
        await ctx.defer()
        await embed_community_mission(ctx, http)

    @commands.hybrid_command(name="vip", description="Current VIP mission")
    @commands.guild_only()
    async def vip(self, ctx):
        http = self._http()
        if not http:
            await ctx.send("Mission data unavailable — Firi session not loaded.")
            return
        await ctx.defer()
        await embed_vip_mission(ctx, http)


async def setup(client) -> None:
    await client.add_cog(DailyCog(client))
