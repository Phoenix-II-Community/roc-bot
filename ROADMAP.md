# 🛤️  Roadmap

The Discord roadmap post is copied from the **Features** block below, as is. Keep it in the same
format (`*` / `**` bullets, ✅ ~~strikethrough~~ when done) and under 2,000 characters.

## Features

```
# 🛤️  Roadmap

## ⛰️  Apex
* ✅ ~~forms  list apexs for a specific ship~~
* ✅ ~~rank   list of APEXs of a specific rank or list of ranks (basically price for apex)~~
* ✅ ~~search   list of ships with an apex~~
* ✅ ~~info   details for a ship apex~~
* shorcuts - add shortcuts for all apexs

## 8️⃣ 8.0 updates
* ✅  ~~remove ultimate details from ships~~
* update apex name changes
** ✅  ~~apex names and descriptions~~
** ship weapons
* remove rarity (basically cost)

## 🚥 Merge v3 branch to main
* edit the image URL to use main not v3 branch
* merge to main

---  feature parity is achieved ---

## 📳 Modules
* ✅ ~~mod - create the functions needed here with the desired commands/queries~~
** ✅ ~~detail Details about a specific mod~~
** ✅ ~~forms  list mods for a specific ship~~
** ✅ ~~tier   list of mods of a specific tier or list of tiers (basically price for tier)~~
** ✅ ~~type   list of ships with a mod type~~
** ✅ ~~info   info about a mod~~
* ✅ ~~shorcuts - add shortcuts for all mods (Maybe)~~

## ✨ New features
* API - integration into P2
** ✅ ~~Ladder - SS / SSS / SSSS daily leaderboard with pilot search~~
** Ladder - Marshal tier
** ✅ ~~Mission - Marshal first~~, then other tiers
** ✅ ~~Mission - community and VIP~~
** ✅ ~~Mission - next mission prediction~~
* ✅ ~~Tie discord user to in game user~~
* ⏰ Notification alert to let you know you've lost the top spot
** ✅ ~~schema + background rank checker done~~
** /firi notify command + DM send remaining
* Position based on ship (#1 using X ship, same as in game filter)
* 🗺️ Use Python PIL to generate a layout of invaders for each mission wave
** renderer done, command remaining

## 🧼 Application hygiene
* ✅ ~~formatting - ruff, logging, dead code removed~~
* ✅ ~~types - checked with ty~~
* ✅ ~~async - no blocking calls, user links off the event loop~~
* ✅ ~~tests - 85 offline tests, run before every push~~
* ✅ ~~Python 3.15 and latest libraries~~
* ✅ ~~owner commands enabled~~
```

Notes on the open feature items:

- Apex shortcuts: `/apex mod` already expands aura / zen / affinity / rarity shortcuts; apex names have
  none.
- Remove rarity: `/ship rarity` still exists.
- Image URLs: `res/apex.py` and `cogs/img.py` point at the `v3` branch, `res/common.py` at `master`.
  The default branch is `master`, not `main`.
- ❓ Ladder - Marshal tier: SS / SSS / SSSS are the Marshal dailies, so this may already be done.
- Notifications: the rank checker runs every 30 minutes; sending the DM is a TODO in `cogs/firi.py`.
- Invader layout: `res/mission_image.py` renders a mission's waves; no command uses it yet. Render it
  with `asyncio.to_thread` when it gets one.

## Standards

- **Python 3.15** (`.python-version`, `requires-python = ">=3.15"`). discord.py 2.7.1 still uses
  `asyncio.iscoroutinefunction`, which Python 3.16 removes: update discord.py before moving to 3.16.
- **uv** for dependencies and running: `uv add`, `uv add --dev`, `uv run …`.
  - The local venv can hold packages installed outside the lockfile, which a plain sync removes. Use
    `--no-sync` (`uv run --no-sync …`, `uv add --dev --no-sync …`), then install new dev tools with
    `uv pip install --python .venv/bin/python …`.
- **ruff** for lint and format, configured in `pyproject.toml`: `uv run --no-sync ruff check .` and
  `uv run --no-sync ruff format .`. Gitignored files are skipped automatically.
- **pytest** for tests: `uv run --no-sync pytest`. Tests are offline: no Discord connection and no
  game API calls.

## Application hygiene

