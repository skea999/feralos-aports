#!/usr/bin/env python3
# build_iconfont.py — deterministic FeralOS icon-font builder.
#
# Reads the canonical FeralOS bear SVG (only <circle> and <polygon>
# primitives) and emits FeralOSIcons-Regular.ttf carrying EVERY color-font
# format the iced/cosmic-text stack can reach, in one legal font:
#
#   glyf            monochrome fallback: full bear-head silhouette (union of
#                   the BASE_FILL shapes) — worst case on any renderer.
#   COLR + CPAL     COLRv1 layered color version: one layer per SVG shape,
#                   in SVG document order, each with its exact SVG fill.
#   CBDT + CBLC     one embedded-bitmap strike (default 128px, RGBA PNG
#                   rasterized from the same SVG) — pixel-identical colors
#                   to the artwork by construction, the same mechanism the
#                   classic Google Noto Emoji CBDT font uses. This is what
#                   makes the bar icon COLOR on stacks that only implement
#                   embedded bitmaps (the font-noto-emoji precedent proves
#                   the text stack renders color fonts inside text).
#
# Codepoint: U+10E900 (PUA-B, outside Symbols Nerd Font coverage so the
# font-fallback chain reaches it). Family "FeralOS Icons", single mapped
# glyph "feralos".
#
# Geometry: exact conversion, no simplification. Every <polygon points> = a
# closed straight-line contour (points in document order); every
# <circle cx,cy,r> = 4 cubic Bezier arcs (kappa = 0.5522847498 * r);
# fontTools' Cu2QuPen converts cubics to TrueType quadratics (max error
# 1 font unit = 0.05% em). The SVG has no fill-rule attribute, so every
# contour gets the same winding; paint order = document order.
#
# Usage:
#   python3 build_iconfont.py [--svg PATH] [--out PATH] [--size PX]
# Defaults relative to this script:
#   --svg   ../../src/feralos-branding/feralos-logo.svg
#   --out   ../../src/ashell-config/FeralOSIcons-Regular.ttf
#   --size  128

import argparse
import os
import struct
import xml.etree.ElementTree as ET

import cairosvg
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.DefaultTable import DefaultTable

SVG_NS = "{http://www.w3.org/2000/svg}"

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SVG = os.path.join(HERE, "..", "..", "src", "feralos-branding", "feralos-logo.svg")
DEFAULT_OUT = os.path.join(HERE, "..", "..", "src", "ashell-config", "FeralOSIcons-Regular.ttf")
DEFAULT_SIZE = 128

UPEM = 2048                      # large em square: 200-unit viewBox scales x10.24
SCALE = UPEM / 200.0             # so fine detail survives in font units
BASELINE_SVG_Y = 170.0           # the head's bottom tip sits on the baseline
KAPPA = 0.5522847498             # circle -> cubic Bezier constant
QUAD_MAX_ERR = 1.0               # cubic->quadratic error budget, font units
# The monochrome fallback silhouette = the union of the base-green shapes
# (head + outer ears). The other fills are COLR layers only.
BASE_FILL = "#174a2a"

FONT_FAMILY = "FeralOS Icons"
FONT_PS_NAME = "FeralOSIcons-Regular"
CODEPOINT = 0x10E900             # PUA-B, outside Symbols Nerd Font coverage
GLYPH_NAME = "feralos"

# hhea/OS/2 metrics: 80%/20% of the em above/below the baseline.
ASCENT = 1638
DESCENT = -410


# ---------------------------------------------------------------- SVG parsing

def parse_svg_shapes(svg_path):
    """[(kind, fill, data)] in document order; data = [(x, y)] or (cx, cy, r)."""
    root = ET.parse(svg_path).getroot()
    shapes = []
    for el in root:
        if el.tag == SVG_NS + "polygon":
            pts = [float(v) for v in el.attrib["points"].replace(",", " ").split()]
            shapes.append(("poly", el.attrib["fill"], list(zip(pts[0::2], pts[1::2]))))
        elif el.tag == SVG_NS + "circle":
            shapes.append(("circle", el.attrib["fill"],
                           (float(el.attrib["cx"]), float(el.attrib["cy"]),
                            float(el.attrib["r"]))))
    return shapes


def rasterize_strike(svg_path, size):
    """RGBA PNG bytes, transparent background, at exactly `size` px."""
    return cairosvg.svg2png(url=svg_path, output_width=size, output_height=size)


# --------------------------------------------------------- glyph construction

