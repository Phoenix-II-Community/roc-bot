import sqlite3

from rapidfuzz import process

# It's 31/12/2023 and Dune Part 2 still hasn't been released, so this module
# will have all formatting bits stripped leaving the sql client bits. The original bot
# was created by Jens using json files which this python rewrite continued
# using in v1 but later moved to sqlite and v2 was born. Because reasons,
# this class has a combo of formatting and data queries which is making things
# tricky when it comes to expanding functionality. It was fine for like 4~ years
# now it's time to clean it up. We could even use dataclasses which are pretty nice.

############################################################################
# was originally in data.py module but got yanked out with the v3 refactor
############################################################################

# def sql_ship_obj():
#     # connect to the sqlite database
#     conn = sqlite3.connect('rocbot.sqlite')
#     # return a class sqlite3.row object which requires a tuple input query
#     conn.row_factory = sqlite3.Row
#     # make a sqlite connection object
#     c = conn.cursor()
#     # using a defined view s_info find the ship
#     c.execute('select * from s_info where name = ?', (self.ship_name,))
#     # return the ship object including the required elemnts
#     s_obj = c.fetchone()
#     # close the database connection
#     conn.close()
#     # return the sqlite3.cursor object
#     return s_obj
#
# def sql_ship_info_obj(self):
#     conn = sqlite3.connect('rocbot.sqlite')
#     conn.row_factory = sqlite3.Row
#     c = conn.cursor()
#     if self.sub_command in ('all', 'rand'):
#         c.execute("select * from s_info")
#     else:
#         c.execute(f"select * from s_info where {self.sub_command} = ?", (self.arg1,))
#     s_obj = c.fetchall()
#     conn.close()
#     return s_obj


############################################################################
# was originally in mission.py module but got yanked out with the v3 refactor
############################################################################
# def sql_daily_obj(self):
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # return a class sqlite3.row object which requires a tuple input query
#     conn.row_factory = sqlite3.Row
#     # make an sqlite connection object
#     c = conn.cursor()
#     # using a defined view s_info find the ship
#     c.execute("select * from m_daily where day = ?", (self.day_number(),))
#     # return the ship object including the required elemnts
#     m_obj = c.fetchone()
#     # close the databse connection
#     conn.close()
#     # return the sqlite3.cursor object
#     return m_obj


############################################################################
# was originally in invaders.py module but got yanked out with the v3 refactor
############################################################################


# def get_invaders():
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # Return a list of items instead of 1 item tuples
#     conn.row_factory = lambda cursor, row: row[0]
#     # make an sqlite connection object
#     c = conn.cursor()
#     # creates a variable and assigns the list of ship names to it
#     invader_list = c.execute("""SELECT name FROM invaders""").fetchall()
#     # close the databse connection
#     conn.close()
#     # return a list of ship names
#     return invader_list


# # Grab the Invader stats for a specific ship from the SQL view
# def sql_i_name_obj(self):
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # return a class sqlite3.row object which requires a tuple input query
#     conn.row_factory = sqlite3.Row
#     # make an sqlite connection object
#     c = conn.cursor()
#     # using a defined view s_info find the ship
#     c.execute("select * from i_hp where name = ?", (self.i_name,))
#     # return the ship object including the required elemnts
#     i_obj = c.fetchall()
#     # close the databse connection
#     conn.close()
#     # return the sqlite3.cursor object
#     return i_obj


# # Grab the Invader stats for a specific affinity of invader from the SQL view
# def sql_i_type_obj(self):
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # return a class sqlite3.row object which requires a tuple input query
#     conn.row_factory = sqlite3.Row
#     # make an sqlite connection object
#     c = conn.cursor()
#     # using a defined view s_info find the ship
#     c.execute("select * from i_hp where type = ?", (self.sc,))
#     # return the ship object including the required elemnts
#     i_obj = c.fetchall()
#     # close the databse connection
#     conn.close()
#     # return the sqlite3.cursor object
#     return i_obj


############################################################################
# was originally in img.py module but got yanked out with the v3 refactor
############################################################################


