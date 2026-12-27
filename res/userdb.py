"""
User account database (rocbot-users.sqlite — gitignored).

Stores Discord ↔ Firi Games player links and rank notification subscriptions.
Kept separate from rocbot.sqlite so user-generated writes never touch game data.

Schema
------
firi_accounts
    discord_id      TEXT       — Discord snowflake (stable forever)
    slot            INTEGER    — 1 or 2 (max 2 accounts per Discord user)
    pilot_name      TEXT       — display name at link time (can change in-game)
    firi_player_id  TEXT       — stable internal player ID from the leaderboard
    linked_at       INTEGER    — unix timestamp

firi_notifications
    discord_id  TEXT     — FK → firi_accounts
    slot        INTEGER  — FK → firi_accounts
    difficulty  TEXT     — 'ss' | 'sss' | 'ssss'
    last_rank   INTEGER  — last observed rank; NULL until first check runs
"""

import asyncio
import sqlite3
import time
from collections.abc import Generator
from contextlib import contextmanager

_DB = "rocbot-users.sqlite"
# Writes are serialised by this lock; every query runs in a worker thread
# (asyncio.to_thread) so SQLite never blocks the bot's event loop.
_lock = asyncio.Lock()


@contextmanager
def _connect(rows: bool = False) -> Generator[sqlite3.Connection]:
    con = sqlite3.connect(_DB)
    if rows:
        con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def init_db() -> None:
    con = sqlite3.connect(_DB)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("""
        CREATE TABLE IF NOT EXISTS firi_accounts (
            discord_id     TEXT    NOT NULL,
            slot           INTEGER NOT NULL DEFAULT 1,
            pilot_name     TEXT    NOT NULL,
            firi_player_id TEXT,
            linked_at      INTEGER NOT NULL,
            PRIMARY KEY (discord_id, slot),
            CHECK (slot IN (1, 2))
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS firi_notifications (
            discord_id  TEXT    NOT NULL,
            slot        INTEGER NOT NULL DEFAULT 1,
            difficulty  TEXT    NOT NULL,
            last_rank   INTEGER,
            PRIMARY KEY (discord_id, slot, difficulty),
            FOREIGN KEY (discord_id, slot) REFERENCES firi_accounts (discord_id, slot),
            CHECK (difficulty IN ('ss', 'sss', 'ssss'))
        )
    """)
    con.commit()
    con.close()


def _link_account(discord_id: str, pilot_name: str, firi_player_id: str | None) -> str:
    with _connect(rows=True) as con:
        # Check if this firi_player_id is already claimed by someone else
        if firi_player_id:
            clash = con.execute(
                "SELECT discord_id, slot, pilot_name FROM firi_accounts "
                "WHERE firi_player_id = ? AND discord_id != ?",
                (firi_player_id, discord_id),
            ).fetchone()
            if clash:
                return (
                    f"That pilot ID is already linked to another account "
                    f"(slot {clash['slot']}). Contact the bot owner to resolve this."
                )

        # Count existing slots for this Discord user
        existing = con.execute(
            "SELECT slot FROM firi_accounts WHERE discord_id = ? ORDER BY slot",
            (discord_id,),
        ).fetchall()
        used_slots = {row["slot"] for row in existing}

        if len(used_slots) >= 2:
            return (
                "You already have 2 accounts linked. "
                "Use `/firi unlink` to remove one first."
            )

        slot = 1 if 1 not in used_slots else 2
        con.execute(
            "INSERT OR REPLACE INTO firi_accounts "
            "(discord_id, slot, pilot_name, firi_player_id, linked_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (discord_id, slot, pilot_name, firi_player_id, int(time.time())),
        )
        con.commit()
        return f"Linked **{pilot_name}** to slot {slot}."


async def link_account(
    discord_id: str,
    pilot_name: str,
    firi_player_id: str | None = None,
) -> str:
    """
    Link a pilot to a Discord user. Returns a human-readable result string.

    - Rejects if firi_player_id is already claimed by another Discord user.
    - Rejects if the Discord user already has 2 linked accounts.
    - Assigns slot 1 or 2 automatically.
    """
    async with _lock:
        return await asyncio.to_thread(
            _link_account, str(discord_id), pilot_name, firi_player_id
        )


