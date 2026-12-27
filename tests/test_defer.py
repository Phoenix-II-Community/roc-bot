"""Commands that call the game must defer first: Discord drops a slash reply that takes over 3 s."""

from typing import Any

import pytest

pytest.importorskip("p2client")

import cogs.firi as firi_cog  # noqa: E402
import cogs.leaderboard as lb_cog  # noqa: E402


def _recorder(name):
    async def fake(ctx, *args, **kwargs):
        ctx.events.append(name)

    return fake


@pytest.mark.parametrize(
    ("command", "patched", "args"),
    [
        ("leaderboard_group", "embed_ladder", ("sss",)),
        ("lb_specialist", "embed_ladder_specialist", ()),
        ("lb_search", "embed_ladder_search", ("pilot", None)),
    ],
)
async def test_leaderboard_commands_defer(ctx, monkeypatch, command, patched, args):
    monkeypatch.setattr(lb_cog, patched, _recorder("work"))
    cog = lb_cog.LeaderboardCog(client=None)
    await getattr(cog, command).callback(cog, ctx, *args)
    assert ctx.events == ["defer", "work"]


async def test_firi_mods_defers(ctx, monkeypatch):
    monkeypatch.setattr(firi_cog, "embed_mods", _recorder("work"))
    cog: Any = firi_cog.FiriCog.__new__(firi_cog.FiriCog)
    cog.http = object()
    await cog.firi_mods.callback(cog, ctx, "daily-marshal/hard-4013")
    assert ctx.events == ["defer", "work"]


async def test_firi_link_defers_before_fetching(ctx, monkeypatch):
    import p2client

    def boom(http):
        raise RuntimeError("offline")

    monkeypatch.setattr(p2client, "fetch_stage_ids", boom)
    cog: Any = firi_cog.FiriCog.__new__(firi_cog.FiriCog)
    cog.http = object()
    await cog.firi_link.callback(cog, ctx, "Somebody")
    assert ctx.events[0] == "defer"
    assert "Could not fetch" in ctx.sent[-1].content
