# -*- coding: utf-8 -*-
import discord.ext.commands
from res.data import apex_price, price_aura, price_weapon, price_zen

_price_cache = {"weapon": price_weapon, "aura": price_aura, "zen": price_zen}


class Prices:
    def __init__(self, bot_self, sub_command, arg1):
        self.bot = bot_self
        self.type = arg1
        self.p_obj = _price_cache.get(sub_command, [])

    def p_embed(self):
        desc = ""
        for row in self.p_obj:
            desc = desc + str(row["Level"]) + " - " + row["Cost"] + "\n"
        embed = discord.Embed(title="Level" + "\t" + "Cost", description=desc)
        return embed


class ApexPrices:
    def __init__(self, bot_self, sub_command, arg1):
        self.sc = sub_command
        self.bot = bot_self
        self.type = arg1
        self.p_obj = apex_price

    def p_embed(self):
        desc = ""
        for row in self.p_obj:
            desc = f"{desc}{str(row['name'])} - {row['cost']:,}\xa2 \n"
        embed = discord.Embed(title="Level" + "\t" + "Cost", description=desc)
        return embed
