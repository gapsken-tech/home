#!/usr/bin/env python3
"""Generate the Gapsken logo files in src/assets/img/.

The mark is an isometric shield-shaped "G" with three pillars on top that rise left to
right like a growth chart. Every edge is vertical or at 30 degrees. The wordmark is
Noto Serif Display SemiBold, outlined, and lives in src/assets/img/wordmark.svg.

Usage: python3 tools/logo.py
"""
import math
import re
from pathlib import Path

IMG = Path(__file__).resolve().parent.parent / "src" / "assets" / "img"
T = math.tan(math.pi / 6)  # rise per unit of horizontal run on a 30-degree edge

# Geometry, in the units of the reference drawing.
LEFT, RIGHT, CENTER = 82.3, 330.5, 206.4      # outer walls and the front edge
BOTTOM_WALL = 324.5                           # where the walls meet the bottom chevron
BODY_TOP = 159.3                              # top of the G's right block at the right wall
STROKE = 61.0                                 # half-width of the G's counter
COUNTER_BOTTOM, CROSSBAR_TOP = 291.9, 262.0
PILLAR_L, PILLAR_R = 46.0, 48.0               # pillar widths on the left and right faces
PILLAR_STEP = 61.2                            # each pillar rises this much over the previous one
PILLAR1_FRONT_Y = 206.0
GAP = 13.0                                    # white gap between neighbouring pillars
BAND = 24.0                                   # white band between the pillars and the G block
PILLAR1_RIGHT_BOTTOM = 225.8                  # where pillar 1's right face meets the counter
LEFT_FACE_DROP = 41.0                         # visible height of a rear pillar's left face
TOP_INSET_Y, TOP_HALF = 32.0, 29.0            # inner top-face diamond: offset and half-width

# Flat colours, no gradients: the G and GAPSKEN share one ink.
INK_ON_DARK = "#F5F7FA"                       # near-white, for dark backgrounds (the website)
INK_ON_LIGHT = "#15171C"                      # near-black, for light backgrounds
TILE = "#0B0C12"
MARK_INK = "#00B1D3"                         # the mark is cyan on every background                              # favicon / app-tile background


def body_top(x):
    """y of the G block's top edge, which rises to the right at 30 degrees."""
    return BODY_TOP + (RIGHT - x) * T


def pillar(fx, fy, x_cut):
    """A rear pillar whose front-top corner is (fx, fy)."""
    lx, rx = fx - PILLAR_L, fx + PILLAR_R
    left_top = fy - PILLAR_L * T
    left_bottom = left_top + LEFT_FACE_DROP
    rb = body_top(rx) - BAND
    return [
        (lx, left_top), (fx, fy), (rx, fy - PILLAR_R * T), (rx, rb),
        (x_cut, rb + (rx - x_cut) * T), (x_cut, left_bottom + (x_cut - lx) * T), (lx, left_bottom),
    ]


def shapes():
    """The new mark (traced from tools/src-art/mark.png): a slanted bar over a chevron "7"."""
    return [
        [(405, 3), (565, 3), (684, 212), (525, 212)],
        [(372, 298), (733, 298), (773, 368), (565, 735), (405, 735), (572, 437), (292, 437)],
    ]


def white_part():
    """The white "C" of the mark, traced from tools/src-art/mark.png."""
    from PIL import Image
    from trace_wordmark import trace
    im = Image.open(Path(__file__).parent / "src-art" / "mark.png").convert("RGBA")
    w, h = im.size
    px = im.load()
    def on(x, y):
        if not (0 <= x < w and 0 <= y < h):
            return False
        r, g, b, a = px[x, y]
        return a >= 128 and r > 160 and g > 160 and b > 160
    return trace(on, w, h)


def mark_parts(pad=4, ink=INK_ON_DARK):
    """Return (width, height, inner_svg) for the mark, filled with one flat colour."""
    polys = shapes()
    white = white_part()
    polys_all = polys + white
    xs = [x for p in polys_all for x, _ in p]
    ys = [y for p in polys_all for _, y in p]
    minx, miny = min(xs) - pad, min(ys) - pad
    w, h = max(xs) - minx + pad, max(ys) - miny + pad
    path = lambda ps: "".join("M" + "L".join(f"{x - minx:.2f} {y - miny:.2f}" for x, y in p) + "Z" for p in ps)
    return w, h, f'<path fill="{ink}" d="{path(white)}"/><path fill="{MARK_INK}" d="{path(polys)}"/>'