# def sql_apex_num_obj():
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # return a class sqlite3.row object which requires a tuple input query
#     conn.row_factory = sqlite3.Row
#     # make an sqlite connection object
#     c = conn.cursor()
#     # using a defined view s_info find the ship
#     c.execute("""
# select
#     ship.id as id,
#     apex_tier.name as rank,
#     apex_ships.apex_num as apex_num
# from apex_ships inner join ship on apex_ships.ship_name = ship.id
# inner join apexs on apex_ships.apex_id = apexs.id
# inner join apex_tier on apex_ships.apex_tier = apex_tier.id;
#     """)
#     # return the ship object including the required elemnts
#     a_obj = c.fetchall()
#     # close the databse connection
#     conn.close()
#     # return the sqlite3.cursor object
#     return a_obj


############################################################################
# was originally in common.py module but got yanked out with the v3 refactor
############################################################################


# Connect to the local sqlite database `rocbot.sqlite` and generate a list of
# ship names from the `ship` table
def get_ship_names_alphabetical():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    ship_list = c.execute("""SELECT name FROM ship ORDER BY name""").fetchall()
    conn.close()
    return ship_list


# Connect to the local sqlite database `rocbot.sqlite` and generate a list of
# ship names from the `ship` table
def get_ships_player_num():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    ship_list = c.execute("""SELECT name FROM ship ORDER BY id""").fetchall()
    conn.close()
    return ship_list


def get_ships():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    ship_list = c.execute("""select * from s_info ORDER BY number""").fetchall()
    conn.close()
    return ship_list


# return the ship name from name_list which is a list of ship names
# extracted from the databases table called ship
def ship_search(find_this):
    # using the class initiated list ship_list find one ship name that
    # matches the given string as close as possible
    found_this = process.extractOne(find_this, get_ships())
    # rapidfuzz returns the name and the ratio so strip the ratio and keep
    # the ship name
    ship_name = found_this[0]
    # return the ship name as a string
    return ship_name


# # Connect to the local sqlite database `rocbot.sqlite` and generate a list of
# # invader names from the invaders table
# def get_invaders():
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # Return a list of items instead of 1 item tuples
#     conn.row_factory = lambda cursor, row: row[0]
#     # make an sqlite connection object
#     c = conn.cursor()
#     # creates a variable and assigns the list of ship names to it
#     invader_list = c.execute("""SELECT name FROM invaders""").fetchall()
#     # close the databse connection
#     conn.close()
#     # return a list of ship names
#     return invader_list


# def shortcut_obj(arg1):
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # return a class sqlite3.row object which requires a tuple input query
#     conn.row_factory = sqlite3.Row
#     # make an sqlite connection object
#     c = conn.cursor()
#     # using a defined view shortcut collect all table info
#     c.execute("select * from shortcut where shortcut =?", (arg1,))
#     # return the shortcut object including the required elemnts
#     # using shortc instead of sc so not to be confused with
#     # sub command abbrehviations
#     shortc_obj = c.fetchall()
#     # close the databse connection
#     conn.close()
#     # return the sqlite3.cursor object
#     return shortc_obj


# def sql_dmg_brackets():
#     # connect to the sqlite database
#     conn = sqlite3.connect("rocbot.sqlite")
#     # Return a list of items instead of 1 item tuples
#     conn.row_factory = lambda cursor, row: row[0]
#     # make an sqlite connection object
#     c = conn.cursor()
#     # creates a variable and assigns the list of ship names to it
#     dmg_obj = c.execute("""SELECT amount FROM ship_damage""").fetchall()
#     # close the databse connection
#     conn.close()
#     # return a list of ship names
#     return dmg_obj


def sql_arg_list():
    # connect to the sqlite database
    conn = sqlite3.connect("rocbot.sqlite")
    # Return a list of items instead of 1 item tuples
    conn.row_factory = lambda cursor, row: row[0]
    # make an sqlite connection object
    c = conn.cursor()
    # creates a variable and assigns the list of ship names to it
    dmg_obj = c.execute("""SELECT name FROM shortcut""").fetchall()
    # close the databse connection
    conn.close()
    # return a list of ship names
    return dmg_obj