def _unlink_account(discord_id: str, slot: int) -> str:
    with _connect() as con:
        cur = con.execute(
            "DELETE FROM firi_accounts WHERE discord_id = ? AND slot = ?",
            (discord_id, slot),
        )
        # Cascade: remove notification subscriptions for this slot
        con.execute(
            "DELETE FROM firi_notifications WHERE discord_id = ? AND slot = ?",
            (discord_id, slot),
        )
        con.commit()
        return (
            f"Slot {slot} unlinked."
            if cur.rowcount > 0
            else f"No account in slot {slot}."
        )


async def unlink_account(discord_id: str, slot: int) -> str:
    """Remove a linked account by slot. Returns a human-readable result string."""
    async with _lock:
        return await asyncio.to_thread(_unlink_account, str(discord_id), slot)


def _get_accounts(discord_id: str) -> list[dict]:
    with _connect(rows=True) as con:
        rows = con.execute(
            "SELECT * FROM firi_accounts WHERE discord_id = ? ORDER BY slot",
            (discord_id,),
        ).fetchall()
        return [dict(r) for r in rows]


async def get_accounts(discord_id: str) -> list[dict]:
    """Return all linked accounts for a Discord user (0, 1, or 2 rows)."""
    return await asyncio.to_thread(_get_accounts, str(discord_id))


def _set_notification(
    discord_id: str, slot: int, difficulty: str, enabled: bool
) -> str:
    with _connect() as con:
        account = con.execute(
            "SELECT 1 FROM firi_accounts WHERE discord_id = ? AND slot = ?",
            (discord_id, slot),
        ).fetchone()
        if not account:
            return f"No account in slot {slot} to subscribe."

        if enabled:
            con.execute(
                "INSERT OR IGNORE INTO firi_notifications (discord_id, slot, difficulty) "
                "VALUES (?, ?, ?)",
                (discord_id, slot, difficulty),
            )
            msg = f"Subscribed slot {slot} to rank-loss alerts for **{difficulty.upper()}**."
        else:
            con.execute(
                "DELETE FROM firi_notifications "
                "WHERE discord_id = ? AND slot = ? AND difficulty = ?",
                (discord_id, slot, difficulty),
            )
            msg = f"Unsubscribed slot {slot} from **{difficulty.upper()}** alerts."
        con.commit()
        return msg


async def set_notification(
    discord_id: str, slot: int, difficulty: str, enabled: bool
) -> str:
    """Subscribe or unsubscribe a slot from rank-loss notifications for a difficulty."""
    async with _lock:
        return await asyncio.to_thread(
            _set_notification, str(discord_id), slot, difficulty, enabled
        )


def _get_all_notification_subscriptions() -> list[dict]:
    with _connect(rows=True) as con:
        rows = con.execute("""
            SELECT n.discord_id, n.slot, n.difficulty, n.last_rank,
                   a.pilot_name, a.firi_player_id
            FROM firi_notifications n
            JOIN firi_accounts a USING (discord_id, slot)
        """).fetchall()
        return [dict(r) for r in rows]


async def get_all_notification_subscriptions() -> list[dict]:
    """Return every active notification row — used by the background rank checker."""
    return await asyncio.to_thread(_get_all_notification_subscriptions)


def _update_last_rank(discord_id: str, slot: int, difficulty: str, rank: int) -> None:
    with _connect() as con:
        con.execute(
            "UPDATE firi_notifications SET last_rank = ? "
            "WHERE discord_id = ? AND slot = ? AND difficulty = ?",
            (rank, discord_id, slot, difficulty),
        )
        con.commit()


async def update_last_rank(
    discord_id: str, slot: int, difficulty: str, rank: int
) -> None:
    """Update the stored rank after a check — used by the background rank checker."""
    async with _lock:
        await asyncio.to_thread(
            _update_last_rank, str(discord_id), slot, difficulty, rank
        )


def _update_pilot_name(discord_id: str, slot: int, new_name: str) -> None:
    with _connect() as con:
        con.execute(
            "UPDATE firi_accounts SET pilot_name = ? WHERE discord_id = ? AND slot = ?",
            (new_name, discord_id, slot),
        )
        con.commit()


async def update_pilot_name(discord_id: str, slot: int, new_name: str) -> None:
    """Update stored pilot_name when a name change is detected on the leaderboard."""
    async with _lock:
        await asyncio.to_thread(_update_pilot_name, str(discord_id), slot, new_name)
