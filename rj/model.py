"""The Encyclopedia of Russian Jewry as read from the data: the articles of rujen, their translations from
rujen-translation (English), and from the entity pages (ep) the coordinates, life dates and links to other sources."""

import collections
import gzip
import re
from pathlib import Path
from urllib.parse import unquote

from . import turtle

D = "http://data.judaicalink.org/data/"
RJ = D + "rujen/"
TR = D + "rujen-translation/text/"
SKOS = "http://www.w3.org/2004/02/skos/core#"
JL = "http://data.judaicalink.org/ontology/"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
OWL = "http://www.w3.org/2002/07/owl#"
TYPE = RDF + "type"
PERSON = "http://xmlns.com/foaf/0.1/Person"
PLACE = "http://schema.org/Place"
WAYBACK = re.compile(r"^https?://web\.archive\.org/web/(\d{14})/(.*)$")

# links to other sources, by the owl:sameAs of an entity page: (pattern, label), first match per label
SOURCES = [
    (re.compile(r"^http://www\.wikidata\.org/entity/(Q\d+)$"), "Wikidata", "https://www.wikidata.org/wiki/{}"),
    (re.compile(r"^https://d-nb\.info/gnd/(\S+)$"), "GND", "https://d-nb.info/gnd/{}"),
    (re.compile(r"^https://sws\.geonames\.org/(\d+)/?$"), "GeoNames", "https://www.geonames.org/{}"),
    (re.compile(r"^https://viaf\.org/viaf/(\d+)$"), "VIAF", "https://viaf.org/viaf/{}"),
    (re.compile(r"^https://en\.wikipedia\.org/wiki/(.+)$"), "Wikipedia (en)", "https://en.wikipedia.org/wiki/{}"),
    (re.compile(r"^https://ru\.wikipedia\.org/wiki/(.+)$"), "Wikipedia (ru)", "https://ru.wikipedia.org/wiki/{}"),
    (re.compile(r"^https://de\.wikipedia\.org/wiki/(.+)$"), "Wikipedia (de)", "https://de.wikipedia.org/wiki/{}"),
    (re.compile(r"^http://id\.loc\.gov/authorities/names/(\w+)$"), "Library of Congress",
     "https://id.loc.gov/authorities/names/{}.html"),
]


def nice(label):
    """A heading in the case of running text: rujen writes headwords in capitals (АБАКАН, НИМЦОВИЧ Арон Исаевич)."""
    words = label.split(" ")
    out = []
    for w in words:
        letters = [c for c in w if c.isalpha()]
        if len(letters) > 1 and all(c.isupper() for c in letters):
            w = "-".join(p[:1] + p[1:].lower() for p in w.split("-"))
        out.append(w)
    return " ".join(out)


def first_letter(label):
    for c in label:
        if c.isalpha():
            return c.upper()
    return "#"


class Article:
    __slots__ = ("iri", "slug", "kind", "title", "alt", "text", "tr", "titles", "orig", "capture", "refer",
                 "related", "cited_by", "ep", "point", "life", "links")

    def __init__(self, iri):
        self.iri, self.slug = iri, iri[len(RJ):]
        self.kind, self.title, self.alt, self.text = "", "", [], ""
        self.tr, self.titles = {}, {}          # lang -> text, lang -> title
        self.orig, self.capture = "", None     # the address on rujen.ru; (timestamp, url) of a Wayback capture
        self.refer, self.related, self.cited_by = [], [], []
        self.ep, self.point, self.life, self.links = "", None, "", []

    def heading(self, lang="ru"):
        if lang == "ru":
            better = [a for a in self.alt if a.lower() == self.title.lower() and a != a.upper()]
            return better[0] if better else nice(self.title)
        t = self.titles.get(lang)
        return nice(t) if t else ""


