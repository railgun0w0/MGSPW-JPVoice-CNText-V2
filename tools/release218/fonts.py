"""Choose glyphs from final Chinese text and render both selectors from a single face."""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path
from string import digits

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from .raster import (
    BIG,
    SMALL,
    SPEC,
    draw,
    ensure,
    is_han,
    pack_main,
    rendered_text,
    template,
    write_xpr,
)


def character_sets(folder: Path) -> dict[str, set[int]]:
    scopes = json.loads((folder / "scopes.json").read_text(encoding="utf-8"))
    small_ids = set().union(*scopes.values())
    results = set(scopes["result"])
    main, small = set(), set()
    for path in sorted(folder.rglob("*.csv")):
        with path.open("r", encoding="utf-8-sig", newline="") as rows:
            for row in csv.DictReader(rows):
                text = row["cn_text"]
                chars = rendered_text(text)
                main.update(chars)
                if row["object_id"] in small_ids:
                    small.update(chars)
                    # Weapon XP and level use integer substitutions.
                    if row["object_id"] in results and re.search(r"\$[12]", text):
                        small.update(digits)
    return {BIG: set(map(ord, main)), SMALL: set(map(ord, small))}


def shelves(dims, n, capacity):
    cells = sorted(dims, key=lambda v: (-v[1], v[0]))
    spans = [0] * n
    bins = [[] for _ in spans]
    for a, w in cells:
        idx = min(range(n), key=spans.__getitem__)
        spans[idx] += w
        bins[idx].append((a, w))
    while max(spans) > capacity:
        best = None
        for i in range(n):
            for j in range(n):
                diff = spans[i] - spans[j]
                if diff < 2:
                    continue
                for a in bins[i]:
                    for b in bins[j] + [(None, 0)]:
                        delta = a[1] - b[1]
                        gain = delta * (diff - delta)
                        if gain > 0 and (best is None or gain > best[0]):
                            best = (gain, delta, i, j, a, b)
        if not best:
            break
        _, delta, i, j, a, b = best
        spans[i] -= delta
        spans[j] += delta
        bins[i].remove(a)
        bins[j].append(a)
        if b[1]:
            bins[j].remove(b)
            bins[i].append(b)
    return spans, bins


def pack_small(glyphs):
    """Pack full cells first. Use narrower vertical strips of full-size Han
    only if needed. Remove transparent bottom rows only, preserving each
    glyph's top, left, width, ink, bearing, advance, and one-pixel gutter.
    No character names, manual exceptions or edition-specific coordinates.
    """
    w, h = SPEC[SMALL][2:4]
    bycp = {g.codepoint: g for g in glyphs}
    height = max(g.height for g in glyphs)
    rows = (h - 1) // (height + 1)
    han = [g for g in glyphs if is_han(g.codepoint)]
    width = Counter(g.width for g in han).most_common(1)[0][0]

    def ink_height(g):
        return (len(g.bitmap.rstrip(b"\0")) + g.width - 1) // g.width

    candidates = sorted(
        [g for g in han if g.width == width], key=lambda g: (ink_height(g), g.codepoint)
    )
    cell = max(ink_height(g) for g in candidates) + 2
    slots = (h - 1) // (cell + 1)
    ensure(slots > rows, "stock geometry")
    chosen = None
    dims = {k: g.width + 1 for k, g in bycp.items()}
    for columns in range(1 + len(candidates) // slots):
        strip = candidates[: columns * slots]
        taken = {g.codepoint for g in strip}
        cap = w - 1 - columns * (width + 1)
        pending = [(k, d) for k, d in dims.items() if k not in taken]
        if sum(d for k, d in pending) > cap * rows:
            continue
        spans, bins = shelves(pending, rows, cap)
        if max(spans) <= cap:
            chosen = (cap, bins, strip, columns)
            break
    ensure(chosen, "current scene glyphs exceed stock atlas")
    cap, bins, strip, _ = chosen
    cells = {}
    atlas = bytearray(w * h)

    def put(g, x, y, hh):
        cut = hh * g.width
        ensure(
            g.codepoint not in cells
            and 0 < hh <= g.height
            and 1 <= x
            and 1 <= y
            and x + g.width < w
            and y + hh < h,
            (g.codepoint, x, y, hh),
        )
        ensure(not any(g.bitmap[cut:]), ("nonempty bottom scanline", g.codepoint))
        for i in range(hh):
            pos = (y + i) * w + x
            atlas[pos : pos + g.width] = g.bitmap[i * g.width : (i + 1) * g.width]
        cells[g.codepoint] = replace(
            g, atlas_x=x, atlas_y=y, bitmap=g.bitmap[:cut], height=hh
        )

    for i, bucket in enumerate(bins):
        x = 1
        for k, span in bucket:
            put(bycp[k], x, 1 + i * (height + 1), bycp[k].height)
            x += span
    for i, g in enumerate(strip):
        put(g, 1 + cap + (i // slots) * (width + 1), 1 + (i % slots) * (cell + 1), cell)
    final = [cells[g.codepoint] for g in glyphs]
    return final, bytes(atlas)


def build_fonts(inputs: Path, dest: Path, edition: str) -> None:
    out = dest / "fonts"
    out.mkdir(exist_ok=True)
    font = inputs / "font.otf"
    for name, needed in character_sets(inputs / edition).items():
        base = template(inputs / "mgspw/FONT" / name)
        # Preserve the game's non-Han indices and selector geometry. Every visible glyph is new.
        reserved = {cp for cp in base.font_data.mapped() if not is_han(cp)}
        sequence = [0] + sorted(reserved) + sorted(needed - reserved)
        glyphs = [draw(font, name, cp) for cp in sequence]
        if name == BIG:
            _, _, width, height, pad = SPEC[name]
            placed, atlas = pack_main(glyphs, pad, width, height)
        else:
            placed, atlas = pack_small(glyphs)
        write_xpr(base, placed, atlas, out / name)
        print(edition, name, len(placed), "records", flush=True)
