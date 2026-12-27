"""Embed builders and helpers for game data commands."""

import io
from types import SimpleNamespace

import discord
from p2client import (
    ClientOutdated,
    fetch_stages,
    get_leaderboard_mod_stats,
    get_session,
    resilient,
    stage_intel,
)

from res.common import customemoji
from res.data import ships_all
from res.firi_display import _game_ship_name, _specialist_heading, _stage_title_parts
from res.mission_image import render_stage
from res.sqlite_util import log_mission

OUTDATED_MSG = (
    "The game is asking for a newer app version, so live mission data is unavailable "
    "until the bot is updated."
)


async def stages_or_reply(ctx, http) -> list[dict] | None:
    """Today's stages, or None after telling the user why they're unavailable."""
    try:
        stages = await fetch_stages(http)
    except ClientOutdated:
        await ctx.send(OUTDATED_MSG)
        return None
    if stages is None:
        await ctx.send("Error fetching mission data.")
    return stages


async def embed_mods(ctx, http, stage_id: str) -> None:
    """Fetch leaderboard mod distribution and send embed."""

    async def _do():
        session = await get_session(http)
        return await get_leaderboard_mod_stats(http, session, stage_id)

    try:
        mods = await resilient(http, _do)
        if not mods:
            await ctx.send(
                "No mod data available. Run `!firi-debug <stage_id>` for diagnostics."
            )
            return
        lines = []
        for ship, mod_counts in sorted(mods.items()):
            for mod, count in sorted(mod_counts.items(), key=lambda x: -x[1]):
                lines.append(f"{ship} — {mod}: {count}")
        embed = discord.Embed(
            title=f"Leaderboard Mods — {stage_id}",
            description="\n".join(lines) or "No data",
        )
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Error fetching leaderboard mods: {e}")


# ---------------------------------------------------------------------------
# Mission embeds
# ---------------------------------------------------------------------------

_DIFF_ORDER = {"easy": 0, "normal": 1, "hard": 2}
_DIFF_STAR = {"easy": "S2", "normal": "S3", "hard": "S4"}
_COMMUNITY_COLOUR = 0x5865F2
_VIP_COLOUR = 0xFFD700


def _specialist_label(ship_ids: list[int]) -> str:
    """Return a display line for specialist ship pool.

    Single ship  → "Ship: Buhloo"
    Pool of ships → "Ships (Phalanx): 502-Q8 · Valkyrie · ..."
    The aura theme is derived from the common aura of the pool ships in the
    fan DB. If there is no common aura (shouldn't happen) just lists names.
    """
    names = [_game_ship_name(sid) for sid in ship_ids]
    if len(ship_ids) == 1:
        return f"Ship: {names[0]}"
    ship_map = {s["name"]: (s["aura"], s["zen"]) for s in ships_all}
    matched = [ship_map[n] for n in names if n in ship_map]
    auras = {a for a, _ in matched}
    zens = {z for _, z in matched}
    match (len(auras), len(zens)):
        case (1, _):
            theme = f" ({auras.pop()})"
        case (_, 1):
            theme = f" ({zens.pop()})"
        case _:
            theme = ""
    return f"Ships{theme}: " + " · ".join(names)


def _intel_description(stage: dict) -> str:
    """Build the mission intel text for the embed description."""
    intel = stage_intel(stage)
    species = intel["species"]
    has_condor = intel["has_condor"]
    has_roc = intel["has_roc"]

    lines: list[str] = []

    invader_line = "Invaders: " + (" · ".join(species) if species else "—")
    lines.append(invader_line)

    boss_flags = []
    if has_condor:
        boss_flags.append("Condor ⚠")
    if has_roc:
        boss_flags.append("Roc ⚠")
    if boss_flags:
        lines.append(" · ".join(boss_flags))

    damage = intel["damage"]
    turrets = intel["turrets"]

    lines.append("Damage type: " + (damage or "—"))
    lines.append("Turrets: " + (" · ".join(turrets) if turrets else "—"))

    ship_ids: list[int] = stage.get("specialist_ship_ids", [])
    if ship_ids:
        lines.append(_specialist_label(ship_ids))

    lines.append(f"{stage['acts']} acts × {stage['waves_per_act']} waves")
    return "\n".join(lines)


def _mission_text_embed(stage: dict) -> discord.Embed:
    """Text-only intel embed for a stage (no image)."""
    name = stage["name"]
    if "daily-marshal" in name:
        _, tier, day, colour = _stage_title_parts(name)
        title = f"{tier} — Mission #{day}"
    elif "community" in name.lower():
        day = name.rsplit("-", 1)[-1] if "-" in name else "?"
        title, colour = f"Community Mission #{day}", _COMMUNITY_COLOUR
    else:
        day = name.rsplit("-", 1)[-1] if "-" in name else "?"
        title, colour = f"VIP Mission #{day}", _VIP_COLOUR

    embed = discord.Embed(
        title=title, description=_intel_description(stage), colour=colour
    )
    embed.set_footer(text=name)
    return embed