class Rujen:
    def __init__(self, store, versions):
        self.versions = versions
        self.articles = {}
        self._rujen(store / "rujen" / versions["rujen"] / "rujen.ttl.gz")
        trdir = store / "rujen-translation" / versions["rujen-translation"]
        for lang in ("en",):   # the German of 2020 is left out for now (decision 0004)
            self._labels(trdir / f"rujen-{lang}-label-translations.ttl", lang)
            self._texts(trdir / f"rujen-{lang}-abstract-translations.ttl", lang)
        self._entity_pages(store / "ep" / versions["ep"] / "ep.ttl.gz")
        for a in self.articles.values():
            for r in a.related:
                if r in self.articles:
                    self.articles[r].cited_by.append(a.iri)

    def _rujen(self, path):
        texts = {}
        by = collections.defaultdict(list)
        for s, p, o in turtle.read(path):
            by[s[1]].append((p[1], o))
        for s, po in by.items():
            if s.startswith(RJ + "text/"):
                for p, o in po:
                    if p == RDF + "value":
                        texts[s] = o[1]
                continue
            types = {o[1] for p, o in po if p == TYPE}
            if not types:
                continue   # a label of a cross-reference only
            a = Article(s)
            a.kind = "person" if PERSON in types else "place" if PLACE in types else "other"
            for p, o in po:
                if p == SKOS + "prefLabel":
                    a.title = o[1]
                elif p == SKOS + "altLabel":
                    a.alt.append(o[1])
                elif p == JL + "describedAt":
                    m = WAYBACK.match(o[1])
                    if m:
                        a.capture = (m.group(1), o[1])
                    else:
                        a.orig = o[1]
                elif p == JL + "hasText":
                    a.text = o[1]          # replaced by the text below
                elif p == JL + "referTo":
                    a.refer.append(o[1])
                elif p == SKOS + "related":
                    a.related.append(o[1])
            self.articles[s] = a
        for a in self.articles.values():
            a.text = texts.get(a.text, "")
            a.related = sorted(set(a.related) - set(a.refer), key=lambda r: r)

    def _labels(self, path, lang):
        for s, p, o in turtle.read(path):
            if p[1] == SKOS + "prefLabel" and s[1] in self.articles:
                self.articles[s[1]].titles[lang] = o[1]

    def _texts(self, path, lang):
        for s, p, o in turtle.read(path):
            if p[1] == RDF + "value" and s[1].startswith(TR):
                name = s[1][len(TR):].rsplit("/", 1)[0]
                a = self.articles.get(RJ + name)
                if a:
                    a.tr[lang] = o[1]

    def _entity_pages(self, path):
        by = collections.defaultdict(list)
        for s, p, o in turtle.read_blocks(path, "/data/rujen/"):
            by[s[1]].append((p[1], o))
        for ep, po in by.items():
            mine = [o[1] for p, o in po if p == JL + "sameAs" and o[1] in self.articles]
            if not mine:
                continue
            point, births, deaths, same = None, [], [], []
            for p, o in po:
                if p.endswith("asWKT"):
                    m = re.match(r"POINT\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s*\)", o[1])
                    if m:
                        point = (float(m.group(1)), float(m.group(2)))
                elif p == JL + "birthDateNormalized":
                    births.append(o[1])
                elif p == JL + "deathDateNormalized":
                    deaths.append(o[1])
                elif p == OWL + "sameAs":
                    same.append(o[1])
            links, seen = [], set()
            for iri in sorted(same):
                for rx, label, tpl in SOURCES:
                    m = rx.match(iri)
                    if m and label not in seen:
                        seen.add(label)
                        links.append((label, tpl.format(m.group(1))))
            order = [s[1] for s in SOURCES]
            links.sort(key=lambda x: order.index(x[0]))
            life = ""
            if births or deaths:
                life = "%s – %s" % (min(births)[:4] if births else "?", min(deaths)[:4] if deaths else "?")
            for iri in mine:
                a = self.articles[iri]
                a.ep, a.point, a.links = ep, point, links
                if a.kind == "person":
                    a.life = life

    def sorted(self):
        return sorted(self.articles.values(), key=lambda a: (a.heading().lower().replace("ё", "е"), a.slug))


def wayback_date(ts):
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December"]
    return "%d %s %s" % (int(ts[6:8]), months[int(ts[4:6]) - 1], ts[:4])


def orig_display(url):
    return unquote(url).replace("http://", "")
