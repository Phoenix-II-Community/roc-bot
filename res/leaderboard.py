"""Leaderboard embed builders for the Firi Games API."""

import asyncio
from types import SimpleNamespace

import discord
from p2client import (
    current_day_number,
    fetch_stage_ids,
    fetch_total,
    get_leaderboard_ranks,
    get_session,
    get_stage_intel,
    parse_ladder_entries,
    resilient,
    resolve_stage_id,
)
from rapidfuzz import process as fuzz

from res.common import customemoji, sanitise_input
from res.data import apex_ships, ships_name_by_num
from res.firi import stages_or_reply
from res.firi_display import _specialist_heading, _stage_title_parts

# Build ship_id → list of apex rank labels in game order (apex_num ascending = apex index order).
_apex_pairs: dict[int, list[tuple[int, str]]] = {}
for _r in apex_ships:
    _apex_pairs.setdefault(_r["id"], []).append((_r["apex_num"], _r["rank"]))
_ship_apex_ranks: dict[int, list[str]] = {
    sid: [rank for _, rank in sorted(pairs)] for sid, pairs in _apex_pairs.items()
}


def _ship_apex_str(e: dict, ns=None) -> str:
    """Return ship emoji (with apex rank if present) for a leaderboard entry."""
    ship_id = e.get("ship_id", 0)
    if not ship_id:
        return ""
    try:
        name = ships_name_by_num[ship_id - 1]
    except IndexError:
        name = f"#{ship_id}"
    apex_idx = e.get("apex_idx", 0)
    ranks = _ship_apex_ranks.get(ship_id, [])
    if apex_idx and apex_idx <= len(ranks):
        rank = ranks[apex_idx - 1]
        if ns:
            apex_emoji_name = sanitise_input(name.lower() + rank.upper())
            emoji = discord.utils.get(ns.client.emojis, name=apex_emoji_name)
            if emoji:
                return str(emoji)
        return f"{name} {rank}"
    if ns:
        label = str(customemoji(ns, name))
        if not label.startswith("["):
            return label
    return name


def _mods_str(e: dict) -> str:
    """Format the entry's mod loadout as a compact display string."""
    mods = e.get("mods", [])
    if not mods:
        return ""
    # apex mod (MOD_APEX_*) is always last — mark it distinctly
    regular = [m for m in mods if not m.endswith("❆")]
    apex = [m for m in mods if m.endswith("❆")]
    parts = regular
    if apex:
        parts = regular + [f"**{apex[0]}**"]
    return " · ".join(parts)


async def fetch_ladder(
    http, session: str, stage_id: str, count: int | None = None
) -> list[dict]:
    """Fetch and parse leaderboard entries for a single stage.

    If count is given, fetches exactly that many entries.
    If count is None, paginates in batches of 500 until all entries are retrieved.
    """
    total = await fetch_total(http, session, stage_id)
    await get_stage_intel(http, session, stage_id)

    if count is not None:
        raw = await get_leaderboard_ranks(
            http, session, stage_id, offset=1, count=count
        )
        return parse_ladder_entries(raw)

    page_size = 500
    all_entries: list[dict] = []
    offset = 1
    while offset <= total:
        raw = await get_leaderboard_ranks(
            http, session, stage_id, offset=offset, count=page_size
        )
        page = parse_ladder_entries(raw, offset=offset)
        if not page:
            break
        all_entries.extend(page)
        offset += page_size

    return all_entries


def _mission_max_score(entries: list[dict]) -> int:
    """Return the highest score across entries — shared by all completers."""
    return max((e.get("score", 0) for e in entries), default=0)


def _progress_display(e: dict, max_score: int) -> str:
    """Return '✓' if the entry's score matches the mission max, else the act-wave string."""
    score = e.get("score", 0)
    if max_score and score == max_score:
        return "✓"
    return e["progress"]


_MAX_ENTRIES = 100
_PAGE_SIZE = 10
_DESC_LIMIT = 4096


def _fmt_entry(e: dict, ns=None, max_score: int = 0, highlight: bool = False) -> str:
    progress = _progress_display(e, max_score)
    ship = _ship_apex_str(e, ns)
    name = f"**{e['pilot']}**" if highlight else e["pilot"]
    ship_part = f" {ship}" if ship else ""
    return f"**{e['rank']}.** {progress} `{e['time_str']}`{ship_part} {name}"


