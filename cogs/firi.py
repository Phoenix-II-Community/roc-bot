import logging

import aiohttp
import discord
import p2client
from discord import app_commands
from discord.ext import commands, tasks

from res.firi import embed_mods
from res.userdb import (
    get_accounts,
    get_all_notification_subscriptions,
    init_db,
    link_account,
    unlink_account,
    update_last_rank,
    update_pilot_name,
)

log = logging.getLogger(__name__)


class LinkConfirmView(discord.ui.View):
    def __init__(
        self, author_id: int, matched: str, firi_player_id: str | None, preview: str
    ):
        super().__init__(timeout=60)
        self.author_id = author_id
        self.matched = matched
        self.firi_player_id = firi_player_id
        self.preview = preview
        self.message: discord.Message | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "This confirmation isn't for you.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Yes, that's me", style=discord.ButtonStyle.green)
    async def confirm(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        msg = await link_account(str(self.author_id), self.matched, self.firi_player_id)
        await interaction.response.edit_message(content=msg, view=None)

    @discord.ui.button(label="No, cancel", style=discord.ButtonStyle.red)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="Link cancelled.", view=None)

    async def on_timeout(self):
        if self.message:
            await self.message.edit(
                content=f"{self.preview}\n-# Confirmation timed out.", view=None
            )


