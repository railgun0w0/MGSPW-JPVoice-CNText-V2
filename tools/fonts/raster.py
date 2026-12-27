"""Text tokenization, glyph rasterization, and XPR font layout."""
from __future__ import annotations

import re
import struct
import unicodedata
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Sequence

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from settings import FONT
from core.pc_crypto import filename_seed, outer_transform
from core.xpr_font import (
    FONT_CHARMAP_OFFSET,
    FontData,
    GlyphRecord,
    XprFont,
    align_up,
    glyph_bytes,
)

ANGLE_RE = re.compile(r"<[^<>]*>")
DOLLAR_RE = re.compile(r"\$[A-Za-z0-9_]+")
PRINTF_RE = re.compile(r"%(?:\d+\$)?[-+#0-9.*hlLzjt]*[diuoxXfFeEgGaAcspn]")
ESCAPED_LAYOUT_RE = re.compile(r"\\(?:r|n|t)")
CONTROL_ANGLE_RE = re.compile(r"^<[A-Za-z_-]+(?:=|>)")
ANGLE_WRAPPED_PLACEHOLDER_RE = re.compile(r"^<\$[A-Za-z0-9_]+>$")
LAYOUT_SPACES = {" ", "\u00A0", "\u3000"}

FAMILY = FONT["family"]
BIG = FONT["main"]["file"]
SMALL = FONT["small"]["file"]
SPEC = {
    cfg["file"]: tuple(
        cfg[k] for k in ("size", "cell_height", "width", "height", "padding")
    )
    for cfg in (FONT["main"], FONT["small"])
}


def ensure(condition, detail):
    if not condition:
        raise ValueError(detail)


@dataclass(frozen=True)
class Glyph:
    codepoint: int
    bitmap: bytes
    width: int
    height: int
    bearing: int
    advance: int
    atlas_x: int = 0
    atlas_y: int = 0


def rendered_text(text: str) -> str:
    """Return display-relevant characters and remove runtime syntax.

    Ruby base and reading payloads are retained because both can be rendered.
    The token delimiters are discarded.  Human-readable
    angle-bracket titles are retained, matching the production compilers.
    """

    def replace_angle(match: re.Match[str]) -> str:
        token = match.group(0)
        if token.startswith("<R="):
            payload = token[3:-1]
            if "," not in payload:
                raise ValueError(f"malformed Ruby token: {token!r}")
            base, reading = payload.split(",", 1)
            return base + reading
        if ANGLE_WRAPPED_PLACEHOLDER_RE.fullmatch(token):
            return ""
        if token.startswith("<I=") or token.startswith("<C=") or token == "<->":
            return ""
        if CONTROL_ANGLE_RE.match(token):
            return ""
        return token

    value = ANGLE_RE.sub(replace_angle, text or "")
    value = DOLLAR_RE.sub("", value)
    value = PRINTF_RE.sub("", value)
    value = ESCAPED_LAYOUT_RE.sub("", value)
    output: list[str] = []
    for character in value:
        category = unicodedata.category(character)
        if character in "\r\n\t" or category.startswith("C"):
            continue
        if character.isspace() and character not in LAYOUT_SPACES:
            continue
        output.append(character)
    return "".join(output)


def is_han(codepoint: int) -> bool:
    return any(
        start <= codepoint <= end
        for start, end in (
            (0x3400, 0x4DBF),
            (0x4E00, 0x9FFF),
            (0xF900, 0xFAFF),
            (0x20000, 0x2EBEF),
            (0x2F800, 0x2FA1F),
            (0x30000, 0x323AF),
        )
    )


@lru_cache(None)
def face(font, size):
    f = ImageFont.truetype(str(font), size, index=0)
    ensure(" ".join(f.getname()) == FAMILY, "SC typeface")
    return f


