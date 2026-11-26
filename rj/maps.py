"""Tile-free maps: a fixed equirectangular projection of Europe and northern Asia, the base map (assets/basemap.svg,
made once by tools/make_basemap.py from the Natural Earth base map of jlma-atlas) and the places drawn on top."""

import math

WEST, EAST, SOUTH, NORTH = -12.0, 180.0, 15.0, 76.0
K = 10.0                               # SVG units per degree of latitude
COS = math.cos(math.radians(52.0))     # true to scale at 52° N
WIDTH = round((EAST - WEST) * COS * K, 1)
HEIGHT = round((NORTH - SOUTH) * K, 1)
EUROPE = (14.0, 40.0, 62.0, 61.0)      # the first view: the Pale, Poland, the Baltic, European Russia, the Caucasus


def project(lon, lat):
    return round((lon - WEST) * COS * K, 2), round((NORTH - lat) * K, 2)


def viewbox(view):
    x0, y1 = project(view[0], view[1])
    x1, y0 = project(view[2], view[3])
    return x0, y0, x1 - x0, y1 - y0
