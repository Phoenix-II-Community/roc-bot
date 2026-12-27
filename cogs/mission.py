import logging

from discord.ext import commands

log = logging.getLogger(__name__)


class MissionCog(commands.Cog, name="Mission"):
    """Mission commands that work from rocbot.sqlite alone, without the Firi API."""

    def __init__(self, client):
        self.client = client

    @commands.Cog.listener()
    async def on_ready(self):
        log.info("Mission cog ready")

    @commands.hybrid_command(name="next", description="Next daily mission prediction")
    @commands.guild_only()
    async def next(self, ctx):
        await ctx.send(
            "Mission prediction is temporarily unavailable while the new rotation pattern "
            "is being established. Use `/daily` to see today's missions."
        )


async def setup(client) -> None:
    await client.add_cog(MissionCog(client))
