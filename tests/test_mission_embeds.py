"""Daily, community and VIP mission embeds. Fetching, intel and mission logging are stand-ins:
nothing reaches the game API, and nothing is written to mission_log.sqlite."""

from collections import Counter
from types import SimpleNamespace

import pytest

from res import firi
from res.data import ships_all, ships_name_by_num

INTEL = {
    "species": ["Raven", "Condor"],
    "has_condor": True,
    "has_roc": False,
    "damage": "Energy",
    "turrets": ["Laser", "Missile"],
    "world": "Arc",
    "emoji_names": ["raven", "condor"],
}


def stage(name, specialist=(), acts=5):
    return {
        "name": name,
        "acts": acts,
        "waves_per_act": 4,
        "wave_types": [[2, 3]] * (acts * 4),
        "specialist_ship_ids": list(specialist),
    }


def game_id(ship_name):
    return ships_name_by_num.index(ship_name) + 1


@pytest.fixture
def logged(monkeypatch):
    calls = []
    monkeypatch.setattr(firi, "log_mission", lambda *a: calls.append(a))
    monkeypatch.setattr(firi, "stage_intel", lambda s: dict(INTEL))
    return calls


@pytest.fixture
def stages(monkeypatch):
    today = [
        stage("daily-marshal/hard-4013"),
        stage("daily-marshal/easy-4013", specialist=[1]),
        stage("daily-marshal/normal-4013"),
        stage("community-77", acts=6),
        stage("vip-special-78", acts=6),
    ]

    async def fetch_stages(http):
        return today

    monkeypatch.setattr(firi, "fetch_stages", fetch_stages)
    return today


@pytest.fixture
def bot_ctx(ctx):
    ctx.bot = SimpleNamespace(emojis=[])
    return ctx


def test_specialist_label_single_and_pool():
    first = ships_all[0]
    assert firi._specialist_label([game_id(first["name"])]) == f"Ship: {first['name']}"
    by_aura = Counter(s["aura"] for s in ships_all)
    aura = next(a for a, n in by_aura.items() if n >= 2)
    pool = [s["name"] for s in ships_all if s["aura"] == aura][:2]
    label = firi._specialist_label([game_id(n) for n in pool])
    assert label == f"Ships ({aura}): {pool[0]} · {pool[1]}"


def test_intel_description(logged):
    text = firi._intel_description(stage("daily-marshal/hard-4013", specialist=[1]))
    assert text.splitlines() == [
        "Invaders: Raven · Condor",
        "Condor ⚠",
        "Damage type: Energy",
        "Turrets: Laser · Missile",
        f"Ship: {ships_name_by_num[0]}",
        "5 acts × 4 waves",
    ]


async def test_daily_missions(logged, stages, bot_ctx):
    await firi.embed_daily_missions(bot_ctx, http=None)
    (embed,) = bot_ctx.embeds
    assert embed.title == "Daily mission #4013"
    assert [line.split(" - ")[0] for line in embed.description.splitlines()] == [
        "S2",
        "S3",
        "S4",
    ]
    assert embed.fields[0].name.startswith("S2 Specialist")
    assert ships_name_by_num[0] in embed.fields[0].value
    assert [c[0] for c in logged] == [
        "daily-marshal/easy-4013",
        "daily-marshal/normal-4013",
        "daily-marshal/hard-4013",
    ]


async def test_community_and_vip(logged, stages, bot_ctx):
    await firi.embed_community_mission(bot_ctx, http=None)
    await firi.embed_vip_mission(bot_ctx, http=None)
    community, vip = bot_ctx.embeds
    assert community.title == "Community Mission #77"
    assert community.colour.value == firi._COMMUNITY_COLOUR
    assert vip.title == "VIP Mission #78"
    assert vip.footer.text == "vip-special-78"
    assert [c[0] for c in logged] == ["community-77", "vip-special-78"]


async def test_missing_missions(logged, monkeypatch, bot_ctx):
    async def only_daily(http):
        return [stage("daily-marshal/hard-4013")]

    monkeypatch.setattr(firi, "fetch_stages", only_daily)
    await firi.embed_community_mission(bot_ctx, http=None)
    await firi.embed_vip_mission(bot_ctx, http=None)
    assert [s.content for s in bot_ctx.sent] == [
        "No community mission found.",
        "No VIP mission found.",
    ]


async def test_fetch_failure_and_outdated_client(logged, monkeypatch, bot_ctx):
    async def none(http):
        return None

    async def outdated(http):
        raise firi.ClientOutdated()

    monkeypatch.setattr(firi, "fetch_stages", none)
    await firi.embed_daily_missions(bot_ctx, http=None)
    monkeypatch.setattr(firi, "fetch_stages", outdated)
    await firi.embed_daily_missions(bot_ctx, http=None)
    assert [s.content for s in bot_ctx.sent] == [
        "Error fetching mission data.",
        firi.OUTDATED_MSG,
    ]
    assert logged == []


def test_mission_image_embed(logged):
    embed, file = firi._mission_image_embed(stage("daily-marshal/hard-4013"))
    assert embed.image.url == "attachment://mission.png"
    assert file.filename == "mission.png"