@lru_cache(None)
def metrics(font):
    # Read the typeface's own proportional CJK punctuation metrics. The
    # engine stores position and advance explicitly and cannot apply GPOS.
    tt = TTFont(str(font), fontNumber=0)
    cmap = tt.getBestCmap()
    gp = tt["GPOS"].table
    ids = {
        i
        for f in gp.FeatureList.FeatureRecord
        if f.FeatureTag == "palt"
        for i in f.Feature.LookupListIndex
    }
    alt = {}
    for i in sorted(ids):
        lookup = gp.LookupList.Lookup[i]
        ensure(lookup.LookupType == 1, "palt must be single positioning")
        for sub in lookup.SubTable:
            for j, g in enumerate(sub.Coverage.glyphs):
                val = sub.Value[j] if sub.Format == 2 else sub.Value
                alt.setdefault(
                    g, (getattr(val, "XPlacement", 0), getattr(val, "XAdvance", 0))
                )
    units = tt["head"].unitsPerEm
    tt.close()
    positions = {
        cp: alt[g]
        for cp, g in cmap.items()
        if g in alt
        and (
            unicodedata.category(chr(cp)) in ("Ps", "Pe", "Pi", "Pf")
            or chr(cp) in "。！？、，：；·・"
        )
    }
    return set(cmap), units, positions


def layout(font, cp, size, natural):
    _, units, pos = metrics(font)
    if cp not in pos:
        return 0, natural
    dx, da = pos[cp]
    # Keep an extra quarter-em after clause/sentence separators, where the
    # font's narrow alternate would touch the following ideograph too closely.
    trailing = size / 4 if chr(cp) in "，。、；" else 0
    return round(dx * size / units), round(natural + da * size / units + trailing)


def draw(font: Path, name: str, cp: int) -> Glyph:
    size, height = SPEC[name][:2]
    cmap, _, _ = metrics(font)
    # Slot zero is the game's centered missing-character dot. Use the same
    # typeface as ordinary text without exposing a new mapped codepoint.
    ch = chr(cp) if cp else "·"
    drawcp = ord(ch)
    if ch.isspace():
        ensure(ch in (" ", "\u3000", "\t"), "blank slot")
        adv = 0 if ch == "\t" else round(face(font, size).getlength(ch))
        return Glyph(cp, bytes(height), 1, height, 0, adv)
    ensure(drawcp in cmap, ("SC cmap", hex(cp)))
    ft = face(font, size)
    left, top, right, bottom = ft.getbbox(ch, anchor="ls")
    ensure(0 <= top + size and bottom + size <= height, ("clipped glyph", hex(cp)))
    width = max(1, right - left)
    image = Image.new("L", (width, height), 0)
    ImageDraw.Draw(image).text((-left, size), ch, font=ft, fill=255, anchor="ls")
    bitmap = image.tobytes()
    dx, adv = layout(font, drawcp, size, round(ft.getlength(ch)))
    bearing = left + dx
    if not is_han(cp):
        x0 = next(x for x in range(width) if any(bitmap[x::width]))
        x1 = next(x for x in reversed(range(width)) if any(bitmap[x::width])) + 1
        bitmap = b"".join(
            bitmap[y * width + x0 : y * width + x1] for y in range(height)
        )
        width, bearing = x1 - x0, bearing + x0
        # A game glyph is positioned without a shaping engine. Respect both
        # bearings while leaving one clear pixel on either side of visible
        # non-Han text. Keep the natural advance whenever the ink allows it.
        adv = max(adv, width + 2)
        bearing = min(max(1, bearing), adv - width - 1)
    ensure(adv > 0 and any(bitmap), ("empty glyph", cp))
    return Glyph(cp, bitmap, width, height, bearing, adv)