def svg(w, h, inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}" role="img" '
            f'aria-label="Gapsken">{inner}</svg>\n')


def main():
    mw, mh, mark = mark_parts()
    _, _, mark_light = mark_parts(ink=INK_ON_LIGHT)
    wm = (IMG / "wordmark.svg").read_text(encoding="utf-8")
    ww, wh = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', wm).groups())
    wd = re.search(r' d="([^"]+)"', wm).group(1)

    def word(ink, x, y, s):
        return f'<path transform="translate({x:.2f} {y:.2f}) scale({s:.4f})" fill="{ink}" d="{wd}"/>'

    def place_mark(x, y, s, light=False):
        return f'<g transform="translate({x:.2f} {y:.2f}) scale({s:.4f})">{mark_light if light else mark}</g>'

    (IMG / "mark.svg").write_text(svg(mw, mh, mark))

    # Horizontal lockup: mark 120 tall, wordmark cap height ~50, vertically centred.
    ms, ws = 120 / mh, 50 / wh
    gap = 26
    width = mw * ms + gap + ww * ws
    for name, ink in (("logo-on-dark", INK_ON_DARK), ("logo-on-light", INK_ON_LIGHT)):
        inner = place_mark(0, 0, ms, ink == INK_ON_LIGHT) + word(ink, mw * ms + gap, 60 - wh * ws / 2, ws)
        (IMG / f"{name}.svg").write_text(svg(width, 120, inner))

    # Stacked lockup: mark centred above the wordmark.
    ms, ws = 220 / mh, 360 / ww
    for name, ink in (("logo-stacked-on-dark", INK_ON_DARK), ("logo-stacked-on-light", INK_ON_LIGHT)):
        inner = place_mark((360 - mw * ms) / 2, 0, ms, ink == INK_ON_LIGHT) + word(ink, 0, 252, ws)
        (IMG / f"{name}.svg").write_text(svg(360, 252 + wh * ws, inner))

    # Favicon / app tile: the white mark on a near-black rounded square.
    s = 50 / mh
    inner = (f'<rect width="64" height="64" rx="14" fill="{TILE}"/>'
             + place_mark((64 - mw * s) / 2, (64 - mh * s) / 2, s))
    (IMG / "logo.svg").write_text(svg(64, 64, inner))
    # Raster favicons for browsers without SVG favicon support (Safari, iOS home screen).
    from PIL import Image, ImageDraw
    polys, white = shapes(), white_part()
    pts = [pt for p in polys + white for pt in p]
    minx, miny = min(x for x, _ in pts), min(y for _, y in pts)
    mw2, mh2 = max(x for x, _ in pts) - minx, max(y for _, y in pts) - miny
    for name, size, rounded in (("favicon-32.png", 32, True), ("favicon-192.png", 192, True),
                                ("apple-touch-icon.png", 180, False)):
        ss = 8 * size  # supersample, then downscale for smooth edges
        im = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        if rounded:
            dr.rounded_rectangle((0, 0, ss - 1, ss - 1), radius=ss * 14 // 64, fill=TILE)
        else:
            dr.rectangle((0, 0, ss, ss), fill=TILE)
        k = ss * 0.78 / max(mw2, mh2)
        ox, oy = (ss - mw2 * k) / 2, (ss - mh2 * k) / 2
        tf = lambda p: [(ox + (x - minx) * k, oy + (y - miny) * k) for x, y in p]
        for p in white:
            dr.polygon(tf(p), fill=INK_ON_DARK)
        for p in polys:
            dr.polygon(tf(p), fill=MARK_INK)
        im.resize((size, size), Image.LANCZOS).save(IMG / name)
    print("Wrote mark, lockups and favicon to", IMG)


if __name__ == "__main__":
    main()
