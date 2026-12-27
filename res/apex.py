import discord.ext.commands
from rapidfuzz import process

from res.common import customemoji, get_em_colour, sanitise_input
from res.data import (
    apex_price,
    apex_ships,
    apex_tier,
    apex_types,
    aura_names,
    ship_names,
    shortcuts,
    zen_names,
)
from res.sqlite_util import sql_apex_obj

_APEX_IMG_BASE = "https://raw.githubusercontent.com/Phoenix-II-Community/roc-bot/refs/heads/v3/ships/"


async def embed_apex_ranks(ctx):
    description = []
    for i in apex_price:
        description.append(f"{i['name']}: {i['cost']}")
    embed = discord.Embed(title="Apex ranks", description="\n".join(description))
    await ctx.send(embed=embed)


def find_apex_type(a):
    apex_type = None
    if a["type"] == "aura":
        apex_type = a["aura"]
    if a["type"] == "zen":
        apex_type = a["zen"]
    if a["type"] == "weapon":
        apex_type = "damage"
    return apex_type


async def embed_apex_rank_list(self, ctx, rank):
    # :highimpact~1: :tarcahLAMBDA: Tar'Cah LAMBDA - :pointdefense: (¢30000)
    apex_rank = process.extractOne(rank.upper(), apex_tier)[0]
    description = []
    title = f"{apex_rank} Apexes - ¢35000"
    for i in apex_ships:
        if i["rank"] == apex_rank:
            ship_apex = sanitise_input(i["name"].lower() + i["rank"].upper())
            type = find_apex_type(i)
            emoji_type = customemoji(self, type)
            emoji_apex = discord.utils.get(self.client.emojis, name=ship_apex)
            emoji_affinity = customemoji(self, i["affinity"])
            description.append(
                f"{emoji_affinity} {emoji_apex} {i['name']} {i['apex']} {emoji_type}"
            )
    embed = discord.Embed(title=title, description="\n".join(description))
    await ctx.send(embed=embed)


async def embed_apex_mod_list(self, ctx, mod):
    # :highimpact~1: :tarcahLAMBDA: Tar'Cah LAMBDA - :pointdefense: (¢30000)
    find = mod.title()
    print(find)
    print(apex_types)
    apex_type = process.extractOne(find, apex_types)[0]
    description = []
    title = f"Ship Apexes with {apex_type}"
    for i in apex_ships:
        if i["apex"] == apex_type:
            ship_apex = sanitise_input(i["name"].lower() + i["rank"].upper())
            type = find_apex_type(i)
            emoji_type = customemoji(self, type)
            emoji_apex = discord.utils.get(self.client.emojis, name=ship_apex)
            emoji_affinity = customemoji(self, i["affinity"])
            description.append(
                f"{emoji_affinity} {emoji_apex} {i['name']} {i['rank']} - {type} {emoji_type} (¢{i['cost']})"
            )
    embed = discord.Embed(title=title, description="\n".join(description))
    await ctx.send(embed=embed)