def build_charmap(
    base: XprFont, glyphs: Sequence[Glyph], records: Sequence[GlyphRecord]
) -> bytes:
    last_code = max(
        base.font_data.last_code,
        *(glyph.codepoint for glyph in glyphs if glyph.codepoint),
    )
    charmap = [0] * (last_code + 1)
    for glyph_index, glyph in enumerate(glyphs):
        if glyph.codepoint and charmap[glyph.codepoint]:
            raise ValueError(
                f"duplicate final charmap codepoint U+{glyph.codepoint:04X}"
            )
        if glyph.codepoint:
            charmap[glyph.codepoint] = glyph_index
    if len(records) != len(glyphs) or len(records) > 0xFFFF:
        raise ValueError("invalid final GlyphRecord count")
    payload = bytearray(base.font_data.payload[:FONT_CHARMAP_OFFSET])
    struct.pack_into(">H", payload, 0x14, last_code)
    payload.extend(struct.pack(f">{len(charmap)}H", *charmap))
    payload.extend(b"\0" * (align_up(len(payload), 8) - len(payload)))
    payload.extend(struct.pack(">H", len(records)))
    payload.extend(glyph_bytes(records))
    payload.extend(base.font_data.suffix)
    FontData.parse(bytes(payload))
    return bytes(payload)


def texture_header(template: bytes, width: int, height: int, pitch: int) -> bytes:
    if len(template) < 0x34 or pitch % 32:
        raise ValueError("invalid TX2D geometry")
    header = bytearray(template)
    fetch0, fetch1, fetch2 = struct.unpack_from(">3I", header, 0x1C)
    fetch0 = (fetch0 & ((1 << 22) - 1)) | ((pitch // 32) << 22)
    fetch0 &= 0x7FFFFFFF
    fetch1 = (fetch1 & ~0xFF) | 2
    fetch2 = (
        (fetch2 & ~((0x1FFF) | (0x1FFF << 13)))
        | ((width - 1) & 0x1FFF)
        | (((height - 1) & 0x1FFF) << 13)
    )
    struct.pack_into(">3I", header, 0x1C, fetch0, fetch1, fetch2)
    return bytes(header)


def pack_main(
    glyphs: Sequence[Glyph], padding: int, width: int, height: int
) -> tuple[list[Glyph], bytes]:
    if padding < 0:
        raise ValueError("padding must be non-negative")
    atlas = bytearray(width * height)
    placed: list[Glyph] = []
    cursor_x = padding
    cursor_y = padding
    row_height = 0
    for glyph in glyphs:
        if glyph.width + padding * 2 > width or glyph.height + padding * 2 > height:
            raise ValueError(f"glyph U+{glyph.codepoint:04X} cannot fit atlas geometry")
        if cursor_x + glyph.width + padding > width:
            cursor_y += row_height + padding
            cursor_x = padding
            row_height = 0
        if cursor_y + glyph.height + padding > height:
            raise ValueError(f"atlas overflow at U+{glyph.codepoint:04X}")
        placed_glyph = replace(glyph, atlas_x=cursor_x, atlas_y=cursor_y)
        placed.append(placed_glyph)
        for row in range(glyph.height):
            source_start = row * glyph.width
            target_start = (cursor_y + row) * width + cursor_x
            atlas[target_start : target_start + glyph.width] = glyph.bitmap[
                source_start : source_start + glyph.width
            ]
        cursor_x += glyph.width + padding
        row_height = max(row_height, glyph.height)
    return placed, bytes(atlas)


def template(path: Path) -> XprFont:
    return XprFont(outer_transform(path.read_bytes(), filename_seed(path.name)))


def write_xpr(base: XprFont, glyphs: list[Glyph], atlas: bytes, path: Path) -> None:
    _, _, width, height, _ = SPEC[path.name]
    records = [
        GlyphRecord(
            g.atlas_x,
            g.atlas_y,
            g.atlas_x + g.width,
            g.atlas_y + g.height,
            g.bearing & 0xFFFF,
            g.width,
            g.advance,
            0,
        )
        for g in glyphs
    ]
    user = build_charmap(base, glyphs, records)
    header = texture_header(base.tx2d.payload, width, height, width)
    plain = base.rebuild(
        {("USER", "FontData"): user, ("TX2D", "FontTexture"): header},
        texture_texels=atlas,
    )
    path.write_bytes(outer_transform(plain, filename_seed(path.name)))
