import discord
from rapidfuzz import process

from res.common import customemoji, embed_pagination, sanitise_input, ship_search
from res.data import aura_names, ship_mods, ships_all, shortcuts, zen_names

RARITY_EMOJI = {
    "Common": "⬜",
    "Uncommon": "🟩",
    "Rare": "🟦",
    "Super Rare": "🟪",
    "Ultra Rare": "🟥",
    "Legendary": "🟨",
}

RARITY_COLOUR = {
    "Common": 0xFFFFFF,
    "Uncommon": 0x57C87B,
    "Rare": 0x4A90D9,
    "Super Rare": 0xA855F7,
    "Ultra Rare": 0xE53E3E,
    "Legendary": 0xF6C90E,
}

TYPE_LABEL = {
    "weapon": "Weapon",
    "aura": "Aura",
    "zen": "Zen",
    "ship": "Ship",
}


def _ship_id(ship_name):
    for s in ships_all:
        if s["name"] == ship_name:
            return s["number"]
    return None


def _rarity_emoji(rarity):
    return RARITY_EMOJI.get(rarity, "❓")


def _ship_colour(ship_name):
    for s in ships_all:
        if s["name"] == ship_name:
            return int(s["colour"], 16)
    return 0x808080


async def embed_mod_ship(bot_self, ctx, raw_input):
    ship_name = ship_search(raw_input)
    sid = _ship_id(ship_name)
    mods = [m for m in ship_mods if m["ship_id"] == sid]

    grouped = {"weapon": [], "aura": [], "zen": [], "ship": []}
    for m in mods:
        t = m["mod_type"]
        if t in grouped:
            grouped[t].append(m)

    lines = []
    any_unconfirmed = False
    for t in ("weapon", "aura", "zen", "ship"):
        items = grouped[t]
        if not items:
            continue
        lines.append(f"**{TYPE_LABEL[t]}**")
        for m in items:
            emoji = _rarity_emoji(m["rarity"])
            unconfirmed = not m["confirmed"]
            any_unconfirmed = any_unconfirmed or unconfirmed
            name = f"~~{m['name']}~~" if unconfirmed else m["name"]
            if m["is_apex"] and m["apex_rank"]:
                apex_name = sanitise_input(ship_name.lower() + m["apex_rank"].upper())
                apex_emoji = (
                    discord.utils.get(bot_self.client.emojis, name=apex_name)
                    or f"[{apex_name}]"
                )
                lines.append(f"{emoji} {name} {apex_emoji}")
            else:
                lines.append(f"{emoji} {name}")
        lines.append("")

    col = _ship_colour(ship_name)
    ship_num = next((s["number"] for s in ships_all if s["name"] == ship_name), "")
    # ship_list in embed_mod_info uses number as id too
    footer = f"Ship {ship_num}"
    if any_unconfirmed:
        footer += "  ·  strikethrough = not yet confirmed in-game"
    for page in embed_pagination(lines):
        embed = discord.Embed(
            title=f"Mods — {ship_name}",
            description=page,
            colour=col,
        )
        embed.set_footer(text=footer)
        await ctx.send(embed=embed)


async def _embed_ability_mods(bot_self, ctx, ability_name, ability_type):
    RARITY_ORDER = [
        "Common",
        "Uncommon",
        "Rare",
        "Super Rare",
        "Ultra Rare",
        "Legendary",
    ]
    ability_ships = {s["number"] for s in ships_all if s[ability_type] == ability_name}
    relevant = [
        m
        for m in ship_mods
        if m["ship_id"] in ability_ships and m["mod_type"] == ability_type
    ]

    seen = {}
    for m in relevant:
        name = m["name"]
        if name not in seen:
            seen[name] = set()
        if m["rarity"]:
            seen[name].add(m["rarity"])

    lines = []
    for name in sorted(seen):
        rarities = sorted(
            seen[name], key=lambda r: RARITY_ORDER.index(r) if r in RARITY_ORDER else 99
        )
        lines.append("".join(_rarity_emoji(r) for r in rarities) + f" {name}")

    emoji = customemoji(bot_self, ability_name)
    for page in embed_pagination(lines):
        embed = discord.Embed(
            title=f"{emoji} {ability_name} Mods",
            description=page,
            colour=0x808080,
        )
        embed.set_footer(text=f"{len(seen)} mods")
        await ctx.send(embed=embed)