# Connect to the local sqlite database `rocbot.sqlite` and generate a list of
# invader names from the invaders table
def get_invader_names():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    invader_list = c.execute("""SELECT name FROM invaders""").fetchall()
    conn.close()
    return invader_list


def shortcut_obj(arg1):
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("select * from shortcut where shortcut =?", (arg1,))
    shortc_obj = c.fetchall()
    conn.close()
    return shortc_obj


def sql_shortcuts_dict() -> dict:
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    rows = c.execute("SELECT shortcut, name FROM shortcut").fetchall()
    conn.close()
    return {row["shortcut"]: row["name"] for row in rows}


def sql_dmg_brackets():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    dmg_obj = c.execute("""SELECT amount FROM ship_damage""").fetchall()
    conn.close()
    return dmg_obj


############################################################################
# was originally in img.py module but got yanked out with the v3 refactor
############################################################################


def sql_rank_obj():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    c.execute("select name from apex_tier")
    r_obj = c.fetchall()
    conn.close()
    return r_obj


def sql_type_obj():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    c.execute("select name from mods")
    t_obj = c.fetchall()
    conn.close()
    return t_obj


# list of aura names
def sql_aura_name_obj():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    c.execute("select name from ship_aura")
    t_obj = c.fetchall()
    conn.close()
    return t_obj


def sql_ship_name_obj():  # list of ship names
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    c.execute("select name from ship")
    t_obj = c.fetchall()
    conn.close()
    return t_obj


def sql_zen_name_obj():  # list of zen names
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = lambda cursor, row: row[0]
    c = conn.cursor()
    c.execute("select name from ship_zen")
    t_obj = c.fetchall()
    conn.close()
    return t_obj


def sql_apex_num_obj():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("""
select
    ship.id as id,
    apex_tier.name as rank,
    apex_ships.apex_num as apex_num
from apex_ships inner join ship on apex_ships.ship_name = ship.id
inner join mods on apex_ships.apex_id = mods.id
inner join apex_tier on apex_ships.apex_tier = apex_tier.id;
    """)
    a_obj = c.fetchall()
    conn.close()
    return a_obj


############################################################################
# was originally in mission.py module but got yanked out with the v3 refactor
############################################################################


def sql_daily_obj(day):
    # connect to the sqlite database
    conn = sqlite3.connect("rocbot.sqlite")
    # return a class sqlite3.row object which requires a tuple input query
    conn.row_factory = sqlite3.Row
    # make an sqlite connection object
    c = conn.cursor()
    # using a defined view s_info find the ship
    c.execute("select * from m_daily where day = ?", (day,))
    # return the ship object including the required elemnts
    m_obj = c.fetchone()
    # close the databse connection
    conn.close()
    # return the sqlite3.cursor object
    return m_obj


############################################################################
# was originally in invader.py module but got yanked out with the v3 refactor
############################################################################


# Grab the Invader stats for a specific ship from the SQL view
def sql_i_name_obj(name):
    # connect to the sqlite database
    conn = sqlite3.connect("rocbot.sqlite")
    # return a class sqlite3.row object which requires a tuple input query
    conn.row_factory = sqlite3.Row
    # make an sqlite connection object
    c = conn.cursor()
    # using a defined view s_info find the ship
    c.execute("select * from i_hp where name = ?", (name,))
    # return the ship object including the required elemnts
    i_obj = c.fetchall()
    # close the databse connection
    conn.close()
    # return the sqlite3.cursor object
    return i_obj


# Grab the Invader stats for a specific affinity of invader from the SQL view
def sql_i_type_obj(sc):
    conn = sqlite3.connect("rocbot.sqlite")
    # return a class sqlite3.row object which requires a tuple input query
    conn.row_factory = sqlite3.Row
    # make an sqlite connection object
    c = conn.cursor()
    # using a defined view s_info find the ship
    c.execute("select * from i_hp where type = ?", (sc,))
    # return the ship object including the required elemnts
    i_obj = c.fetchall()
    # close the databse connection
    conn.close()
    # return the sqlite3.cursor object
    return i_obj


# Grab the Invader stats for a specific affinity of invader from the SQL view
def sql_invader_obj():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("select * from i_hp")
    i_obj = c.fetchall()
    conn.close()
    return i_obj

    ############################################################################
    # was originally in price.py module but got yanked out with the v3 refactor
    ############################################################################