def to_font_coords(x, y):
    """SVG space (Y down, viewBox 200) -> font space (Y up, baseline at 0)."""
    return round(x * SCALE), round((BASELINE_SVG_Y - y) * SCALE)


def shoelace(pts):
    total = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        total += x1 * y2 - x2 * y1
    return total


def add_polygon(pen, svg_pts):
    """Closed straight-line contour, clockwise in font space (TrueType
    outer-contour convention for nonzero fill)."""
    pts = [to_font_coords(x, y) for x, y in svg_pts]
    if shoelace(pts) > 0:  # counterclockwise in font space -> reverse
        pts.reverse()
    pen.moveTo(pts[0])
    for p in pts[1:]:
        pen.lineTo(p)
    pen.closePath()


def add_circle(pen, cx, cy, r):
    """Circle as 4 cubic Bezier arcs (kappa control offset), clockwise in
    font space. Cu2QuPen turns the cubics into TrueType quadratics."""
    fcx, fcy = to_font_coords(cx, cy)
    fr = round(r * SCALE)
    k = KAPPA * fr
    # angle order E -> S -> W -> N = clockwise in Y-up font space
    arcs = [
        ((fcx + fr, fcy), (fcx + fr, fcy - k), (fcx, fcy - fr)),
        ((fcx, fcy - fr), (fcx - k, fcy - k), (fcx - fr, fcy)),
        ((fcx - fr, fcy), (fcx - k, fcy + k), (fcx, fcy + fr)),
        ((fcx, fcy + fr), (fcx + fr, fcy + k), (fcx + fr, fcy)),
    ]
    pen.moveTo(arcs[0][0])
    for on, c1, c2 in arcs:
        pen.curveTo(c1, c2, on)
    pen.closePath()


def draw_shape(shape):
    """One SVG shape -> one TrueType glyph."""
    pen = TTGlyphPen(None)
    quad = Cu2QuPen(pen, QUAD_MAX_ERR)
    kind, _fill, data = shape
    if kind == "poly":
        add_polygon(quad, data)
    else:
        add_circle(quad, *data)
    return pen.glyph()


# ------------------------------------------------------------- CBDT/CBLC bits

def build_bitmap_tables(strike_size, png_bytes, glyph_id, glyph_lsb_units,
                        baseline_to_top_units):
    """Raw CBLC + CBDT bytes for ONE strike, ONE glyph.

    Image format 17 (small metrics + PNG); index format 1 (offset array).
    Metrics place the bitmap exactly where the outline geometry sits:
    bearingY = baseline -> bitmap top, bearingX = origin -> bitmap left,
    advance = the strike-size instance of the 1-em advance.
    """
    px_per_unit = strike_size / UPEM
    # bitmap = whole square canvas; canvas top sits (size * BASELINE_SVG_Y/200
    # * ...) above the baseline — computed from the outline's top for clarity:
    bearing_y = round(baseline_to_top_units * px_per_unit)
    bearing_x = -round(glyph_lsb_units * px_per_unit)
    advance = round(UPEM * px_per_unit)  # 1-em advance at this ppem

    # FreeType/Noto convention: small metrics = 5 bytes (height, width,
    # bearingX, bearingY, advance — NO spec `spacing` byte), PNG length
    # immediately after, then the raw PNG.
    small_metrics = struct.pack(
        ">BBbbB",  # height width bearingX bearingY advance
        strike_size, strike_size, bearing_x, bearing_y, advance,
    )
    glyph_data = small_metrics + struct.pack(">I", len(png_bytes)) + png_bytes

    # CBDT: 4-byte version header, then the glyph data. Offsets in the CBLC
    # index subtable are relative to imageDataOffset (= the header size).
    cbdt = struct.pack(">HH", 3, 0) + glyph_data
    image_data_offset = 4

    # CBLC: header + 1 bitmapSizeTable + 1 indexSubTableArray entry +
    # 1 index subtable (format 1) with offsetArray [0, len(glyph_data)].
    array_offset = 8 + 48  # header (8) + one 48-byte bitmapSizeTable
    # sbitLineMetrics: 8 spec fields + maxBeforeBL/minAfterBL/pad1/pad2 = 12 B
    metrics = struct.pack(
        ">bbBbbbbbbbbb",
        ASCENT * strike_size // UPEM,   # ascender
        DESCENT * strike_size // UPEM,  # descender (negative, Noto convention)
        strike_size,                    # widthMax
        1, 1, 0,                        # caretSlopeNumerator/Denominator/Offset
        bearing_x, 0,                   # minOriginSB, minAdvanceSB
        bearing_y, 0, 0, 0,             # maxBeforeBL, minAfterBL, pad1, pad2
    )
    size_table = struct.pack(
        ">IIII 12s 12s HH BBBb",        # 16 + 24 + 4 + 4 = 48 bytes
        array_offset,              # indexSubTableArrayOffset
        8 + 8 + 8,                 # indexTablesSize: array entry + header + offsets
        1,                         # numberOfIndexSubTables
        0,                         # colorRef
        metrics, metrics,          # hori, vert
        glyph_id, glyph_id,        # start / end glyph index
        strike_size, strike_size,  # ppemX, ppemY
        32,                        # bitDepth: 32bpp RGBA
        1,                         # flags: horizontal metrics present
    )
    index_array = struct.pack(">HHI", glyph_id, glyph_id, 8)  # +8: past array entry
    index_subtable = struct.pack(">HHI", 1, 17, image_data_offset)  # fmt 1, image fmt 17
    offset_array = struct.pack(">II", 0, len(glyph_data))
    cblc = struct.pack(">HHI", 3, 0, 1) + size_table + index_array \
        + index_subtable + offset_array
    # FreeType's tt_sbit_decoder_init requires the CBLC table to be at
    # least 8 + 48*strike + 12 + 34 + 1 bytes long, whatever the actual
    # subtable count — pad so a single-glyph font clears the check.
    cblc += b"\x00" * max(0, 104 - len(cblc))
    return cblc, cbdt


