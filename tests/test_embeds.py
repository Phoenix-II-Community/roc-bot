"""Command output, checked through the res/ helpers the cogs call."""

from res.apex import embed_apex_ranks
from res.mods import embed_mod_info, embed_mod_rarity, embed_mod_ship


async def test_mod_ship_lists_mods(bot_self, ctx):
    await embed_mod_ship(bot_self, ctx, "Shinova")
    assert ctx.embeds, ctx.sent
    assert "Shinova" in (ctx.embeds[0].title or "")


async def test_mod_info_ability_name(bot_self, ctx):
    await embed_mod_info(bot_self, ctx, "barrier")
    assert ctx.embeds, ctx.sent


async def test_mod_info_unknown(bot_self, ctx):
    await embed_mod_info(bot_self, ctx, "zzzzqqq")
    assert ctx.sent


async def test_mod_rarity_exact_and_fuzzy(bot_self, ctx):
    await embed_mod_rarity(bot_self, ctx, "legendary")
    assert ctx.embeds, ctx.sent
    exact = ctx.embeds[0].title
    ctx.sent.clear()
    await embed_mod_rarity(bot_self, ctx, "legendry")  # fuzzy: closest rarity wins
    assert ctx.embeds[0].title == exact


async def test_apex_ranks(ctx):
    await embed_apex_ranks(ctx)
    assert ctx.embeds
