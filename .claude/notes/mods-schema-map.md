# Mods/apex schema map — tables, views, and the code that touches them

Generated during the mods/apex schema review (Dec 2026). Durable reference for future
sessions — read this before touching `mods`/`mods_aura`/`mods_zen`/`mods_weapon`/`mods_ship`/
`ship_mod`/`apex_ships` again.

## Function → table map (res/sqlite_util.py, every active function)

| function | tables/views touched | callers (outside sqlite_util.py) |
|---|---|---|
| `get_ship_names_alphabetical` | ship | *(no callers found — check before assuming dead; may be invoked dynamically)* |
| `get_ships_player_num` | ship | res/data.py (`ships_name_by_num`) |
| `get_ships` | s_info (view) | res/data.py (`ships_all`), res/common.py |
| `ship_search` | *(no SQL — python-side fuzzy match)* | res/common.py, res/mods.py, cogs/img.py |
| `sql_arg_list` | shortcut (view) | res/data.py (`arg_list`) |
| `get_invader_names` | invaders | res/data.py (`invader_names`) |
| `shortcut_obj` | shortcut (view) | *(no callers found)* |
| `sql_shortcuts_dict` | shortcut (view) | res/data.py (`shortcuts`) |
| `sql_dmg_brackets` | ship_damage | res/data.py (`damage_brackets`) |
| `sql_rank_obj` | apex_tier | res/data.py (`apex_tier`) |
| `sql_type_obj` | mods | res/data.py (`apex_types`) |
| `sql_aura_name_obj` | ship_aura | res/data.py (`aura_names`) |
| `sql_ship_name_obj` | ship | res/data.py (`ship_names`) |
| `sql_zen_name_obj` | ship_zen | res/data.py (`zen_names`) |
| `sql_apex_num_obj` | apex_ships, apex_tier, mods, ship | res/data.py (`apex_num`) → cogs/img.py |
| `sql_daily_obj` | m_daily (view) | res/mission.py (dead module — nothing imports res/mission.py) |
| `sql_i_name_obj` | *(commented predecessor at L88; active def at L409)* | **no callers — dead** |
| `sql_i_type_obj` | *(commented predecessor at L106; active def at L427)* | **no callers — dead** |
| `sql_invader_obj` | i_hp (view) | res/data.py (`invader_all`) |
| `sql_p_s_obj` | *(no table match — check manually, likely `prices`-style table via dynamic name)* | res/data.py (`price_weapon`/`price_aura`/`price_zen`) |
| `sql_p_a_obj` | apex_tier | res/data.py (`apex_price`) |
| `sql_apex_obj` | s_apex (view) — **uncached, runs live SQL on every call** | res/apex.py (direct import, bypasses res/data.py cache) |
| `sql_apex_all_obj` | apex_ships, apex_tier, mod_type, mods, mods_aura, mods_ship, mods_weapon, mods_zen, ship, ship_affinity, ship_aura, ship_zen | res/data.py (`apex_ships`) |
| `log_mission` | mission_log | res/firi.py |
| `sql_apex_search` | *(same 12-table footprint as `sql_apex_all_obj`)* | **no callers anywhere — entire function is dead code** |
| `sql_all_ship_mods` | apex_ships, apex_tier, mod_rarity, mod_type, mods, mods_aura, mods_ship, mods_weapon, mods_zen, ship_mod | res/data.py (`ship_mods`) → res/mods.py → cogs/mods.py |

## Review findings (mods/apex domain specifically)

**`tier` column on `mods_aura`/`mods_zen`/`mods_weapon`** — checked every row against `mods.tier`
for the same `mod_id`: **zero mismatches, and zero code reads of the subtype `.tier` column
anywhere.** Fully redundant, safe to drop with no migration.

**`rarity` column on `mods_aura`/`mods_zen`** — 33/27 non-null values but **never read by any
query in the codebase** (confirmed against every view in `sqlite_master` and every function
above). All rarity resolution goes through `mods.rarity` → `mod_rarity`. Dead weight, safe to drop.

**`description` column on `mods_aura`/`mods_zen`/`mods_weapon`/`mods_ship`** — only 8 mods
actually diverge from `mods.description` (checked every row). In all 8 cases `mods.description`
is the *better* copy (has the patch-import effect line appended, e.g. "+100%, no Phase Out",
or in one case — Super Reflect — a typo fix the subtype copy never got: "inavders" vs.
"invaders"). Safe to drop the subtype columns and read `mods.description` only; this also
fixes the live typo bug. 3 call sites to edit: `sql_apex_all_obj`, `sql_apex_search` (dead,
but tidy it anyway), `sql_all_ship_mods` — replace the 4-line COALESCE with plain
`mods.description`.

**`mods_aura.aura` / `mods_zen.zen` — NOT redundant, currently unused.** These resolve to real
`ship_aura`/`ship_zen` rows and carry genuine information mod_type can't give you (which specific
aura/zen a mod modifies — confirmed two same-named "Bullet Detonator" mods exist for *different*
auras, Point Defense vs. Bullet EMP). But nothing reads this column. `res/mods.py`'s
`_embed_ability_mods()` instead derives "mods for Barrier" *indirectly*: ships whose
`ship.aura == 'Barrier'` → mods `confirmed` on those ships via `ship_mod` → that's the list.
This only surfaces a mod once it's been scrape-confirmed on a ship with that aura; the explicit
column would give the true mapping immediately. Worth wiring in before considering it dead.

**`mods_weapon.ship`** — real and load-bearing (powers the per-ship weapon-mod COALESCE), but its
grain duplicates what `ship_mod(ship_id, mod_id)` already expresses. Confirmed 1:1 — 19 weapon
mods map to 19 distinct ships, no ship shares a weapon mod with another in this table currently.

**`mods_ship`** — schema is just `(id, mod_id, description)`, nothing else. Once `description`
moves to `mods`, this table carries zero information beyond "this mod_id is ship-type" — which
`mods.apex_type_id → mod_type` already gives you. Strongest drop candidate of the four.

**Dead code found along the way:**
- `sql_apex_search()` — entire function, zero callers, same 12-table footprint as `sql_apex_all_obj`.
- `sql_i_name_obj` / `sql_i_type_obj` — zero callers, superseded by the `i_hp` view path.
- `res/mission.py` — whole module, nothing imports it (documented as "intentional future fallback"
  in `CLAUDE.md`, not a bug, but confirm this is still wanted before the repo split).

## apex_ships ↔ ship_mod (confirmed Dec 2026)

`apex_ships` (200 rows = 100 ships × 2 slots as of Dec 2026) is a **deterministic** fact for the
current game version: ship's slot N *is* a specific mod at a specific tier/cost. A game update can
still add ships or change apex mods, so re-check after updates. `ship_mod` (3,377 rows, many-to-many +
`confirmed` flag) is an **empirical** fact: eligibility the game enforces server-side, only
knowable by observing a loadout/shop payload. It grows over time: new mods and new ship × mod
combinations appear with game updates, so it is "known so far", not a complete list. These are correctly separate tables — don't merge
them. All 200 `apex_ships` pairings are now backfilled to `ship_mod.confirmed = 1` (was 193/200
before the Dec 2026 fix — 7 were sitting unconfirmed purely because no scrape had caught them yet,
despite being guaranteed by the apex system itself).
