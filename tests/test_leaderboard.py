"""Leaderboard formatting, paging and pilot search. The game API is replaced with canned entries."""

from types import SimpleNamespace

import pytest

from res import leaderboard as lb
from res.data import apex_ships, ships_name_by_num


def entry(rank, pilot, score=100, ship_id=1, apex_idx=0, mods=(), progress="5-4"):
    return {
        "rank": rank,
        "pilot": pilot,
        "score": score,
        "time_str": f"1:{rank:02d}.00",
        "progress": progress,
        "ship_id": ship_id,
        "apex_idx": apex_idx,
        "mods": list(mods),
    }


def test_ship_apex_str():
    first = ships_name_by_num[0]
    assert lb._ship_apex_str(entry(1, "a", ship_id=0)) == ""
    assert lb._ship_apex_str(entry(1, "a", ship_id=1)) == first
    assert lb._ship_apex_str(entry(1, "a", ship_id=9999)) == "#9999"
    apex = apex_ships[0]
    ranks = lb._ship_apex_ranks[apex["id"]]
    got = lb._ship_apex_str(entry(1, "a", ship_id=apex["id"], apex_idx=1))
    assert got == f"{ships_name_by_num[apex['id'] - 1]} {ranks[0]}"


def test_mods_str_marks_apex():
    assert lb._mods_str(entry(1, "a")) == ""
    assert (
        lb._mods_str(entry(1, "a", mods=["One", "Two", "Apex❆"]))
        == "One · Two · **Apex❆**"
    )
    assert lb._mods_str(entry(1, "a", mods=["One"])) == "One"


def test_progress_and_max_score():
    entries = [entry(1, "a", score=500), entry(2, "b", score=300, progress="4-2")]
    top = lb._mission_max_score(entries)
    assert top == 500
    assert lb._mission_max_score([]) == 0
    assert lb._progress_display(entries[0], top) == "✓"
    assert lb._progress_display(entries[1], top) == "4-2"
    assert lb._progress_display(entries[1], 0) == "4-2"


def test_fmt_entry():
    line = lb._fmt_entry(entry(3, "Pilot", ship_id=0), max_score=100)
    assert line == "**3.** ✓ `1:03.00` Pilot"
    assert "**Pilot**" in lb._fmt_entry(entry(3, "Pilot"), highlight=True)


async def test_ladder_view_pages():
    entries = [entry(r, f"p{r}") for r in range(1, 24)]
    view = lb.LadderView(entries, None, 100, "Title", 0x123456)
    assert len(view.pages) == 3
    assert view.prev_btn.disabled and not view.next_btn.disabled
    embed = view.build_embed()
    assert embed.footer.text == "Ranks 1–10 · Page 1/3 · 23 fetched"
    view.page = 2
    view._refresh_buttons()
    assert view.next_btn.disabled
    assert view.build_embed().footer.text.startswith("Ranks 21–23 · Page 3/3")


async def test_ladder_view_empty():
    view = lb.LadderView([], None, 0, "Empty", 0)
    assert view.build_embed().description == "—"
    assert view.prev_btn.disabled and view.next_btn.disabled


@pytest.fixture
def api(monkeypatch):
    """Stand-in for the game API: three difficulties with fixed ladders."""
    ladders = {
        "ss": [entry(1, "Alpha"), entry(2, "Bravo", score=90)],
        "sss": [entry(1, "Charlie"), entry(2, "Alpha", score=80)],
        "ssss": [entry(r, f"p{r}") for r in range(1, 9)]
        + [entry(9, "Alpha", score=70)],
    }

    async def resilient(http, fn, *a, **k):
        return await fn(*a, **k)

    async def get_session(http):
        return "session"

    async def fetch_ladder(http, session, stage_id, count=None):
        return ladders[stage_id.split("/")[0]]

    monkeypatch.setattr(lb, "fetch_stage_ids", lambda http: None)
    monkeypatch.setattr(lb, "current_day_number", lambda: 4013)
    monkeypatch.setattr(
        lb, "resolve_stage_id", lambda s, day: f"{s}/daily-marshal/x-{day}"
    )
    monkeypatch.setattr(
        lb,
        "_stage_title_parts",
        lambda sid: ("x", sid.split("/")[0].upper(), "4013", 1),
    )
    monkeypatch.setattr(lb, "get_session", get_session)
    monkeypatch.setattr(lb, "resilient", resilient)
    monkeypatch.setattr(lb, "fetch_ladder", fetch_ladder)
    return ladders


@pytest.fixture
def bot_ctx(ctx):
    ctx.bot = SimpleNamespace(emojis=[])
    return ctx


async def test_embed_ladder(api, bot_ctx):
    await lb.embed_ladder(bot_ctx, http=None, stage="ssss")
    sent = bot_ctx.sent[0]
    assert "SSSS · Mission 4013" in sent.embed.title
    assert sent.embed.footer.text == "Ranks 1–9 · Page 1/1 · 9 fetched"
    assert sent.view.total == 9


async def test_search_all_difficulties(api, bot_ctx):
    await lb.embed_ladder_search(bot_ctx, http=None, pilot="alpha")
    (embed,) = bot_ctx.embeds
    assert "Alpha" in embed.title
    lines = embed.description.splitlines()
    assert [line.split()[0] for line in lines] == ["**SS**", "**SSS**", "**SSSS**"]
    assert "rank **9**" in lines[2]


async def test_search_one_difficulty_shows_neighbours(api, bot_ctx):
    await lb.embed_ladder_search(bot_ctx, http=None, pilot="alpha", stage="ssss")
    (embed,) = bot_ctx.embeds
    lines = embed.description.splitlines()
    assert len(lines) == 4  # three above, the pilot, none below
    assert "**Alpha**" in lines[-1]
    assert embed.footer.text == "Ranks 6–9 of 9 fetched"


async def test_search_not_found(api, bot_ctx):
    await lb.embed_ladder_search(bot_ctx, http=None, pilot="zzzzqqqq")
    msg = bot_ctx.sent[0].content
    assert msg.startswith("Pilot `zzzzqqqq` not found.")
    assert "entries" in msg


async def test_search_survives_one_failed_difficulty(api, bot_ctx, monkeypatch):
    async def fetch_ladder(http, session, stage_id, count=None):
        if stage_id.startswith("sss/"):
            raise RuntimeError("boom")
        return api[stage_id.split("/")[0]]

    monkeypatch.setattr(lb, "fetch_ladder", fetch_ladder)
    await lb.embed_ladder_search(bot_ctx, http=None, pilot="alpha")
    (embed,) = bot_ctx.embeds
    assert len(embed.description.splitlines()) == 2  # SS and SSSS; SSS failed