def _mission_image_embed(stage: dict) -> tuple[discord.Embed, discord.File]:
    """Wave-layout image embed — kept for future /mission command."""
    name = stage["name"]
    acts, wpact = stage["acts"], stage["waves_per_act"]
    if "daily-marshal" in name:
        _, tier, day, colour = _stage_title_parts(name)
        title = f"{tier} — Mission #{day}"
    elif "community" in name.lower():
        day = name.rsplit("-", 1)[-1] if "-" in name else "?"
        title, colour = f"Community Mission #{day}", _COMMUNITY_COLOUR
    else:
        day = name.rsplit("-", 1)[-1] if "-" in name else "?"
        title, colour = f"VIP Mission #{day}", _VIP_COLOUR

    img = render_stage(stage)
    file = discord.File(io.BytesIO(img), filename="mission.png")
    embed = discord.Embed(title=title, colour=colour)
    embed.set_image(url="attachment://mission.png")
    embed.set_footer(text=f"{acts} acts × {wpact} waves  ·  {name}")
    return embed, file


def _daily_line(stage: dict, ns) -> str:
    """Format one difficulty line: S2 - Arc - :emoji: :emoji: ..."""
    diff = stage["name"].rsplit("/", 1)[-1].rsplit("-", 1)[0]
    star = _DIFF_STAR.get(diff, diff.upper())
    intel = stage_intel(stage)
    world = intel["world"]
    emojis = [str(customemoji(ns, name)) for name in intel["emoji_names"]]

    return f"{star} - {world} - {' '.join(emojis)}"


def _specialist_field_value(ship_ids: list[int], ns) -> str:
    """Format specialist ship(s) as emoji + name, one per line."""
    lines = []
    for sid in ship_ids:
        name = _game_ship_name(sid)
        lines.append(f"{customemoji(ns, name)} {name}")
    return "\n".join(lines)


async def embed_daily_missions(ctx, http) -> None:
    """Send all three daily difficulties in a single embed."""
    stages = await stages_or_reply(ctx, http)
    if stages is None:
        return

    dailies = sorted(
        [s for s in stages if "daily-marshal" in s["name"]],
        key=lambda s: _DIFF_ORDER.get(
            s["name"].rsplit("/", 1)[-1].rsplit("-", 1)[0], 99
        ),
    )
    if not dailies:
        await ctx.send("No daily missions found.")
        return

    day = dailies[0]["name"].rsplit("-", 1)[-1]
    ns = SimpleNamespace(client=ctx.bot)
    lines = []
    specialist_fields: list[tuple[str, str]] = []

    for stage in dailies:
        log_mission(stage["name"], stage["wave_types"], stage["acts"])
        lines.append(_daily_line(stage, ns))
        ship_ids: list[int] = stage.get("specialist_ship_ids", [])
        if ship_ids:
            diff = stage["name"].rsplit("/", 1)[-1].rsplit("-", 1)[0]
            star = _DIFF_STAR.get(diff, diff.upper())
            specialist_fields.append(
                (
                    f"{star} Specialist {_specialist_heading(ship_ids, ns)}",
                    _specialist_field_value(ship_ids, ns),
                )
            )

    embed = discord.Embed(
        title=f"Daily mission #{day}",
        description="\n".join(lines),
        colour=0xFF8C00,
    )
    for name, value in specialist_fields:
        embed.add_field(name=name, value=value, inline=True)

    await ctx.send(embed=embed)


async def embed_community_mission(ctx, http) -> None:
    """Send text-intel embed for the community stage."""
    stages = await stages_or_reply(ctx, http)
    if stages is None:
        return

    community = [s for s in stages if "community" in s["name"].lower()]
    if not community:
        await ctx.send("No community mission found.")
        return

    stage = community[0]
    log_mission(stage["name"], stage["wave_types"], stage["acts"])
    await ctx.send(embed=_mission_text_embed(stage))


async def embed_vip_mission(ctx, http) -> None:
    """Send text-intel embed for the VIP stage."""
    stages = await stages_or_reply(ctx, http)
    if stages is None:
        return

    vip = [
        s
        for s in stages
        if "daily-marshal" not in s["name"] and "community" not in s["name"].lower()
    ]
    if not vip:
        await ctx.send("No VIP mission found.")
        return

    stage = vip[0]
    log_mission(stage["name"], stage["wave_types"], stage["acts"])
    await ctx.send(embed=_mission_text_embed(stage))
