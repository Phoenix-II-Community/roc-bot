"""
PIL image renderer for Phoenix II mission wave layouts.

Entry point:
    render_stage(stage: dict) -> bytes   # PNG bytes, ready for discord.File

Stage dict shape (produced by res/firi._parse_mission_log):
    {
        "name":         str,            # e.g. "daily-marshal/easy-3815"
        "acts":         int,            # 5 for daily, 6 for community
        "waves_per_act": int,           # always 4
        "wave_types":   list[list[int]] # per-wave invader type IDs
    }
"""

from __future__ import annotations

import io
import struct

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Invader type styles: id → (colour, radius, label)
# Mapping derived from marshal-tier wave frequency analysis.
# IDs 1/4/9 never appear at marshal; assumed sub-marshal variants.
# ---------------------------------------------------------------------------
_STYLES: dict[int, tuple[str, int, str]] = {
    2:  ("#4FC3F7", 7,  "Rv"),   # Raven       — sky blue,    small
    3:  ("#81C784", 7,  "He"),   # Heron        — soft green,  small
    5:  ("#CE93D8", 9,  "Vt"),   # ?Vulture     — purple,      medium (uncertain species)
    6:  ("#FFB74D", 9,  "Eg"),   # Eagle        — amber,       medium
    7:  ("#EF9A9A", 12, "Co"),   # Condor       — light red,   large
    8:  ("#FF7043", 10, "Vu"),   # Vulture      — orange-red,  medium-large
    10: ("#FFB74D", 9,  "Ea"),   # Eagle-A      — amber,       medium
    11: ("#FF7043", 10, "Vl"),   # Vulture      — orange-red,  medium-large
    12: ("#FFD54F", 9,  "Eb"),   # Eagle-B      — yellow,      medium
    13: ("#EF5350", 11, "Vb"),   # Vulture+     — red,         large
    14: ("#B71C1C", 13, "Rc"),   # Roc          — dark red,    boss
    15: ("#880E4F", 13, "RC"),   # Roc          — maroon,      boss
}

# ---------------------------------------------------------------------------
# Layout constants
# ---------------------------------------------------------------------------
PAD        = 12
TITLE_H    = 36
COL_HDR_H  = 22
ROW_LBL_W  = 56
CELL_W     = 115
CELL_H     = 58
LEGEND_H   = 26
BORDER     = 1

BG         = "#1E1F22"   # Discord dark
CELL_BG    = "#2B2D31"
BORDER_CLR = "#3F4147"
TITLE_CLR  = "#E3E5E8"
HDR_CLR    = "#969BA4"
ACT_CLR    = "#72767D"


def _hex(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def render_stage(stage: dict) -> bytes:
    """Render one stage as PNG bytes."""
    acts        = stage["acts"]
    wpact       = stage["waves_per_act"]
    wave_types  = stage["wave_types"]
    name        = stage["name"]

    img_w = PAD + ROW_LBL_W + wpact * CELL_W + PAD
    img_h = PAD + TITLE_H + COL_HDR_H + acts * CELL_H + LEGEND_H + PAD

    img  = Image.new("RGB", (img_w, img_h), BG)
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    # ── title ────────────────────────────────────────────────────────────────
    diff = ("EASY" if "easy" in name else
            "NORMAL" if "normal" in name else
            "HARD" if "hard" in name else
            "COMMUNITY")
    diff_col = {"EASY": "#57F287", "NORMAL": "#FEE75C",
                "HARD": "#ED4245", "COMMUNITY": "#5865F2"}[diff]
    day = name.split("-")[-1] if "-" in name else ""
    title = f"{diff}  ·  day {day}  ·  {acts} acts × {wpact} waves"
    draw.text((PAD, PAD + 6), title, font=font, fill=diff_col)

    # ── column headers ───────────────────────────────────────────────────────
    hdr_y = PAD + TITLE_H
    for w in range(wpact):
        cx = PAD + ROW_LBL_W + w * CELL_W + CELL_W // 2
        draw.text((cx - 6, hdr_y + 4), f"W{w + 1}", font=font, fill=HDR_CLR)

    # ── grid ─────────────────────────────────────────────────────────────────
    grid_top = PAD + TITLE_H + COL_HDR_H
    for a in range(acts):
        row_y = grid_top + a * CELL_H
        # act label
        draw.text(
            (PAD + 4, row_y + CELL_H // 2 - 6),
            f"Act {a + 1}",
            font=font,
            fill=ACT_CLR,
        )
        for w in range(wpact):
            wi = a * wpact + w
            ids = wave_types[wi] if wi < len(wave_types) else []
            cx  = PAD + ROW_LBL_W + w * CELL_W
            cy  = row_y

            # cell background + border
            draw.rectangle(
                [cx + BORDER, cy + BORDER, cx + CELL_W - BORDER, cy + CELL_H - BORDER],
                fill=CELL_BG,
                outline=BORDER_CLR,
            )

            # invader circles
            _draw_invaders(draw, ids, cx, cy, CELL_W, CELL_H)

    # ── legend ───────────────────────────────────────────────────────────────
    all_ids = sorted({t for wave in wave_types for t in wave})
    legend_y = grid_top + acts * CELL_H + 6
    x = PAD
    for tid in all_ids:
        if tid not in _STYLES:
            continue
        col, r, lbl = _STYLES[tid]
        draw.ellipse([x, legend_y + 4, x + r * 2, legend_y + 4 + r * 2],
                     fill=col)
        draw.text((x + r * 2 + 3, legend_y + 4), lbl, font=font, fill=HDR_CLR)
        x += r * 2 + 3 + 22

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


def _draw_invaders(
    draw: ImageDraw.ImageDraw,
    ids: list[int],
    cell_x: int,
    cell_y: int,
    cell_w: int,
    cell_h: int,
) -> None:
    if not ids:
        return

    # compute total icon width so we can centre the group
    radii  = [_STYLES[t][1] if t in _STYLES else 8 for t in ids]
    diam   = [r * 2 for r in radii]
    gap    = 5
    total  = sum(diam) + gap * (len(ids) - 1)
    start  = cell_x + (cell_w - total) // 2
    mid_y  = cell_y + cell_h // 2

    x = start
    for i, tid in enumerate(ids):
        col, r, _ = _STYLES.get(tid, ("#808080", 8, "?"))
        draw.ellipse([x, mid_y - r, x + r * 2, mid_y + r], fill=col)
        x += r * 2 + gap