async def embed_apex_search_list(self, ctx, ship=None, mod=None, aura=None, zen=None):
    """Search apexes with flexible filtering."""

    if not any([ship, mod, aura, zen]):
        await ctx.send("Please provide at least one filter: ship, mod, aura, or zen")
        return

    filters_applied = []

    if ship:
        ship = process.extractOne(ship, ship_names)[0]
        print(ship)
        filters_applied.append(f"Ship: {ship}")

    user_aura, user_zen = aura, zen

    if mod:
        expanded = shortcuts.get(mod.lower(), mod) if len(mod) <= 4 else mod
        expanded_title = expanded.title()
        if expanded_title in aura_names:
            aura = expanded_title
            mod = None
            filters_applied.append(f"Aura: {aura}")
        elif expanded_title in zen_names:
            zen = expanded_title
            mod = None
            filters_applied.append(f"Zen: {zen}")
        else:
            mod = process.extractOne(expanded_title, apex_types)[0]
            filters_applied.append(f"Mod: {mod}")

    if user_aura:
        aura = (
            shortcuts.get(user_aura.lower(), user_aura)
            if len(user_aura) <= 4
            else user_aura
        )
        aura = process.extractOne(aura.title(), aura_names)[0]
        filters_applied.append(f"Aura: {aura}")

    if user_zen:
        zen = (
            shortcuts.get(user_zen.lower(), user_zen)
            if len(user_zen) <= 4
            else user_zen
        )
        zen = process.extractOne(zen.title(), zen_names)[0]
        filters_applied.append(f"Zen: {zen}")

    results = [
        i
        for i in apex_ships
        if (ship is None or i["name"] == ship)
        and (mod is None or i["apex"] == mod)
        and (aura is None or (i["type"] == "aura" and i["aura"] == aura))
        and (zen is None or (i["type"] == "zen" and i["zen"] == zen))
    ]

    if not results:
        await ctx.send(f"No apexes found matching: {', '.join(filters_applied)}")
        return

    description = []
    for i in results:
        ship_apex = sanitise_input(i["name"].lower() + i["rank"].upper())
        emoji_apex = discord.utils.get(self.client.emojis, name=ship_apex)
        emoji_affinity = customemoji(self, i["affinity"])
        apex_ability = find_apex_type(i)
        emoji_ability = customemoji(self, apex_ability)
        description.append(
            f"{emoji_affinity} {emoji_apex} {i['rank']} {i['apex']} - {apex_ability} {emoji_ability} (¢{i['cost']:,})"
        )

    title = f"Apex Search: {', '.join(filters_applied)}"
    embed = discord.Embed(title=title, description="\n".join(description))
    await ctx.send(embed=embed)


async def embed_apex_detail(self, ctx, ship, rank):
    ship = process.extractOne(ship, ship_names)[0]
    ship_apexes = [a for a in apex_ships if a["name"] == ship]
    if not ship_apexes:
        await ctx.send(f"No apexes found for {ship}.")
        return

    available_ranks = [a["rank"] for a in ship_apexes]
    matched_rank = process.extractOne(rank.upper(), available_ranks)[0]
    apex = next((a for a in ship_apexes if a["rank"] == matched_rank), None)
    if not apex:
        await ctx.send(f"No {matched_rank} apex found for {ship}.")
        return

    apex_index = apex["apex_num"]
    ability = find_apex_type(apex)
    ship_apex = sanitise_input(apex["name"].lower() + matched_rank.upper())
    emoji_apex = discord.utils.get(self.client.emojis, name=ship_apex)

    embed = discord.Embed(
        title=f"{emoji_apex} {ship} {matched_rank}",
        colour=get_em_colour(apex["affinity"]),
    )
    embed.add_field(name="Cost", value=f"¢{apex['cost']:,}", inline=True)
    embed.add_field(name="Apex", value=apex["apex"], inline=True)
    embed.add_field(name="Type", value=ability, inline=True)
    embed.add_field(name="Description", value=apex["a_desc"], inline=False)
    embed.set_image(url=f"{_APEX_IMG_BASE}ship_{apex['id']}_apex_{apex_index}.png")
    await ctx.send(embed=embed)


def apex_create_list(self):
    sql_apex_obj(self)
    description = ""
    for i in self.s_apex_obj:
        apex_type = ""
        ship_apex = sanitise_input(i["name"].lower() + i["rank"].upper())
        find_emoji = discord.utils.get(self.bot_self.bot.emojis, name=ship_apex)
        if i["type"] == "aura":
            apex_type = i["aura"]
        if i["type"] == "zen":
            apex_type = i["zen"]
        if i["type"] == "weapon":
            apex_type = "Main Weapon"
        description = f"{description} {find_emoji} {i['rank']}: {i['apex']} - {apex_type} (cost: {i['cost']:,}\xa2) \n"
    return description
