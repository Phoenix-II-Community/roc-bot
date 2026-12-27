import sqlite3

import res.sqlite_util as sqlite_util

# 2019-12-16 This class connects to rocbot.sqlite and uses a view to query. The returned
# data is put into an object where methods run uses this info to generate a
# title, image url, and description which contains emojis. The emoji function
# uses the Bot instance to perform a lookup which is why it's passed through.
# Because Discord doesn't allow non alpha characters in emojis there's a
# sanitise function that strips unwanted characters which is also used on the
# url formatting function. That's technical debt from when this was originally
# using json files instead of sqlite and the sub context of the query and name
# was used as the name to find image files, so they had to match. This isn't the
# case anymore and might be better to edit the image names now.

# 2024-01-07
# Before the bot would make one or more sqlite queries per command. As part of
# breaking out the query functions from the formatting the data that's used for those
# functions will now live in memory as a python object. There are some draw backs to this.
# Notably if a change is made to the database the python object will be out of sync so
# there needs to be manual intervention either via command or restarting the bot to resync things.
# This may mean queries are returned quicker as we're not going to disk. However, I have no
# before and after times right now to quantify that nor do I have experience performing
# accurate measuring of performance.
# --------------- SQLITE ----------------------------
# Possible Sqlite views include
# i_hp; invader hp
# m_daily; mission daily
# s_apex; ship apexs
# s_info; ship info
# shortcut; list of shortcuts for auras, zens weapon affinity, and rarity

############################################################################
# Kudos to Echelon on the P2 Discord for sharing these name changes
############################################################################
#  Aurora Tau: Radiant Drift
# Heeci Beta: Cascade Regulator
# X-81 Beta: AIM-541 Splinter
# Yoth-Hola Beta: Perihelix Array
# Wrackr Alpha: Echelon Beam
# Essin Alpha: Homing Star
# Kada Veni Alpha: Pulse Directive


ships_all: list[sqlite3.Row] = sqlite_util.get_ships()
ships_name_by_num: list = sqlite_util.get_ships_player_num()
damage_brackets: list = sqlite_util.sql_dmg_brackets()

apex_tier: list = sqlite_util.sql_rank_obj()  # list of apex rank names
apex_types: list = sqlite_util.sql_type_obj()  # list of apex type names
aura_names: list = sqlite_util.sql_aura_name_obj()  # list of aura names
ship_names: list = sqlite_util.sql_ship_name_obj()  # list of ship names
zen_names: list = sqlite_util.sql_zen_name_obj()  # list of zen names

apex_num: list[sqlite3.Row] = sqlite_util.sql_apex_num_obj()
apex_price: list[sqlite3.Row] = sqlite_util.sql_p_a_obj()
apex_ships: list[sqlite3.Row] = sqlite_util.sql_apex_all_obj()  # all apex ships
arg_list: list = sqlite_util.sql_arg_list()
shortcuts: dict = sqlite_util.sql_shortcuts_dict()
invader_all: list[sqlite3.Row] = sqlite_util.sql_invader_obj()
invader_names: list = sqlite_util.get_invader_names()

price_weapon: list[sqlite3.Row] = sqlite_util.sql_p_s_obj("weapon")
price_aura: list[sqlite3.Row] = sqlite_util.sql_p_s_obj("aura")
price_zen: list[sqlite3.Row] = sqlite_util.sql_p_s_obj("zen")

ship_mods: list[sqlite3.Row] = sqlite_util.sql_all_ship_mods()

"""
Except for the detail command the embeds used have the same basic parts.
Title; Top line of embed text that has an emoji followed by text.
Description; main section of text like the body of an email.
add_field; used to append additional title and descriptions so aura/zen formatting is consistent
Color; the left vertical line of the embed
Footer; tiny subtext used in almost all roc-bot commands
image; large image used with the img command, placed inline
thumbnail (small image) that's right aligned used in info and detail
"""