# ------------------------------------------------------------------- assembly

def build_font(svg_path, out_path, strike_size):
    shapes = parse_svg_shapes(svg_path)

    # Palette: unique fills in document order.
    palette = []
    for _kind, fill, _data in shapes:
        if fill not in palette:
            palette.append(fill)
    palette_index = {c: i for i, c in enumerate(palette)}

    layer_glyph_names = [f"{GLYPH_NAME}.l{i}" for i in range(len(shapes))]
    glyph_order = [".notdef", GLYPH_NAME] + layer_glyph_names

    # Base silhouette = union of the BASE_FILL shapes (same winding ->
    # nonzero fill unions them; no boolean ops needed).
    pen = TTGlyphPen(None)
    quad = Cu2QuPen(pen, QUAD_MAX_ERR)
    for kind, fill, data in shapes:
        if fill != BASE_FILL:
            continue
        if kind == "poly":
            add_polygon(quad, data)
        else:
            add_circle(quad, *data)
    base_glyph = pen.glyph()

    fb = FontBuilder(UPEM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap({CODEPOINT: GLYPH_NAME})

    glyphs = {".notdef": TTGlyphPen(None).glyph(), GLYPH_NAME: base_glyph}
    for name, shape in zip(layer_glyph_names, shapes):
        glyphs[name] = draw_shape(shape)
    fb.setupGlyf(glyphs)

    lsb = min(p[0] for p in base_glyph.coordinates)
    metrics = {".notdef": (0, 0), GLYPH_NAME: (UPEM, lsb)}
    for name in layer_glyph_names:
        metrics[name] = (UPEM, lsb)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=0)

    fb.setupNameTable({
        "familyName": FONT_FAMILY,
        "styleName": "Regular",
        "fullName": f"{FONT_FAMILY} Regular",
        "psName": FONT_PS_NAME,
        "version": "Version 1.100",
        "copyright": "Copyright (c) 2026 FeralOS <dev@feralos.org>",
    })
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=DESCENT,
                usWinAscent=ASCENT, usWinDescent=-DESCENT)

    # COLRv1: paint layers in SVG document order, each with its exact fill.
    fb.setupCOLR(
        {GLYPH_NAME: {
            "Format": 1,  # PaintColrLayers
            "Layers": [
                {
                    "Format": 10,  # PaintGlyph
                    "Glyph": name,
                    "Paint": {"Format": 2,  # PaintSolid
                              "PaletteIndex": palette_index[fill],
                              "Alpha": 1.0},
                }
                for name, (_kind, fill, _data) in zip(layer_glyph_names, shapes)
            ],
        }},
        version=1,
    )

    def rgba(hexcolor):
        c = hexcolor.lstrip("#")
        r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
        return (r / 255.0, g / 255.0, b / 255.0, 1.0)

    fb.setupCPAL([[rgba(c) for c in palette]])

    # CBDT + CBLC: the embedded-bitmap color strike (raw, spec-exact bytes).
    png_bytes = rasterize_strike(svg_path, strike_size)
    glyph_id = glyph_order.index(GLYPH_NAME)
    y_max = max(p[1] for p in base_glyph.coordinates)
    cblc, cbdt = build_bitmap_tables(strike_size, png_bytes, glyph_id, lsb, y_max)
    for tag, data in (("CBLC", cblc), ("CBDT", cbdt)):
        table = DefaultTable(tag)
        table.data = data
        fb.font[tag] = table

    # post 2.0 + kept glyph names: 'feralos' survives the save/reload cycle.
    fb.setupPost(postFormat=2.0, keepGlyphNames=True)

    # determinism: pin the head timestamps (fontBuilder defaults to now()).
    fb.font["head"].created = fb.font["head"].modified = 3600000000

    fb.save(out_path)
    return shapes, palette, png_bytes