def sql_p_s_obj(sc):
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    query = "SELECT * FROM "
    if sc == "weapon":
        query = query + "price_weapon"
    elif sc == "aura":
        query = query + "price_aura"
    elif sc == "zen":
        query = query + "price_zen"
    result = c.execute(query).fetchall()
    conn.close()
    return result


def sql_p_a_obj():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    result = c.execute("SELECT name, cost FROM apex_tier").fetchall()
    conn.close()
    return result


############################################################################
# recovered this sql from discord chat history after losing the completed apex work
# yay for rubber ducking into the void of a private chat
############################################################################

# SELECT
#     ship.id,
#     ship.name,
#     ship_affinity.name AS affinity,
#     mods.name AS apex,
#     mod_type.type AS type,
#     apex_tier.name AS rank,
#     apex_tier.cost AS cost,
#     mods.description AS a_desc,
#     ship.weapon_name,
#     ship_aura.name AS aura,
#     ship_zen.name AS zen
# FROM apex_ships
# INNER JOIN ship ON apex_ships.ship_name = ship.id
# INNER JOIN mods ON apex_ships.apex_id = mods.id
# INNER JOIN apex_tier ON apex_ships.apex_tier = apex_tier.id
# INNER JOIN mod_type ON mods.apex_type_id = mod_type.id
# INNER JOIN ship_aura ON ship.aura_id = ship_aura.id
# INNER JOIN ship_affinity ON ship.affinity_id = ship_affinity.id
# INNER JOIN ship_zen ON ship.zen_id = ship_zen.id


def sql_apex_obj(self):
    # connect to the sqlite database
    conn = sqlite3.connect("rocbot.sqlite")
    # return a class sqlite3.row object which requires a tuple input query
    conn.row_factory = sqlite3.Row
    # make an sqlite connection object
    c = conn.cursor()
    # using a defined view s_info find the ship
    c.execute(
        "select * from s_apex where name = ? and rank = ?",
        (self.ship_name, self.apex_tier),
    )
    # return the ship object including the required elemnts
    s_apex_obj = c.fetchone()
    # close the databse connection
    conn.close()
    # return the sqlite3.cursor object
    return s_apex_obj


def sql_apex_all_obj():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute(
        """
        SELECT ship.id, ship.name, ship_affinity.name AS affinity,
               mods.name AS apex, mod_type.type AS type,
               apex_tier.name AS rank, apex_tier.cost AS cost,
               mods.description AS a_desc,
               ship.weapon_name,
               ship_aura.name AS aura, ship_zen.name AS zen,
               apex_ships.apex_num AS apex_num
        FROM apex_ships
        INNER JOIN ship ON apex_ships.ship_name = ship.id
        INNER JOIN mods ON apex_ships.apex_id = mods.id
        INNER JOIN apex_tier ON apex_ships.apex_tier = apex_tier.id
        INNER JOIN mod_type ON mods.apex_type_id = mod_type.id
        INNER JOIN ship_aura ON ship.aura_id = ship_aura.id
        INNER JOIN ship_affinity ON ship.affinity_id = ship_affinity.id
        INNER JOIN ship_zen ON ship.zen_id = ship_zen.id
        ORDER BY ship.id, apex_ships.apex_num
        """
    )
    s_apex_obj = c.fetchall()
    conn.close()
    return s_apex_obj


