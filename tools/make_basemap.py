#!/usr/bin/env python3
"""Make assets/basemap.svg from the base map of jlma-atlas (assets/basemap.json: Natural Earth 1:50m, public domain):
the countries as one land path (their outlines are the borders), lakes and rivers, projected as in rj/maps.py.
Run once; the output is committed.

    python3 tools/make_basemap.py ../jlma-atlas/assets/basemap.json
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rj import maps  # noqa: E402

PAD = 8.0


def decode(flat, q):
    x, y = flat[0], flat[1]
    pts = [(x / q, y / q)]
    for i in range(2, len(flat), 2):
        x += flat[i]
        y += flat[i + 1]
        pts.append((x / q, y / q))
    return pts


def near(pts):
    return any(maps.WEST - PAD <= x <= maps.EAST + PAD and maps.SOUTH - PAD <= y <= maps.NORTH + PAD for x, y in pts)


def path(rings, close=True):
    out = []
    for pts in rings:
        xy = [maps.project(x, y) for x, y in pts]
        d = "M" + " ".join("%.1f %.1f" % p for p in xy)
        out.append(d + ("Z" if close else ""))
    return "".join(out)


def main(src):
    b = json.loads(Path(src).read_text(encoding="utf-8"))
    q = b["q"]
    land = [r for c in b["countries"] for r in (decode(f, q) for f in c["p"]) if near(r)]
    lakes = [r for r in (decode(f, q) for f in b["lakes"]) if near(r)]
    rivers = [r for r in (decode(f, q) for f in b["rivers"]) if near(r)]
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s">\n'
           '<!-- Natural Earth 1:50m (public domain), via jlma-atlas; frame and projection in rj/maps.py -->\n'
           '<path id="land" fill-rule="evenodd" d="%s"/>\n<path id="lakes" d="%s"/>\n'
           '<path id="rivers" fill="none" d="%s"/>\n</svg>\n') % (maps.WIDTH, maps.HEIGHT, path(land), path(lakes),
                                                                  path(rivers, False))
    out = Path(__file__).resolve().parents[1] / "assets" / "basemap.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"{len(land)} land rings, {len(lakes)} lakes, {len(rivers)} rivers, {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