class FiriCog(commands.Cog, name="Firi"):
    def __init__(self, client):
        self.client = client
        self.http: aiohttp.ClientSession | None = None

    async def cog_load(self) -> None:
        init_db()
        self.http = aiohttp.ClientSession()
        try:
            await p2client.login(self.http)
            log.info("Signed in at startup")
        except Exception as e:
            log.warning("Startup sign-in failed, will retry on first command: %s", e)
        self.rank_checker.start()

    async def cog_unload(self) -> None:
        self.rank_checker.cancel()
        if self.http:
            await self.http.close()

    @tasks.loop(minutes=30)
    async def rank_checker(self):
        """Check stored subscriptions for rank changes and auto-refresh pilot names."""
        from p2client import (
            current_day_number,
            fetch_stage_ids,
            get_session,
            resolve_stage_id,
        )

        from res.leaderboard import fetch_ladder

        subscriptions = await get_all_notification_subscriptions()
        if not subscriptions or self.http is None:
            return

        try:
            fetch_stage_ids(self.http)
            day = current_day_number()
            session = await get_session(self.http)
        except Exception as e:
            log.warning("rank_checker: session error: %s", e)
            return

        # Fetch each difficulty once, cache by stage_id
        needed = {resolve_stage_id(s["difficulty"], day) for s in subscriptions}
        leaderboards: dict[str, list] = {}
        for sid in needed:
            try:
                leaderboards[sid] = await fetch_ladder(self.http, session, sid)
            except Exception as e:
                log.warning("rank_checker: fetch error %s: %s", sid, e)
                leaderboards[sid] = []

        for sub in subscriptions:
            sid = resolve_stage_id(sub["difficulty"], day)
            entries = leaderboards.get(sid, [])
            if not entries:
                continue

            player_id = sub.get("firi_player_id")
            entry = next(
                (e for e in entries if player_id and e.get("identifier") == player_id),
                None,
            )
            if not entry:
                continue

            # Auto-refresh name if it changed
            if entry["pilot"] != sub["pilot_name"]:
                log.info(
                    "rank_checker: pilot renamed %r -> %r",
                    sub["pilot_name"],
                    entry["pilot"],
                )
                await update_pilot_name(sub["discord_id"], sub["slot"], entry["pilot"])

            # Rank-loss notification (TODO: DM the user)
            current_rank = entry.get("rank")
            last_rank = sub.get("last_rank")
            if current_rank and last_rank and current_rank > last_rank:
                log.info(
                    "rank_checker: rank loss %s %s #%s -> #%s",
                    entry["pilot"],
                    sub["difficulty"].upper(),
                    last_rank,
                    current_rank,
                )
                # TODO: await self.client.get_user(int(sub["discord_id"])).send(...)

            if current_rank:
                await update_last_rank(
                    sub["discord_id"], sub["slot"], sub["difficulty"], current_rank
                )

    @rank_checker.before_loop
    async def before_rank_checker(self):
        await self.client.wait_until_ready()

    @commands.hybrid_group(name="firi", fallback="help")
    async def firi_group(self, ctx):
        await ctx.send(
            "Firi Games API commands:\n"
            "  `/firi link <pilot>` — link your Discord to a pilot name (exact match, capitalisation ignored)\n"
            "  `/firi unlink [slot]` — remove a linked account\n"
            "  `/firi whoami` — show your linked accounts\n"
            "  `/firi mods <stage_id>` — leaderboard mod distribution\n"
            "  Owner: `!firi-reauth`, `!firi-session`, `!firi-debug`"
        )

    @firi_group.command(name="link")
    @app_commands.describe(
        pilot="Your pilot name exactly as it appears on the leaderboard"
    )
    async def firi_link(self, ctx, pilot: str):
        """Link your Discord account to your Firi Games pilot name."""
        if self.http is None:
            await ctx.send("The bot is still starting up; try again in a moment.")
            return
        await (
            ctx.defer()
        )  # fetches all three ladders: longer than Discord's 3 s reply window
        import asyncio

        from p2client import (
            current_day_number,
            fetch_stage_ids,
            get_session,
            resolve_stage_id,
        )

        from res.leaderboard import fetch_ladder

        try:
            fetch_stage_ids(self.http)
            day = current_day_number()
            session = await get_session(self.http)
            stage_ids = [resolve_stage_id(s, day) for s in ("ss", "sss", "ssss")]
            all_entries = await asyncio.gather(
                *[fetch_ladder(self.http, session, sid) for sid in stage_ids],
                return_exceptions=True,
            )
        except Exception as e:
            await ctx.send(f"Could not fetch leaderboards: {e}")
            return

        matched = None
        firi_player_id = None
        entry = None
        for entries in all_entries:
            if isinstance(entries, BaseException) or not entries:
                continue
            hit = next(
                (e for e in entries if e["pilot"].lower() == pilot.lower()), None
            )
            if hit:
                matched = hit["pilot"]
                firi_player_id = hit.get("identifier") or None
                entry = hit
                break

        if not matched or entry is None:
            await ctx.send(
                f"Pilot `{pilot}` not found on today's leaderboards. "
                f"Check the spelling matches exactly — capitalisation is ignored."
            )
            return

        rank_str = f" · rank **#{entry['rank']}**" if entry.get("rank") else ""
        time_str = f" · `{entry['time_str']}`" if entry.get("time_str") else ""
        progress_str = f" · {entry['progress']}" if entry.get("progress") else ""
        preview = f"Found: **{matched}**{rank_str}{time_str}{progress_str}"
        view = LinkConfirmView(ctx.author.id, matched, firi_player_id, preview)
        view.message = await ctx.send(f"{preview}\nIs this you?", view=view)

    @firi_group.command(name="unlink")
    @app_commands.choices(
        slot=[
            app_commands.Choice(name="Slot 1", value=1),
            app_commands.Choice(name="Slot 2", value=2),
        ]
    )
    async def firi_unlink(self, ctx, slot: int = 1):
        """Unlink a Firi Games account from your Discord (slot 1 or 2)."""
        msg = await unlink_account(str(ctx.author.id), slot)
        await ctx.send(msg)

    @firi_group.command(name="whoami")
    async def firi_whoami(self, ctx):
        """Show your linked Firi Games accounts."""
        accounts = await get_accounts(str(ctx.author.id))
        if not accounts:
            await ctx.send(
                "You have no linked accounts. Use `/firi link <pilot>` to add one."
            )
            return
        lines = [
            f"Slot {a['slot']}: **{a['pilot_name']}**"
            + (f" (`{a['firi_player_id']}`)" if a["firi_player_id"] else "")
            for a in accounts
        ]
        await ctx.send("\n".join(lines))

    @firi_group.command(name="mods")
    async def firi_mods(self, ctx, stage_id: str):
        """Ship + apex-mod distribution from the top leaderboard players."""
        await ctx.defer()
        await embed_mods(ctx, self.http, stage_id)


async def setup(client):
    await client.add_cog(FiriCog(client))
