"""The old 21-day rotation predictor (kept for /next) and the mission wave image."""

import io
from datetime import UTC, datetime

import pytest
from PIL import Image

from res import mission
from res.mission_image import render_stage


class FixedDatetime(datetime):
    at = datetime(2026, 12, 27, 12, tzinfo=UTC)

    @classmethod
    def now(cls, tz=None):
        return cls.at


@pytest.mark.parametrize(
    "at",
    [
        datetime(2019, 8, 18, tzinfo=UTC),
        datetime(2026, 12, 27, tzinfo=UTC),
        datetime(2026, 12, 28, tzinfo=UTC),
    ],
)
def test_rotation_day_always_has_a_row(monkeypatch, bot_self, at):
    """Day numbers run 0-20 to match m_daily; 21 used to be returned on every 21st day."""
    monkeypatch.setattr(FixedDatetime, "at", at)
    monkeypatch.setattr(mission, "datetime", FixedDatetime)
    for sub in ("today", "next"):
        m = mission.Mission(bot_self, sub)
        assert 0 <= m.day_number() <= 20
        assert m.embed_daily.title


def test_next_is_one_ahead(monkeypatch, bot_self):
    monkeypatch.setattr(mission, "datetime", FixedDatetime)
    today = mission.Mission(bot_self, "today")
    nxt = mission.Mission(bot_self, "next")
    assert nxt.mission_number() == today.mission_number() + 1
    assert nxt.day_number() == (today.day_number() + 1) % 21
    description = today.embed_daily.description
    assert description and f"Daily Mission #{today.mission_number()}" in description


@pytest.mark.parametrize("acts", [5, 6])
def test_render_stage_png(acts):
    png = render_stage(
        {
            "name": "daily-marshal/hard-4013",
            "acts": acts,
            "waves_per_act": 4,
            "wave_types": [[2, 7, 14], [99]]
            * (acts * 2),  # 99: an unknown type still draws
        }
    )
    img = Image.open(io.BytesIO(png))
    assert img.format == "PNG"
    taller = render_stage(
        {"name": "x", "acts": acts + 1, "waves_per_act": 4, "wave_types": []}
    )
    assert Image.open(io.BytesIO(taller)).height > img.height