async def embed_mod_info(bot_self, ctx, raw_input):
    # Resolve shortcuts first (e.g. "ba" → "Barrier", "kd" → "Kappa Drive")
    clean = sanitise_input(raw_input).lower()
    expanded = shortcuts.get(clean) if len(clean) <= 4 else None
    lookup = expanded or raw_input

    # Check aura/zen names before mod names — "barrier" should show all Barrier mods,
    # not fuzzy-match to a mod called "Barrier EMP"
    aura_match = process.extractOne(lookup, aura_names, score_cutoff=80)
    zen_match = process.extractOne(lookup, zen_names, score_cutoff=80)
    if aura_match or zen_match:
        if aura_match and zen_match:
            ability_name, ability_type = (
                (aura_match[0], "aura")
                if aura_match[1] >= zen_match[1]
                else (zen_match[0], "zen")
            )
        elif aura_match:
            ability_name, ability_type = aura_match[0], "aura"
        else:
            ability_name, ability_type = zen_match[0], "zen"
        await _embed_ability_mods(bot_self, ctx, ability_name, ability_type)
        return

    mod_names = list({m["name"] for m in ship_mods})
    match = process.extractOne(raw_input, mod_names)
    if not match:
        await ctx.send(f'No mod found matching "{raw_input}".')
        return
    mod_name = match[0]

    instances = [m for m in ship_mods if m["name"] == mod_name]
    if not instances:
        await ctx.send(f'No data for mod "{mod_name}".')
        return

    RARITY_ORDER = [
        "Common",
        "Uncommon",
        "Rare",
        "Super Rare",
        "Ultra Rare",
        "Legendary",
    ]

    # Group by mod_id: collect ships with their apex status per distinct mod entry
    by_mod_id = {}
    for m in instances:
        mid = m["mod_id"]
        if mid not in by_mod_id:
            by_mod_id[mid] = {
                "rarity": m["rarity"] or "Unknown",
                "description": m["description"] or "",
                "mod_type": m["mod_type"],
                "ships": {},  # ship_name -> (is_apex, apex_rank)
            }
        ship = next(
            (s["name"] for s in ships_all if s["number"] == m["ship_id"]),
            str(m["ship_id"]),
        )
        by_mod_id[mid]["ships"][ship] = (m["is_apex"], m["apex_rank"])

    # Merge mod_ids that share the same ability — key by first description line only,
    # since higher rarities append different effect numbers after the first line
    variants = {}
    for data in by_mod_id.values():
        key = data["description"].split("\n")[0] if data["description"] else ""
        if key not in variants:
            variants[key] = {"rarities": [], "ships": {}, "mod_type": data["mod_type"]}
        if data["rarity"] not in variants[key]["rarities"]:
            variants[key]["rarities"].append(data["rarity"])
        variants[key]["ships"].update(data["ships"])

    for v in variants.values():
        v["rarities"].sort(
            key=lambda r: RARITY_ORDER.index(r) if r in RARITY_ORDER else 99
        )

    mod_type_label = TYPE_LABEL.get(instances[0]["mod_type"], instances[0]["mod_type"])
    all_rarities = [r for v in variants.values() for r in v["rarities"]]
    highest = max(
        all_rarities,
        key=lambda r: RARITY_ORDER.index(r) if r in RARITY_ORDER else -1,
        default="Unknown",
    )
    col = RARITY_COLOUR.get(highest, 0x808080)

    total_ships = len(ships_all)

    def _ships_str(ships_dict):
        if len(ships_dict) == total_ships:
            return f"All ships ({total_ships})"
        parts = []
        for ship_name in sorted(ships_dict):
            is_apex, apex_rank = ships_dict[ship_name]
            if is_apex and apex_rank:
                emoji_name = sanitise_input(ship_name.lower() + apex_rank.upper())
            else:
                emoji_name = sanitise_input(ship_name.lower())
            emoji = discord.utils.get(bot_self.client.emojis, name=emoji_name)
            parts.append(str(emoji) if emoji else f"[{emoji_name}]")
        return "".join(parts)

    if len(variants) == 1:
        desc, data = list(variants.items())[0]
        rarities = data["rarities"]
        ships_str = _ships_str(data["ships"])
        # desc is already the first line; get effects from the lowest-rarity instance
        flavour = desc
        full_desc = next(
            (
                m["description"] or ""
                for m in instances
                if m["description"] and "\n" in m["description"]
            ),
            "",
        )
        effects = full_desc.split("\n", 1)[1] if "\n" in full_desc else None
        rarity_str = "  ".join(f"{_rarity_emoji(r)} {r}" for r in rarities)
        embed = discord.Embed(
            title=f"{_rarity_emoji(rarities[-1] if rarities else highest)} {mod_name}",
            description=flavour,
            colour=col,
        )
        embed.add_field(name="Type", value=mod_type_label, inline=True)
        embed.add_field(name="Rarity", value=rarity_str, inline=False)
        if effects:
            embed.add_field(name="Effect", value=effects, inline=False)
        embed.add_field(
            name=f"Ships ({len(data['ships'])})", value=ships_str, inline=False
        )
        await ctx.send(embed=embed)
    else:
        lines = []
        for desc, data in variants.items():
            flavour = desc.split("\n")[0] if desc else ""
            if flavour:
                lines.append(f"**{flavour}**")
            lines.append("  ".join(_rarity_emoji(r) for r in data["rarities"]))
            lines.append(_ships_str(data["ships"]))
            lines.append("")
        for page in embed_pagination(lines):
            embed = discord.Embed(title=mod_name, description=page, colour=col)
            embed.set_footer(text=f"{mod_type_label} mod · {len(variants)} variants")
            await ctx.send(embed=embed)


async def embed_mod_rarity(bot_self, ctx, raw_input):
    rarity_names = list(RARITY_EMOJI.keys())
    match = process.extractOne(raw_input, rarity_names)
    if not match:
        await ctx.send(f'Unknown rarity "{raw_input}".')
        return
    rarity = match[0]

    seen = {}
    for m in ship_mods:
        if m["rarity"] == rarity and m["name"] not in seen:
            seen[m["name"]] = m

    mods_by_type = {"weapon": [], "aura": [], "zen": [], "ship": []}
    for m in seen.values():
        t = m["mod_type"]
        if t in mods_by_type:
            mods_by_type[t].append(m["name"])

    lines = []
    for t in ("weapon", "aura", "zen", "ship"):
        items = sorted(mods_by_type[t])
        if items:
            lines.append(f"**{TYPE_LABEL[t]}**")
            lines.extend(items)
            lines.append("")

    col = RARITY_COLOUR.get(rarity, 0x808080)
    emoji = _rarity_emoji(rarity)
    for page in embed_pagination(lines):
        embed = discord.Embed(
            title=f"{emoji} {rarity} Mods",
            description=page,
            colour=col,
        )
        embed.set_footer(text=f"{len(seen)} mods")
        await ctx.send(embed=embed)
