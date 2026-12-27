from res.common import customemoji, embed_pagination, sanitise_input, ship_search


def test_sanitise_input_strips_non_word_characters():
    assert sanitise_input("Doomsday Bomb!") == "DoomsdayBomb"
    assert sanitise_input("NC-271") == "NC271"


def test_customemoji_found(bot_self):
    assert str(customemoji(bot_self, "Barrier")) == "<:barrier:1>"


def test_customemoji_missing_falls_back_to_bracketed_name(bot_self):
    assert customemoji(bot_self, "doomsday_bomb") == "[doomsday_bomb]"


def test_embed_pagination_respects_discord_limit():
    lines = [f"line {i} " + "x" * 50 for i in range(200)]
    pages = embed_pagination(lines)
    assert len(pages) > 1
    assert all(len(p) <= 2000 for p in pages)
    assert "".join(pages).count("line ") == 200


def test_ship_search_exact_and_fuzzy():
    assert ship_search("Shinova") == "Shinova"
    assert ship_search("shinov") == "Shinova"


def test_best_match():
    import pytest

    from res.fuzzy import best_match

    assert best_match("shinva", ["Shinova", "Antioch"]) == "Shinova"
    with pytest.raises(LookupError):
        best_match("anything", [])
