# 0002 Maps drawn in the browser

Date: 2026-11-26. Status: accepted.

The maps are drawn by one component (`assets/map.js`) from `places.json` (name, heading, transliteration, projected
coordinates of the 4,246 places, about 250 kB, loaded once and cached) and the base map `basemap.svg`. The map page,
the small map of every place's page and the map on the start page are the same component with another first view.

- Every map can be moved and zoomed (drag, pinch, buttons; the wheel on small maps only after a click, so the page
  still scrolls). Names appear where they do not overlap, places with longer articles first.
- A small map expands to the whole window and keeps its centre and scale, so it shows more around the place; Escape
  closes it. The map page keeps the selected place in the address (`map/#<name>`).
- The pages stay static. Without JavaScript a map is a link to the map page.

Before, the build wrote each small map as inline SVG with the places around it: 230 MB for the site instead of 125 MB,
and the maps could not move.
