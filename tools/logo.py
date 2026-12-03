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
TILE = "#0B0C12"                              # favicon / app-tile background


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
    s = []
    k1, k3 = CENTER - STROKE, CENTER + STROKE
    fx1 = LEFT + PILLAR_L
    fx2 = CENTER
    fx3 = RIGHT - PILLAR_R
    fy1 = PILLAR1_FRONT_Y
    fy2 = fy1 - PILLAR_STEP
    fy3 = fy2 - PILLAR_STEP
    r1 = fx1 + PILLAR_R

    # The G: left wall and pillar 1, bottom chevron, right wall, crossbar.
    counter_low = COUNTER_BOTTOM + STROKE * T
    s.append([
        (RIGHT, BODY_TOP), (RIGHT, BOTTOM_WALL), (CENTER, BOTTOM_WALL + (RIGHT - CENTER) * T),
        (LEFT, BOTTOM_WALL), (LEFT, fy1 - PILLAR_L * T), (fx1, fy1), (r1, fy1 - PILLAR_R * T),
        (r1, PILLAR1_RIGHT_BOTTOM), (k1, PILLAR1_RIGHT_BOTTOM + (r1 - k1) * T),
        (k1, COUNTER_BOTTOM), (CENTER, counter_low), (k3, counter_low - STROKE * T),
        (k3, CROSSBAR_TOP), (CENTER, CROSSBAR_TOP + STROKE * T), (CENTER, body_top(CENTER)),
    ])

    # Pillars 2 and 3 stand behind their left neighbour: the right face stops a band above the
    # G block, and a white gap separates it from the neighbour's right face.
    s.append(pillar(fx2, fy2, x_cut=r1 + GAP))
    s.append(pillar(fx3, fy3, x_cut=fx2 + PILLAR_R + GAP))

    # Inner top faces: a smaller diamond set back on each pillar, leaving a white rim at the front.
    for fx, fy in ((fx1, fy1), (fx2, fy2), (fx3, fy3)):
        cx, cy = fx, fy - TOP_INSET_Y
        h = TOP_HALF * T
        s.append([(cx - TOP_HALF, cy), (cx, cy - h), (cx + TOP_HALF, cy), (cx, cy + h)])
    return s


def mark_parts(pad=4, ink=INK_ON_DARK):
    """Return (width, height, inner_svg) for the mark, filled with one flat colour."""
    polys = shapes()
    xs = [x for p in polys for x, _ in p]
    ys = [y for p in polys for _, y in p]
    minx, miny = min(xs) - pad, min(ys) - pad
    w, h = max(xs) - minx + pad, max(ys) - miny + pad
    d = "".join("M" + "L".join(f"{x - minx:.2f} {y - miny:.2f}" for x, y in p) + "Z" for p in polys)
    return w, h, f'<path fill="{ink}" d="{d}"/>'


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
    print("Wrote mark, lockups and favicon to", IMG)


if __name__ == "__main__":
    main()