class LadderView(discord.ui.View):
    """Paginated leaderboard view. Pages are pre-rendered at construction; buttons just swap them."""

    def __init__(
        self, entries: list[dict], ns, max_score: int, title: str, colour: int
    ):
        super().__init__(timeout=120)
        self.title = title
        self.colour = colour
        self.page = 0
        self.pages = self._paginate(entries, ns, max_score)
        self.total = len(entries)
        self._refresh_buttons()

    def _paginate(
        self, entries: list[dict], ns, max_score: int
    ) -> list[tuple[int, int, str]]:
        """Pre-render entries into pages of up to _PAGE_SIZE entries."""
        pages = []
        for i in range(0, len(entries), _PAGE_SIZE):
            chunk = entries[i : i + _PAGE_SIZE]
            desc = "\n".join(_fmt_entry(e, ns, max_score) for e in chunk)
            pages.append((chunk[0]["rank"], chunk[-1]["rank"], desc))
        return pages or [(0, 0, "—")]

    def _refresh_buttons(self) -> None:
        self.prev_btn.disabled = self.page == 0
        self.next_btn.disabled = self.page >= len(self.pages) - 1

    def build_embed(self) -> discord.Embed:
        first, last, desc = self.pages[self.page]
        embed = discord.Embed(title=self.title, description=desc, colour=self.colour)
        embed.set_footer(
            text=f"Ranks {first}–{last} · Page {self.page + 1}/{len(self.pages)} · {self.total} fetched"
        )
        return embed

    @discord.ui.button(label="◀", style=discord.ButtonStyle.secondary)
    async def prev_btn(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.page -= 1
        self._refresh_buttons()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    @discord.ui.button(label="▶", style=discord.ButtonStyle.secondary)
    async def next_btn(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.page += 1
        self._refresh_buttons()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)


async def embed_ladder(ctx, http, stage: str = "sss") -> None:
    """Fetch top 100 leaderboard for a single difficulty, paginated."""

    async def _do():
        fetch_stage_ids(http)
        stage_id = resolve_stage_id(stage, current_day_number())
        session = await get_session(http)
        return resolve_stage_id(stage, current_day_number()), await fetch_ladder(
            http, session, stage_id, count=_MAX_ENTRIES
        )

    try:
        stage_id, entries = await resilient(http, _do)
    except Exception as e:
        await ctx.send(f"Error fetching leaderboard: {e}")
        return

    if not entries:
        await ctx.send(f"No entries found for `{stage_id}`.")
        return

    _, tier, day, colour = _stage_title_parts(stage_id)
    ns = SimpleNamespace(client=ctx.bot)
    marshal = customemoji(ns, "marshal")
    max_score = _mission_max_score(entries)
    view = LadderView(
        entries, ns, max_score, f"{marshal} {tier} · Mission {day}", colour
    )
    await ctx.send(embed=view.build_embed(), view=view)


async def embed_ladder_specialist(ctx, http) -> None:
    """Fetch top 10 leaderboard for today's specialist mission."""
    stages = await stages_or_reply(ctx, http)
    if stages is None:
        return

    specialist = next(
        (
            s
            for s in stages
            if "daily-marshal" in s["name"] and s.get("specialist_ship_ids")
        ),
        None,
    )
    if specialist is None:
        await ctx.send("No specialist mission found today.")
        return

    stage_id = specialist["name"]
    ship_ids: list[int] = specialist["specialist_ship_ids"]
    ns = SimpleNamespace(client=ctx.bot)
    heading = _specialist_heading(ship_ids, ns)

    async def _do():
        session = await get_session(http)
        return await fetch_ladder(http, session, stage_id, count=_MAX_ENTRIES)

    try:
        entries = await resilient(http, _do)
    except Exception as e:
        await ctx.send(f"Error fetching leaderboard: {e}")
        return

    if not entries:
        await ctx.send("No entries found for today's specialist mission.")
        return

    _, tier, day, colour = _stage_title_parts(stage_id)
    marshal = customemoji(ns, "marshal")
    max_score = _mission_max_score(entries)
    view = LadderView(
        entries,
        ns,
        max_score,
        f"{marshal} {tier} Specialist {heading} · Mission {day}",
        colour,
    )
    await ctx.send(embed=view.build_embed(), view=view)


async def embed_ladder_search(ctx, http, pilot: str, stage: str | None = None) -> None:
    """Search for a pilot across one or all difficulties and show their position."""
    fetch_stage_ids(http)
    day = current_day_number()
    difficulties = [stage] if stage else ["ss", "sss", "ssss"]
    stage_ids = [resolve_stage_id(s, day) for s in difficulties]

    async def _do():
        session = await get_session(http)
        return await asyncio.gather(
            *[fetch_ladder(http, session, sid) for sid in stage_ids],
            return_exceptions=True,
        )

    try:
        results = await resilient(http, _do)
    except Exception as e:
        await ctx.send(f"Error fetching leaderboard: {e}")
        return

    ns = SimpleNamespace(client=ctx.bot)
    marshal = customemoji(ns, "marshal")
    all_diff = stage is None
    summary_lines = []
    found_any = False
    matched_name = None

    for sid, entries in zip(stage_ids, results, strict=True):
        if isinstance(entries, BaseException) or not entries:
            continue
        names = [e["pilot"] for e in entries]
        result = fuzz.extractOne(pilot, names, score_cutoff=40, processor=str.lower)
        if not result:
            continue
        found_any = True
        matched_name = result[0]
        idx = names.index(matched_name)
        e = entries[idx]
        _, tier, day_str, colour = _stage_title_parts(sid)

        max_score = _mission_max_score(entries)
        if all_diff:
            progress = _progress_display(e, max_score)
            ship = _ship_apex_str(e, ns)
            ship_part = f" {ship}" if ship else ""
            summary_lines.append(
                f"**{tier}** rank **{e['rank']}** {progress} `{e['time_str']}`{ship_part}"
            )
        else:
            start = max(0, idx - 3)
            end = min(len(entries), idx + 4)
            window = entries[start:end]
            desc = "\n".join(
                _fmt_entry(w, ns, max_score, highlight=(w["pilot"] == matched_name))
                for w in window
            )
            embed = discord.Embed(
                title=f"{marshal} {tier} · Mission {day_str}",
                description=desc,
                colour=colour,
            )
            embed.set_footer(
                text=f"Ranks {window[0]['rank']}–{window[-1]['rank']} of {len(entries)} fetched"
            )
            await ctx.send(embed=embed)

    if all_diff and summary_lines:
        _, _, day_str, _ = _stage_title_parts(stage_ids[0])
        embed = discord.Embed(
            title=f"{marshal} {matched_name} · Mission {day_str}",
            description="\n".join(summary_lines),
            colour=0x58A6FF,
        )
        await ctx.send(embed=embed)

    if not found_any:
        counts = {
            sid: len(e) if not isinstance(e, BaseException) else 0
            for sid, e in zip(stage_ids, results, strict=True)
        }
        detail = ", ".join(
            f"{sid.split('/')[-1]}: {n} entries" for sid, n in counts.items()
        )
        await ctx.send(f"Pilot `{pilot}` not found. ({detail})")
