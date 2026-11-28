# jlma-rujen: the Encyclopedia of Russian Jewry on mannheim.judaicalink.org

A JudaicaLink edition: the **Российская еврейская энциклопедия** (Encyclopedia of Russian Jewry),
formerly rujen.ru (a MediaWiki, offline since 2026), as a reading edition made from the JudaicaLink datasets
`rujen`, `rujen-translation` and `ep`, at `/rujen/`. It does not imitate the old wiki (decision 0001).

- **15,730 articles** (8,283 people, 7,446 places) at `a/<name>/`, the local name of the JudaicaLink IRI.
- **Russian with the English machine translation** (Claude, 2026, rujen-translation 2026-11-28; decision 0004):
  one language or both side by side, remembered per browser. The German of 2020 is left out for now.
- **The archived page**: 8,430 articles link their latest capture in the Wayback Machine; every article links the
  list of captures of its old address.
- **Linked data**: the record and the entity page in JudaicaLink; Wikidata, GND, GeoNames, VIAF, Wikipedia, LoC from
  the entity page; related articles and the articles that mention this one.
- **Maps** of the 4,246 places with coordinates, drawn in the browser (`assets/map.js`, tile-free SVG): the map
  page, a small map on every place's page and on the start page, each with pan and zoom, names when zoomed in, and an
  expand button (decision 0002).
- **Lists by letter**, **search** over
  the headings in Russian, transliteration and translation, `resolve/?iri=…` for rujen and entity-page IRIs.
- Light and dark, phones, no cookies, no requests to third parties.

## Build

Python ≥ 3.11, standard library only; about 20 seconds, 15,730 pages, about 125 MB.

```sh
python3 build.py --store ~/judaicalink/lokal/store --index ../judaicalink-data/catalog/dataindex.json --out dist
python3 tools/serve.py          # preview: http://127.0.0.1:8150/rujen/ (--host to listen elsewhere)
```

The versions are the stable ones of the data index; the footer and `dist/build.json` name them.

## Layout

| Path | What |
|---|---|
| `build.py` | the generator: pages, search index, resolve map |
| `rj/model.py` | the encyclopedia as read from the data |
| `rj/text.py` | transliteration, folding, paragraphs, headword |
| `rj/maps.py`, `assets/basemap.svg` | projection; base map made once by `tools/make_basemap.py` from jlma-atlas's Natural Earth base map |
| `tools/portable.py`, `tools/portable.js` | the download: the build as a ZIP that works opened from disk (`dist/download/`, made by `build.py`, linked from About); the same two files in every edition |
| `rj/turtle.py` | a small Turtle reader (copied from jlma-haskala) |
| `assets/` | `rj.css`, `rj.js`, `article.js` (languages), `search.js`, `map.js` (the map component), `resolve.js`; the build adds `index.json`, `places.json`, `resolve.json` |
| `docs/decisions/` | the decisions about this edition |

## Data and credits

Texts: Российская еврейская энциклопедия (rujen.ru), as harvested by JudaicaLink; English: machine
translation made for JudaicaLink (Claude, 2026); base map: Natural Earth (public domain).
