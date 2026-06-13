from discord.ext import commands

from res.mission import Mission


class DailyCog(commands.Cog, name="Daily Commands"):
    """InvaderCog"""

    def __init__(self, client):
        self.client = client

    @commands.Cog.listener()
    async def on_ready(self):
        print("Daily cog loaded...")

    @commands.hybrid_command(name="daily", description="guesses the current mission")
    @commands.guild_only()
    async def daily(self, ctx):
        await ctx.send(embed=Mission(self, "daily").embed_daily)

    @commands.hybrid_command(name="next", description="guesses the next mission")
    @commands.guild_only()
    async def next(self, ctx):
        await ctx.send(embed=Mission(self, "next").embed_daily)


async def setup(client) -> None:
    await client.add_cog(DailyCog(client))
