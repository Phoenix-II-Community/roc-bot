"""rocbot.sqlite is edited by hand: check every query the bot relies on still returns sane data."""

import pytest

from res import sqlite_util as q


@pytest.mark.parametrize(
    "fn",
    [
        q.get_ships,
        q.get_ships_player_num,
        q.get_ship_names_alphabetical,
        q.get_invader_names,
        q.sql_dmg_brackets,
        q.sql_rank_obj,
        q.sql_type_obj,
        q.sql_aura_name_obj,
        q.sql_ship_name_obj,
        q.sql_zen_name_obj,
        q.sql_apex_num_obj,
        q.sql_invader_obj,
        q.sql_p_a_obj,
        q.sql_apex_all_obj,
        q.sql_all_ship_mods,
    ],
)
def test_query_returns_rows(fn):
    assert len(fn()) > 0


def test_ship_names_unique_and_sorted():
    names = q.sql_ship_name_obj()
    assert len(names) == len(set(names))
    alphabetical = q.get_ship_names_alphabetical()
    assert alphabetical == sorted(alphabetical)  # SQLite ORDER BY: case-sensitive


def test_daily_rotation_has_all_21_days():
    for day in range(21):
        row = q.sql_daily_obj(day)
        assert row is not None, f"m_daily has no row for day {day}"
        assert row["map"] and row["colour"]


@pytest.mark.parametrize("kind", ["weapon", "aura", "zen"])
def test_prices(kind):
    assert len(q.sql_p_s_obj(kind)) > 0


def test_shortcuts():
    shortcuts = q.sql_shortcuts_dict()
    assert shortcuts
    assert all(k and v for k, v in shortcuts.items())
    some = next(iter(shortcuts))
    assert [r["name"] for r in q.shortcut_obj(some)] == [shortcuts[some]]


def test_invader_lookups():
    name = q.get_invader_names()[0]
    rows = q.sql_i_name_obj(name)
    assert rows
    assert q.sql_i_type_obj(rows[0]["type"])


def test_every_ship_mod_has_name_and_type():
    for row in q.sql_all_ship_mods():
        assert row["name"], dict(row)
        assert row["mod_type"], dict(row)


def test_log_mission_keeps_first_observation(tmp_path, monkeypatch):
    """Runs in a temp folder: log_mission writes mission_log.sqlite in the current directory."""
    import sqlite3

    monkeypatch.chdir(tmp_path)
    q.log_mission("daily-marshal/hard-4013", [[1, 2]], 5)
    q.log_mission("daily-marshal/hard-4013", [[9]], 5)  # same day+difficulty: ignored
    q.log_mission("community-77", [[3]], 6)
    q.log_mission("vip-special-78", [[4]], 6)
    rows = (
        sqlite3.connect("mission_log.sqlite")
        .execute("SELECT day, difficulty, wave_json FROM mission_log ORDER BY id")
        .fetchall()
    )
    assert rows == [
        (4013, "hard", "[[1, 2]]"),
        (77, "community", "[[3]]"),
        (78, "vip", "[[4]]"),
    ]
