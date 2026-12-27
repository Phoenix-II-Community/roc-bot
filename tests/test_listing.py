"""Ship listings, ship cards, prices and apex search: the core (non-API) commands."""

import pytest

from res.apex import embed_apex_detail, embed_apex_search_list
from res.common import ShipData, ShipLister, argument_parser
from res.price import ApexPrices, Prices


def test_argument_parser_shortcut_and_full_name():
    assert argument_parser("aura", "ba") == "Barrier"
    assert argument_parser("aura", "Barrier") == "Barrier"


def test_argument_parser_short_word_that_is_not_a_shortcut():
    # Four characters or fewer, but not a shortcut: should still fuzzy-match.
    assert argument_parser("aura", "barr") == "Barrier"


def test_argument_parser_rand():
    assert argument_parser("rand", "5") == "5"
    assert argument_parser("rand", "lots") == 10


def _lines(text):
    return [line for line in text.splitlines() if line.strip()]


async def test_ship_lister_aura(bot_self, ctx):
    await ShipLister(bot_self, ctx, "barrier", "aura").create_embed()
    assert len(ctx.embeds) == 1
    text = ctx.embeds[0].description
    assert len(_lines(text)) == 10  # 10 ships have Barrier


async def test_ship_lister_all_pages(bot_self, ctx):
    await ShipLister(bot_self, ctx, None, "all").create_embed()
    assert len(ctx.embeds) >= 1
    assert all(len(e.description) <= 2000 for e in ctx.embeds)
    assert sum(len(_lines(e.description)) for e in ctx.embeds) == 100


@pytest.mark.parametrize("qty", ["3", "7"])
async def test_ship_lister_random(bot_self, ctx, qty):
    await ShipLister(bot_self, ctx, qty, "rand").create_embed()
    assert len(_lines(ctx.embeds[0].description)) == int(qty)


def test_ship_card(bot_self):
    card = ShipData(bot_self, "shinova")
    assert card.ship_name == "Shinova"
    title = card.embed_info.title
    assert title and "Shinova" in title
    assert card.embed_detail.description


@pytest.mark.parametrize("kind", ["weapon", "aura", "zen"])
def test_prices(ctx, kind):
    embed = Prices(ctx, kind, None).p_embed()
    assert embed.description and embed.description.strip()


def test_apex_prices(ctx):
    description = ApexPrices(ctx, "apex", None).p_embed().description
    assert description and "\xa2" in description


async def test_apex_search_needs_a_filter(bot_self, ctx):
    await embed_apex_search_list(bot_self, ctx)
    assert "at least one filter" in ctx.sent[0].content


async def test_apex_search_by_ship(bot_self, ctx):
    await embed_apex_search_list(bot_self, ctx, ship="shinova")
    (embed,) = ctx.embeds
    assert "Shinova" in embed.title
    assert "None" not in embed.description  # missing apex emoji shows as [name]


async def test_apex_detail(bot_self, ctx):
    await embed_apex_detail(bot_self, ctx, "shinova", "alpha")
    assert ctx.embeds
