import logging

import aiohttp
from discord import app_commands
from discord.ext import commands

from res.leaderboard import embed_ladder, embed_ladder_search, embed_ladder_specialist

log = logging.getLogger(__name__)


class LeaderboardCog(commands.Cog, name="Leaderboard"):
    def __init__(self, client):
        self.client = client
        self.http: aiohttp.ClientSession | None = None

    async def cog_load(self) -> None:
        self.http = aiohttp.ClientSession()

    async def cog_unload(self) -> None:
        if self.http:
            await self.http.close()

    @commands.hybrid_group(name="leaderboard", fallback="top")
    @app_commands.choices(
        stage=[
            app_commands.Choice(name="Easy (SS)", value="ss"),
            app_commands.Choice(name="Normal (SSS)", value="sss"),
            app_commands.Choice(name="Hard (SSSS)", value="ssss"),
        ]
    )
    async def leaderboard_group(self, ctx, stage: str = "sss"):
        """Top 10 leaderboard for a daily mission difficulty."""
        await ctx.defer()  # game calls can take longer than Discord's 3 s reply window
        await embed_ladder(ctx, self.http, stage)

    @leaderboard_group.command(name="specialist")
    async def lb_specialist(self, ctx):
        """Top 10 leaderboard for today's specialist mission."""
        await ctx.defer()
        await embed_ladder_specialist(ctx, self.http)

    @leaderboard_group.command(name="search")
    @app_commands.choices(
        difficulty=[
            app_commands.Choice(name="Easy (SS)", value="ss"),
            app_commands.Choice(name="Normal (SSS)", value="sss"),
            app_commands.Choice(name="Hard (SSSS)", value="ssss"),
        ]
    )
    async def lb_search(self, ctx, pilot: str, difficulty: str | None = None):
        """Find a pilot on the leaderboard. Leave difficulty blank to search all three."""
        await ctx.defer()
        await embed_ladder_search(ctx, self.http, pilot, difficulty)


async def setup(client):
    await client.add_cog(LeaderboardCog(client))
