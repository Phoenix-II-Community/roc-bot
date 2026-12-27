"""Display helpers: plain data in, text out. No API calls."""

from res.data import ships_name_by_num
from res.firi_display import _game_ship_name, _stage_title_parts
from res.invaders import get_i_embed


def test_stage_title_parts():
    assert _stage_title_parts("daily-marshal/hard-4013")[:3] == ("hard", "SSSS", "4013")
    assert _stage_title_parts("daily-marshal/easy-1")[:3] == ("easy", "SS", "1")


def test_game_ship_name_known_and_unknown():
    assert _game_ship_name(1) == ships_name_by_num[0]
    assert _game_ship_name(10_000) == "#10000"
    assert _game_ship_name(0) == "#0"


def test_invader_embed(bot_self):
    embed = get_i_embed(bot_self, "roc")
    assert embed.title