Legend: ✅ done · ⏳ in progress · ⬜ not started

- ✅ **Tests** (85 tests, about 0.5 s)
  - ✅ pytest + pytest-asyncio as dev dependencies; settings in `pyproject.toml`.
  - ✅ `tests/test_extensions.py`: every cog loads into a bot that never connects (sign-in and
    background loops stubbed) and registers its commands; `/weapon` subcommands pinned.
  - ✅ `tests/test_common.py`: `sanitise_input`, `customemoji` (found + `[name]` fallback),
    `embed_pagination` (2,000-char pages), `ship_search` (exact + fuzzy).
  - ✅ `tests/test_embeds.py`: `/mod ship|info|rarity` and `/apex rank` output.
  - ✅ `tests/test_userdb.py`: temp DB; slots 1/2 and the cap, claimed pilot rejected, unlink cascade,
    notifications, rank and name updates.
  - ✅ `tests/test_display.py`: stage titles, ship names by game ID, invader embed. Found and fixed:
    ship ID 0 showed the last ship instead of `#0`.
  - ✅ `tests/test_listing.py`: apex search/detail, prices, `ShipLister` / `ShipData`.
  - ✅ `tests/test_sqlite_util.py`: every `rocbot.sqlite` query returns sane data (catches hand edits that
    break a view); all 21 rotation days present; `log_mission` in a temp folder.
  - ✅ `tests/test_leaderboard.py`: entry formatting, apex labels, paging, `/ladder` and pilot search with
    a stand-in API (one failed difficulty doesn't break the search).
  - ✅ `tests/test_mission_embeds.py`: daily/community/VIP embeds, specialist labels, fetch failure and
    outdated client; stand-ins for the API, intel and mission logging.
  - ✅ `tests/test_mission.py`: the old 21-day predictor and the wave image. Found and fixed: the
    predictor asked for rotation day 21 (rows are 0–20) every 21st day; dormant while `/next` is off.
  - ✅ The local pre-push hook runs the suite after its leak scan and blocks the push if a test
    fails (`SKIP_TESTS=1 git push` skips it once).
- ✅ **Formatting**
  - ✅ ruff config (py315, 88 columns, rules E4/E7/E9/F/I/UP/B/ASYNC).
  - ✅ Autofixes, `ruff format`, hand fixes; `ruff check` is clean. Three `/weapon` commands shared the
    method name `damage`; renamed.
  - ✅ `print()` → `logging`: `bot.py` sets it up once (discord.log + console); modules use
    `logging.getLogger(__name__)`; search and missing-emoji lines are debug-level.
  - ✅ Dead code removed (about 230 lines of commented-out helpers, `sql_apex_search`). Kept on
    purpose: `sql_daily_obj` (planned reuse) and the recovered apex SQL.
- ✅ **Types**: `ty` with `return-type-inference = "always"`, so unannotated functions are checked
  through their inferred return types instead of being skipped. `uv run --no-sync ty check bot.py cogs res tests`
  is clean. Turning it on found that a ship lookup could return `None` and crash later in embed code;
  it now raises a clear `LookupError`. New code gets annotations; old code is annotated when touched,
  not in one sweep.
- ✅ **Async**
  - ✅ Audit: no blocking network or sleep calls (API traffic is aiohttp); ruff ASYNC rules clean.
  - Remaining sync work in async code is SQLite on small local files (milliseconds):
    `sqlite_util.log_mission` (to be retired) and the rank checker's reads.
  - ✅ `userdb` SQLite calls run in worker threads (`asyncio.to_thread`, still behind the lock).
- ✅ **Dependencies**: all packages at their latest versions (aiohttp 3.14.5, discord.py 2.7.1,
  pillow 13.0.0, rapidfuzz 4.0.1); lockfile checked against PyPI (308 files, all match).
- ✅ **Structure**: the extension list lives in `cogs/__init__.py` (`EXTENSIONS`); `bot.py` and the tests
  share it.
- ✅ **Owner commands**: the owner cog (`!load`, `!unload`, `!reload`, `!shutdown`, `!me`) is loaded at
  start-up. The `test` command is owner-only and hidden from non-admins' slash list.
- ⬜ Retire `log_mission` and `mission_log.sqlite` (scheduled; its data is collected elsewhere now).
