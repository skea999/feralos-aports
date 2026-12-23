# iconfont — the FeralOS bar icon font toolchain

## Why this exists

ashell (0.12.1) renders custom-module icons as iced TEXT glyphs of an
installed font (`src/components/icons.rs` `DynamicIcon::to_text`) — there is
NO SVG/PNG file lookup for custom modules. A colored bar icon is therefore
only possible through a COLOR FONT, and the emoji precedent proves the text
stack renders color fonts inside text (the old rocket came from
`font-noto-emoji`, a color font).

`FeralOSIcons-Regular.ttf` carries the bear head at **U+10E900** (PUA-B,
outside Symbols Nerd Font coverage, so the cosmic-text font-fallback chain
reaches it), family **FeralOS Icons**, single mapped glyph `feralos`. It is
installed to `/usr/share/fonts/feralos/` by the `ashell-config` package.

## The dual-table strategy

The TTF carries ALL color formats in one legal font, so some stack always
wins:

| table      | content                                                        |
|------------|----------------------------------------------------------------|
| `glyf`     | monochrome silhouette (union of the `#174a2a` head+ears) — the fallback for renderers with no color support |
| `COLR+CPAL`| COLRv1: one layer per SVG shape, document order = paint order, exact SVG fills (`#174a2a #237742 #0e2917 #0b130d`) — the modern Noto approach |
| `CBDT+CBLC`| one embedded-bitmap strike (default 128px RGBA PNG rasterized from the same SVG) — pixel-identical colors by construction, the classic Google Noto Emoji approach |

Binary-layout facts the builder bakes in (verified against FreeType 2.13.2 +
the byte layout of the real `font-noto-emoji`):

- `CBDT` starts with a 4-byte version header (`00 03 00 00`); glyph data
  begins at offset 4 and the CBLC `imageDataOffset` = 4.
- CBDT format-17 small metrics are **5 bytes** in the FreeType/Noto
  convention (height, width, bearingX, bearingY, advance — no `spacing`
  byte); a 6-byte spec-style layout shifts the PNG length into garbage and
  the strike fails with `Invalid_File_Format`.
- A face carrying `CBLC`/`CBDT` is treated as **bitmap-only** by FreeType
  (`has_outline = FALSE`) — the `glyf`/COLR layers serve non-FreeType
  stacks; FreeType-family renderers always use the strike, which GPU text
  stacks scale to the requested size exactly like emoji bitmaps.

This mirrors exactly the two standard color-font formats Alpine ships and
text stacks are built for (`font-noto-emoji` is CBDT/CBLC; the COLRv1 Noto
builds are the modern counterpart). fontTools itself does NOT render COLRv1,
so the CBDT column in the preview is the exact-colors proof; the final proof
is the next harness screenshot.

## Geometry

Exact vector conversion, no simplification, no hand-tracing:

- every `<polygon points>` = one closed straight-line contour, points in
  document order;
- every `<circle cx,cy,r>` = 4 cubic Bezier arcs (`kappa = 0.5522847498 * r`),
  converted to TrueType quadratics by fontTools (`Cu2QuPen`, max error
  1 font unit = 0.05% of the 2048 em);
- all shapes kept (ears, head, muzzle, facets, eyes, nose) — the 2048 em
  square scales the 200-unit viewBox ~10x, so fine detail survives;
- the SVG has no `fill-rule` attribute, so every contour gets the same
  winding and paint order = document order.

## Rebuild

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build_iconfont.py            # defaults:
#   --svg  ../../src/feralos-branding/feralos-logo.svg
#   --out  ../../src/ashell-config/FeralOSIcons-Regular.ttf
#   --size 128
```

The build is deterministic (same SVG + same tool versions -> same TTF) and
self-verifies: cmap = {0x10E900: feralos}, COLR layer count = SVG shape
count, CPAL palette = the 4 SVG colors, CBDT strike bytes == cairosvg output,
glyf outline present. Any local venv is disposable and gitignored — the
tracked assets are this script, `requirements.txt`, and this README.

After a rebuild: update the `FeralOSIcons-Regular.ttf` sha512sum in
`src/ashell-config/APKBUILD` and bump `pkgrel`.