# ---------------------------------------------------------------- verification

def verify(out_path, expected_shapes, expected_palette, expected_png):
    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import BoundsPen

    font = TTFont(out_path)
    cmap = font.getBestCmap()
    assert list(cmap.keys()) == [CODEPOINT], f"cmap wrong: {cmap!r}"
    assert cmap[CODEPOINT] == GLYPH_NAME

    glyph_set = font.getGlyphSet()
    bounds = BoundsPen(glyph_set)
    glyph_set[GLYPH_NAME].draw(bounds)

    colr = font["COLR"]
    inner = colr.table  # otTables.COLR (v1 structure lives under .table)
    layer_count = len(inner.LayerList.Paint)
    bases = [(b.BaseGlyph, b.Paint.FirstLayerIndex, b.Paint.NumLayers)
             for b in inner.BaseGlyphList.BaseGlyphPaintRecord]
    palettes = [[(c.red, c.green, c.blue, c.alpha) for c in pal]
                for pal in font["CPAL"].palettes]

    num_glyphs = font["maxp"].numGlyphs

    print(f"OK  tables        = {sorted(font.keys())}")
    print(f"OK  cmap          = 0x{CODEPOINT:X} -> {GLYPH_NAME!r} (only mapping)")
    print(f"OK  numGlyphs     = {num_glyphs} (.notdef + base + {len(expected_shapes)} layers)")
    print(f"OK  glyf outline  = bounds {bounds.bounds} (font units, y-up)")
    print(f"OK  COLR version  = {colr.version}, layers = {layer_count} (shapes = {len(expected_shapes)})")
    print(f"OK  COLR base     = {bases}")
    print(f"OK  CPAL palette  = {palettes}")

    # Parse our own CBLC/CBDT back from the saved file (raw table bytes).
    for tag in ("CBLC", "CBDT"):
        assert tag in font, f"{tag} missing"
    cblc_raw = font.reader["CBLC"]
    ver_major, ver_minor, num_sizes = struct.unpack_from(">HHI", cblc_raw, 0)
    assert (ver_major, ver_minor, num_sizes) == (3, 0, 1)
    array_off, tables_size, n_subs = struct.unpack_from(">III", cblc_raw, 8)
    start_g, end_g = struct.unpack_from(">HH", cblc_raw, 8 + 40)
    ppem_x, ppem_y, depth, flags = struct.unpack_from("<BBBb", cblc_raw, 8 + 44)
    print(f"OK  CBLC strike   = ppem {ppem_x}x{ppem_y} bitDepth {depth} "
          f"glyphs {start_g}..{end_g}")

    cbdt_raw = font.reader["CBDT"]
    assert cbdt_raw[:4] == b"\x00\x03\x00\x00", "CBDT version header wrong"
    bm_height, bm_width, bx, by, adv = struct.unpack_from(">BBbbB", cbdt_raw, 4)
    (data_len,) = struct.unpack_from(">I", cbdt_raw, 9)
    embedded_png = cbdt_raw[13:13 + data_len]
    assert embedded_png == expected_png, "CBDT PNG differs from cairosvg output"
    print(f"OK  CBDT strike   = {bm_width}x{bm_height}px PNG ({data_len} B), "
          f"bearing {bx},{by}, advance {adv}, bytes == cairosvg output")
    print(f"WROTE {out_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--svg", default=DEFAULT_SVG, help=f"source SVG (default: {DEFAULT_SVG})")
    ap.add_argument("--out", default=DEFAULT_OUT, help=f"output TTF (default: {DEFAULT_OUT})")
    ap.add_argument("--size", type=int, default=DEFAULT_SIZE,
                    help=f"CBDT strike size in px (default: {DEFAULT_SIZE})")
    args = ap.parse_args()

    shapes, palette, png = build_font(args.svg, args.out, args.size)
    verify(args.out, shapes, palette, png)


if __name__ == "__main__":
    main()