def log_mission(stage_id: str, wave_types: list, acts: int) -> None:
    """Record a mission observation to mission_log for rotation analysis.

    Uses INSERT OR IGNORE so the first observation for a given day+difficulty is kept.
    """
    import json
    import re

    m = re.search(r"(\d+)$", stage_id)
    day = int(m.group(1)) if m else 0
    if "daily-marshal" in stage_id:
        diff = stage_id.rsplit("/", 1)[-1].rsplit("-", 1)[0]
    elif "community" in stage_id.lower():
        diff = "community"
    else:
        diff = "vip"

    # Separate gitignored DB: raw API observations must stay out of the tracked, public rocbot.sqlite.
    conn = sqlite3.connect("mission_log.sqlite")
    c = conn.cursor()
    c.execute(
        """CREATE TABLE IF NOT EXISTS mission_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            day         INTEGER NOT NULL,
            difficulty  TEXT    NOT NULL,
            stage_id    TEXT    NOT NULL,
            wave_json   TEXT    NOT NULL,
            acts        INTEGER NOT NULL,
            logged_at   TEXT    NOT NULL DEFAULT (datetime('now'))
        )"""
    )
    c.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_mission_log ON mission_log(day, difficulty)"
    )
    c.execute(
        "INSERT OR IGNORE INTO mission_log (day, difficulty, stage_id, wave_json, acts)"
        " VALUES (?, ?, ?, ?, ?)",
        (day, diff, stage_id, json.dumps(wave_types), acts),
    )
    conn.commit()
    conn.close()


def sql_apex_search(ship=None, mod=None, aura=None, zen=None):
    """
    Query apex ships with optional filters.

    All parameters should be pre-matched using rapidfuzz before calling
    this function, as SQLite cannot handle fuzzy matching effectively.

    Args:
        ship: Exact ship name (e.g., "Veil")
        mod: Exact apex/mod name (e.g., "Shield Breaker")
        aura: Exact aura name - filters apexes that MODIFY this aura
        zen: Exact zen name - filters apexes that MODIFY this zen

    Returns:
        List of sqlite3.Row objects matching all provided filters
    """
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    # Base query with apex_ability calculated
    query = """
        SELECT
            ship.id,
            ship.name,
            ship_affinity.name AS affinity,
            mods.name AS apex,
            mod_type.type AS type,
            apex_tier.name AS rank,
            apex_tier.cost AS cost,
            mods.description AS a_desc,
            ship.weapon_name,
            ship_aura.name AS aura,
            ship_zen.name AS zen,
            CASE mod_type.type
                WHEN 'aura' THEN ship_aura.name
                WHEN 'zen' THEN ship_zen.name
                WHEN 'weapon' THEN ship.weapon_name
            END AS apex_ability
        FROM apex_ships
        INNER JOIN ship ON apex_ships.ship_name = ship.id
        INNER JOIN mods ON apex_ships.apex_id = mods.id
        INNER JOIN apex_tier ON apex_ships.apex_tier = apex_tier.id
        INNER JOIN mod_type ON mods.apex_type_id = mod_type.id
        INNER JOIN ship_aura ON ship.aura_id = ship_aura.id
        INNER JOIN ship_affinity ON ship.affinity_id = ship_affinity.id
        INNER JOIN ship_zen ON ship.zen_id = ship_zen.id
        WHERE 1=1
    """
    params = []

    if ship:
        query += " AND ship.name = ?"
        params.append(ship)

    if mod:
        query += " AND mods.name = ?"
        params.append(mod)

    # Filter by apex_ability (the ability the apex modifies)
    if aura:
        query += " AND mod_type.type = 'aura' AND ship_aura.name = ?"
        params.append(aura)

    if zen:
        query += " AND mod_type.type = 'zen' AND ship_zen.name = ?"
        params.append(zen)

    query += " ORDER BY cost"

    c.execute(query, params)
    results = c.fetchall()
    conn.close()
    return results


def sql_all_ship_mods():
    conn = sqlite3.connect("rocbot.sqlite")
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("""
        SELECT sm.ship_id, sm.mod_id, m.name,
               mt.type AS mod_type, mr.name AS rarity, sm.confirmed,
               m.description AS description,
               CASE WHEN aps.apex_id IS NOT NULL THEN 1 ELSE 0 END AS is_apex,
               at.name AS apex_rank
        FROM ship_mod sm
        JOIN mods m ON m.id = sm.mod_id
        JOIN mod_type mt ON mt.id = m.apex_type_id
        LEFT JOIN mod_rarity mr ON mr.id = m.rarity
        LEFT JOIN apex_ships aps ON aps.apex_id = sm.mod_id AND aps.ship_name = sm.ship_id
        LEFT JOIN apex_tier at ON at.id = aps.apex_tier
        ORDER BY sm.ship_id, mt.id, m.name
    """)
    rows = c.fetchall()
    conn.close()
    return rows
