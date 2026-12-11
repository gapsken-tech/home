#!/usr/bin/env python3
"""Trace tools/src-art/wordmark.png (white GAPSKEN on transparent) into
src/assets/img/wordmark.svg as a single outlined path. Needs Pillow.

Usage: python3 tools/trace_wordmark.py   (then python3 tools/logo.py)
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "src-art" / "wordmark.png"
OUT = ROOT / "src" / "assets" / "img" / "wordmark.svg"
HEIGHT = 73.4   # output units, matches the previous wordmark so CSS sizes still fit
EPS = 0.75      # simplification tolerance, in source pixels


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    n = (dx * dx + dy * dy) ** .5 or 1
    i, dmax = 0, -1
    for k in range(1, len(pts) - 1):
        d = abs(dy * (pts[k][0] - x1) - dx * (pts[k][1] - y1)) / n
        if d > dmax:
            i, dmax = k, d
    if dmax > eps:
        return rdp(pts[:i + 1], eps)[:-1] + rdp(pts[i:], eps)
    return [pts[0], pts[-1]]


def trace(on, w, h, eps=EPS):
    """Outline the pixels where on(x, y) is true; returns simplified closed loops."""
    edges = {}
    for y in range(h):
        for x in range(w):
            if not on(x, y):
                continue
            # Clockwise (screen coords) around each filled pixel, emitted only on borders.
            if not on(x, y - 1): edges.setdefault((x, y), []).append((x + 1, y))
            if not on(x + 1, y): edges.setdefault((x + 1, y), []).append((x + 1, y + 1))
            if not on(x, y + 1): edges.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if not on(x - 1, y): edges.setdefault((x, y + 1), []).append((x, y))
    loops = []
    while edges:
        start = next(iter(edges))
        loop, cur = [start], start
        while True:
            nxt = edges[cur].pop()
            if not edges[cur]:
                del edges[cur]
            if nxt == start:
                break
            loop.append(nxt)
            cur = nxt
        if len(loop) >= 8:
            # Split the closed loop at its far point so RDP has two open halves.
            far = max(range(len(loop)), key=lambda k: (loop[k][0] - loop[0][0]) ** 2 + (loop[k][1] - loop[0][1]) ** 2)
            loops.append(rdp(loop[:far + 1], eps)[:-1] + rdp(loop[far:] + [loop[0]], eps)[:-1])
    return loops


def main():
    im = Image.open(SRC).convert("RGBA").getchannel("A")
    im = im.crop(im.getbbox())
    w, h = im.size
    px = im.load()
    loops = trace(lambda x, y: 0 <= x < w and 0 <= y < h and px[x, y] >= 128, w, h)
    s = HEIGHT / h
    d = []
    for pts in loops:
        d.append("M" + "L".join(f"{x * s:.2f} {y * s:.2f}" for x, y in pts) + "Z")
    OUT.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w * s:.1f} {HEIGHT:.1f}" role="img" aria-label="Gapsken">\n'
        f'  <path fill="#F4F4F8" d="{"".join(d)}"/>\n</svg>\n')
    print(f"Wrote {OUT} ({len(loops)} contours)")


if __name__ == "__main__":
    main()
