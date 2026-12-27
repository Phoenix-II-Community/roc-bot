"""Display helpers for Firi Games API embeds (no API access; data comes from p2client)."""

from res.common import customemoji
from res.data import ships_all, ships_name_by_num

_DIFF_TO_TIER: dict[str, tuple[str, int]] = {
    "easy": ("SS", 0x57F287),
    "normal": ("SSS", 0xFF8C00),
    "hard": ("SSSS", 0xA855F7),
}


def _stage_title_parts(stage_id: str) -> tuple[str, str, str, int]:
    """Return (diff, tier, day, colour) parsed from a stage_id."""
    parts = stage_id.rsplit("/", 1)[-1].split("-", 1)
    diff, day = (parts[0], parts[1]) if len(parts) == 2 else ("normal", "?")
    tier, colour = _DIFF_TO_TIER.get(diff, ("SSS", 0xFF8C00))
    return diff, tier, day, colour


def _game_ship_name(game_id: int) -> str:
    """Ship name for a 1-based game ship ID; unknown IDs show as '#ID'."""
    if 1 <= game_id <= len(ships_name_by_num):
        return ships_name_by_num[game_id - 1]
    return f"#{game_id}"


def _specialist_heading(ship_ids: list[int], ns) -> str:
    """Return the specialist suffix for the field heading, with emoji.

    Single ship  → ":emoji: Solo Mission"
    Pool of ships → ":phalanx: Phalanx Ships" (using common aura/zen theme)
    """

    def _emoji_prefix(name: str) -> str:
        e = str(customemoji(ns, name))
        return f"{e} " if not e.startswith("[") else ""

    if len(ship_ids) == 1:
        name = _game_ship_name(ship_ids[0])
        return f"{_emoji_prefix(name)}Solo Mission"
    names = [_game_ship_name(sid) for sid in ship_ids]
    ship_map = {s["name"]: (s["aura"], s["zen"]) for s in ships_all}
    matched = [ship_map[n] for n in names if n in ship_map]
    auras = {a for a, _ in matched}
    zens = {z for _, z in matched}
    if len(auras) == 1:
        aura = auras.pop()
        return f"{_emoji_prefix(aura)}{aura} Ships"
    if len(zens) == 1:
        zen = zens.pop()
        return f"{_emoji_prefix(zen)}{zen} Ships"
    return "Ships"
