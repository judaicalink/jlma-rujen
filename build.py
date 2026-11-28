#!/usr/bin/env python3
"""Build the rujen edition: the Encyclopedia of Russian Jewry (rujen.ru, offline since 2026) as a static site, made
from the JudaicaLink datasets rujen, rujen-translation and ep.

    python3 build.py --store ~/lokal/judaicalink/store --index ../judaicalink-data/catalog/dataindex.json --out dist

Every article at a/<name>/ (the local name of its JudaicaLink IRI) in Russian, with the English machine translation
(rujen-translation; the German of 2020 is left out for now), linked to its archived page in the Wayback Machine; lists by letter, a map of the places, search in
the browser, about/ and resolve/ (any IRI of rujen or of its entity pages to its article).
"""

import argparse
import datetime
import hashlib
import html
import json
import shutil
from pathlib import Path
from urllib.parse import quote

from rj import maps
from tools import portable
from rj.model import D, Rujen, first_letter, orig_display, wayback_date
from rj.text import fold, headword_html, paragraphs, translit

ROOT = Path(__file__).resolve().parent
NAME_RU = "Российская еврейская энциклопедия"
NAME_EN = "Encyclopedia of Russian Jewry"
ALPHABET = "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЭЮЯ"
ZIP_NAME = "encyclopedia-of-russian-jewry"
ZIP = "download/%s.zip" % ZIP_NAME   # the download of the edition (tools/portable.py)
KIND = {"person": ("Person", "Персоналии"), "place": ("Place", "География"), "other": ("Article", "")}
LANGS = [("ru", "Русский"), ("en", "English"), ("both", "Russian + English")]
EXT = ' class="jl-ext" rel="noopener"'


def latin(a):
    """The heading in Latin letters: the English title (the headword of the English article, rujen-translation),
    else the transliteration of the Russian heading."""
    return a.heading("en") or translit(a.heading())
esc = html.escape


class Site:
    def __init__(self, R, out, base, versions):
        self.R, self.out, self.base, self.v = R, out, base, versions
        self.assets = {}
        self.letters = {}
        self.pts = [a for a in R.articles.values() if a.point]
        for a in R.sorted():
            self.letters.setdefault(first_letter(a.heading()), []).append(a)

    # --- paths -----------------------------------------------------------------------------------------------
    def href(self, path=""):
        return self.base + quote(path, safe="/#?=&")

    def art(self, a):
        return self.href("a/%s/" % a.slug)

    def asset(self, name):
        return self.base + "assets/" + self.assets[name]

    def letter_path(self, L):
        return "letters/%s/" % L

    def write(self, path, text):
        p = self.out / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def copy_assets(self):
        d = self.out / "assets"
        d.mkdir(parents=True, exist_ok=True)
        for src in sorted((ROOT / "assets").iterdir()):
            h = hashlib.sha256(src.read_bytes()).hexdigest()[:10]
            name = "%s.%s%s" % (src.stem, h, src.suffix)
            shutil.copy(src, d / name)
            self.assets[src.name] = name

    # --- frame -----------------------------------------------------------------------------------------------
    def page(self, title, body, active="", description="", scripts=(), cls=""):
        nav = [("", "Encyclopedia"), ("letters/", "А–Я"), ("map/", "Map"), ("about/", "About")]
        items = "".join('<li><a href="%s"%s>%s</a></li>' % (
            self.href(p), ' aria-current="page"' if active == p else "", esc(label)) for p, label in nav)
        js = "".join('<script src="%s" defer></script>' % self.asset(s) for s in ("rj.js",) + tuple(scripts))
        full = title if title == NAME_EN else "%s · %s" % (title, NAME_EN)
        return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="/kit/1/jl.css">
<link rel="stylesheet" href="{css}">
</head>
<body class="rj {cls}" data-base="{base}" data-index="{index}" data-resolve="{resolve}" data-places="{places}">
<!--# include virtual="/kit/1/dock.html" -->
<a class="rj-skip" href="#main">Skip to content</a>
<nav class="rj-nav" aria-label="{name}">
<div class="rj-nav-in">
<a class="rj-brand" href="{home}"><span lang="ru">РЕЭ</span> <span>{name}</span></a>
<ul>{nav}</ul>
<form class="rj-navsearch" action="{search}" role="search"><label for="rj-q-nav" class="rj-vh">Search the encyclopedia</label><input id="rj-q-nav" name="q" type="search" placeholder="Search names and places" autocomplete="off"></form>
</div>
</nav>
<main id="main" class="rj-main">
{body}
</main>
<footer class="rj-footer">
<p><strong>Data:</strong> <a href="/datasets/rujen">rujen {vr}</a>, <a href="/datasets/rujen-translation">rujen-translation {vt}</a>, <a href="/datasets/ep">ep {ve}</a> · <a href="{about}#data">About the data</a></p>
<p>Texts: <span lang="ru">Российская еврейская энциклопедия</span>, editor-in-chief Herman Branover, editor Zeev Vagner (Moscow, since 1994), as published on rujen.ru (<a href="https://web.archive.org/web/2020/http://rujen.ru/"{ext}>archived</a>) · <a href="{about}#history">History and credits</a>. The English is a machine translation (Claude, 2026).</p>
<p>A <a href="/">JudaicaLink</a> edition. This site loads nothing from third parties.</p>
</footer>
{js}
</body>
</html>
""".format(title=esc(full), desc=esc(description or "The Encyclopedia of Russian Jewry: %d articles on people and "
                                      "places, in Russian with an English translation." % len(self.R.articles)),
           css=self.asset("rj.css"), cls=cls, base=esc(self.base), index=self.asset("index.json"), resolve=self.asset("resolve.json"), places=self.asset("places.json"), name=NAME_EN,
           home=self.href(""), nav=items, search=self.href("search/"), body=body, about=self.href("about/"),
           vr=self.v["rujen"], vt=self.v["rujen-translation"], ve=self.v["ep"], ext=EXT, js=js)

    def alphabet(self, current=None):
        out = []
        for L in ALPHABET:
            if L in self.letters:
                cur = ' aria-current="page"' if L == current else ""
                out.append('<a href="%s"%s>%s</a>' % (self.href(self.letter_path(L)), cur, L))
            else:
                out.append('<span>%s</span>' % L)
        rest = [L for L in self.letters if L not in ALPHABET]
        if rest:
            cur = ' aria-current="page"' if current == "other" else ""
            out.append('<a href="%s"%s title="Other letters">…</a>' % (self.href("letters/other/"), cur))
        return '<nav class="rj-abc" aria-label="Articles by letter" lang="ru">%s</nav>' % "".join(out)

    def item(self, a, extra=""):
        sub = latin(a)
        life = ' <span class="rj-life">%s</span>' % esc(a.life) if a.life else ""
        return ('<li class="rj-it rj-k-%s"><a href="%s"><span lang="ru">%s</span></a>%s'
                '<span class="rj-tl">%s</span>%s</li>') % (a.kind, self.art(a), esc(a.heading()), life, esc(sub), extra)

    # --- maps ---------------------------------------------------------------------------------------------
    def mapbox(self, view, cls, label, at="", big=False, fallback=""):
        """A box that assets/map.js turns into a map of all places; without JavaScript, the fallback."""
        return ('<div class="rj-mapbox %s" data-view="%s" data-label="%s"%s%s>%s</div>' % (
            cls, " ".join("%.2f" % v for v in maps.viewbox(view)), esc(label),
            ' data-at="%s"' % esc(at) if at else "", " data-big" if big else "", fallback))

    def places_json(self):
        rows = []
        for a in sorted(self.pts, key=lambda a: (-len(a.text), a.slug)):   # the most important first: labels
            x, y = maps.project(*a.point)
            rows.append([a.slug, a.heading(), latin(a), x, y])
        return json.dumps({"width": maps.WIDTH, "height": maps.HEIGHT, "basemap": self.asset("basemap.svg"),
                           "places": rows}, ensure_ascii=False, separators=(",", ":"))

    # --- article ---------------------------------------------------------------------------------------------
    def text_section(self, a, lang):
        txt = a.text if lang == "ru" else a.tr.get(lang, "")
        if not txt:
            return ('<section class="rj-t rj-%s" lang="%s"><p class="rj-none">%s</p>'
                    '</section>') % (lang, lang, "No text." if lang == "ru" else "No English translation.")
        pars = paragraphs(txt, lang)
        body = "".join("<p>%s</p>" % (headword_html(p) if i == 0 else esc(p)) for i, p in enumerate(pars))
        label = {"ru": "Оригинал · Russian original",
                 "en": "English · machine translation from the Russian"}[lang]
        return '<section class="rj-t rj-%s" lang="%s"><p class="rj-tlabel">%s</p>%s</section>' % (lang, lang, label, body)

    def archive_card(self, a):
        old = orig_display(a.orig) if a.orig else ""
        allcap = "https://web.archive.org/web/*/" + a.orig.replace("http://", "") if a.orig else ""
        if a.capture:
            ts, url = a.capture
            main = ('<a class="rj-archive-btn" href="%s" rel="noopener"><span class="rj-ia" aria-hidden="true">'
                    '</span><span><strong>Open the archived page</strong><small>Internet Archive · Wayback Machine'
                    ' · %s</small></span></a>') % (esc(url), wayback_date(ts))
            more = '<a href="%s"%s>All captures of this page</a>' % (esc(allcap), EXT)
        else:
            main = ('<p class="rj-nocap">No capture of this article was found in the Wayback Machine when the data '
                    'were made.</p>')
            more = '<a href="%s"%s>Look it up in the Wayback Machine</a>' % (esc(allcap), EXT)
        return ('<section class="rj-card rj-archive"><h2>The original page</h2>%s<p class="rj-old">Formerly at '
                '<code lang="ru">%s</code> (offline)</p><p>%s</p></section>') % (main, esc(old), more)

    def article(self, a):
        R = self.R
        kind_en, kind_ru = KIND[a.kind]
        kicker = '<a href="%s">%s</a>' % (self.href(self.letter_path(first_letter(a.heading()))),
                                          esc(first_letter(a.heading())))
        kicker += ' · %s' % kind_en + (' · <span class="rj-life">%s</span>' % esc(a.life) if a.life else "")
        sub = esc(latin(a))
        head = ('<header class="rj-head"><p class="rj-kicker">%s</p><h1 lang="ru">%s</h1><p class="rj-sub">%s</p>'
                '</header>') % (kicker, esc(a.heading()), sub)
        see = ""
        targets = [R.articles[t] for t in a.refer if t in R.articles]
        if targets:
            see = '<div class="rj-see">See %s</div>' % ", ".join(
                '<a href="%s"><span lang="ru">%s</span> <small>%s</small></a>' % (self.art(t), esc(t.heading()), esc(latin(t)))
                for t in targets)
        have = {"ru": True, "en": "en" in a.tr, "both": "en" in a.tr}
        tabs = "".join('<button type="button" data-view="%s"%s%s>%s</button>' % (
            k, ' lang="%s"' % k if k != "both" else "", "" if have[k] else " disabled", esc(v)) for k, v in LANGS)
        texts = "".join(self.text_section(a, l) for l in ("ru", "en"))
        body = ('<div class="rj-tabs" role="group" aria-label="Language">%s</div><div class="rj-texts" '
                'data-view="%s">%s</div>%s') % (tabs, "both" if have["en"] else "ru", texts, see)
        aside = [self.archive_card(a)]
        if a.point:
            v = (a.point[0] - 3, a.point[1] - 1.7, a.point[0] + 3, a.point[1] + 1.7)
            aside.append('<section class="rj-card"><h2>On the map</h2>%s<p class="rj-meta">%.3f° N, %.3f° E</p>'
                         '</section>' % (self.mapbox(v, "rj-mini", "%s and the places near it" % latin(a), at=a.slug,
                                                     fallback='<a href="%smap/#%s">Open the map</a>' % (
                                                         esc(self.base), esc(a.slug))),
                                         a.point[1], a.point[0]))
        links = ['<li><a href="%s">Entity page in JudaicaLink</a></li>' % esc(a.ep[len(D) - 1:]) if a.ep else "",
                 '<li><a href="%s">The record of rujen</a></li>' % esc(a.iri[len(D) - 1:])]
        links += ['<li><a href="%s"%s>%s</a></li>' % (esc(u), EXT, esc(l)) for l, u in a.links]
        aside.append('<section class="rj-card"><h2>Linked data</h2><ul class="rj-links">%s</ul></section>'
                     % "".join(links))
        rel = [R.articles[r] for r in a.related if r in R.articles]
        if rel:
            aside.append('<section class="rj-card"><h2>Related articles</h2><ul class="rj-list">%s</ul></section>'
                         % "".join(self.item(b) for b in sorted(rel, key=lambda b: b.heading())))
        cit = [R.articles[r] for r in a.cited_by if r in R.articles and r not in a.related]
        if cit:
            items = sorted(cit, key=lambda b: b.heading())
            more = ""
            if len(items) > 12:
                rest = items[12:200]
                more = '<details><summary>%d more</summary><ul class="rj-list">%s</ul>%s</details>' % (
                    len(items) - 12, "".join(self.item(b) for b in rest),
                    '<p class="rj-meta">and %d more</p>' % (len(items) - 200) if len(items) > 200 else "")
            aside.append('<section class="rj-card"><h2>Mentioned in</h2><ul class="rj-list">%s</ul>%s</section>'
                         % ("".join(self.item(b) for b in items[:12]), more))
        html_ = '<article class="rj-art rj-k-%s">%s<div class="rj-cols"><div class="rj-read">%s</div>' \
                '<aside class="rj-aside">%s</aside></div></article>' % (a.kind, head, body, "".join(aside))
        desc = (a.tr.get("en") or a.text)[:180]
        return self.page("%s (%s)" % (a.heading(), latin(a)), html_, description=desc,
                         scripts=("article.js", "map.js") if a.point else ("article.js",))

    # --- other pages -----------------------------------------------------------------------------------------
    def home(self):
        R = self.R
        arts = list(R.articles.values())
        n = len(arts)
        npers = sum(a.kind == "person" for a in arts)
        nplace = sum(a.kind == "place" for a in arts)
        ncap = sum(bool(a.capture) for a in arts)
        pts = [a for a in arts if a.point]
        feat = sorted((a for a in arts if len(a.text) > 1500 and "en" in a.tr and a.capture),
                      key=lambda a: hashlib.sha1(a.slug.encode()).hexdigest())[:6]
        cards = "".join(
            '<li class="rj-k-%s"><a href="%s"><span class="rj-fk">%s</span><strong lang="ru">%s</strong>'
            '<span class="rj-tl">%s</span><span class="rj-ex" lang="en">%s…</span></a></li>' % (
                a.kind, self.art(a), KIND[a.kind][0], esc(a.heading()), esc(latin(a)),
                esc(a.tr["en"][:150].rsplit(" ", 1)[0])) for a in feat)
        body = """
<header class="rj-hero">
<p class="rj-eyebrow">A JudaicaLink edition</p>
<h1><span lang="ru">{ru}</span><span class="rj-hero-en">{en}</span></h1>
<p class="rj-lead">{n:,} articles on the people and places of Jewish life in the Russian Empire, the Soviet Union and its successor states. Read them in the original Russian, with an English machine translation side by side. rujen.ru is offline; every article leads to its page in the Internet Archive.</p>
<form class="rj-bigsearch" action="{search}" role="search"><label for="rj-q" class="rj-vh">Search</label><input id="rj-q" name="q" type="search" placeholder="Search: Бердичев, Berdichev, Nimzowitsch …" autocomplete="off"><button>Search</button></form>
<div id="rj-live" class="rj-live" hidden></div>
<ul class="rj-stats">
<li><strong>{np:,}</strong> people</li><li><strong>{nl:,}</strong> places</li><li><strong>{nc:,}</strong> archived pages</li><li><strong>{nm:,}</strong> places on the map</li>
</ul>
</header>
{abc}
<section class="rj-sec"><div class="rj-sec-h"><h2>From the encyclopedia</h2><button type="button" class="rj-random" id="rj-random">A random article →</button></div>
<ul class="rj-feat">{cards}</ul></section>
<section class="rj-sec rj-teaser"><div class="rj-sec-h"><h2>The places</h2><a href="{map}">Open the map →</a></div>
{svg}
<p class="rj-meta">{nm:,} of the {nl:,} places, located through their JudaicaLink entity pages and GeoNames.</p></section>
""".format(ru=NAME_RU, en=NAME_EN, n=n, search=self.href("search/"), np=npers, nl=nplace, nc=ncap, nm=len(pts),
           abc=self.alphabet(), cards=cards, map=self.href("map/"),
           svg=self.mapbox(maps.EUROPE, "rj-teaser", "The places of the encyclopedia",
                           fallback='<a href="%s">Open the map</a>' % self.href("map/")))
        return self.page(NAME_EN, body, active="", scripts=("search.js", "map.js"), cls="rj-home")

    def letter(self, L, arts):
        label = "Other letters" if L == "other" else L
        pers = [a for a in arts if a.kind == "person"]
        plac = [a for a in arts if a.kind != "person"]
        cols = ""
        for title, lst, k in (("People", pers, "person"), ("Places", plac, "place")):
            if lst:
                cols += '<section class="rj-lcol"><h2>%s <small>%d</small></h2><ul class="rj-list rj-cols2">%s</ul>' \
                        '</section>' % (title, len(lst), "".join(self.item(a) for a in lst))
        body = '<header class="rj-head"><p class="rj-kicker"><a href="%s">А–Я</a></p><h1 lang="ru">%s</h1>' \
               '<p class="rj-sub">%d articles</p></header>%s<div class="rj-letter">%s</div>' % (
                   self.href("letters/"), esc(label), len(arts), self.alphabet(L), cols)
        return self.page("%s · articles" % label, body, active="letters/")

    def letters_index(self):
        rows = "".join('<li><a href="%s"><span lang="ru">%s</span><small>%d</small></a></li>' % (
            self.href(self.letter_path(L)), L, len(self.letters[L])) for L in ALPHABET if L in self.letters)
        body = ('<header class="rj-head"><h1>The articles from А to Я</h1><p class="rj-sub">%d articles; '
                'people and places in one alphabet, as in the encyclopedia.</p></header><ul class="rj-tiles">%s</ul>'
                % (len(self.R.articles), rows))
        return self.page("А–Я", body, active="letters/")

    def map_page(self):
        pts = [a for a in self.R.articles.values() if a.point]
        body = ('<header class="rj-head"><h1>The places</h1><p class="rj-sub">%d places of the encyclopedia. Drag to '
                'move, scroll or pinch to zoom, select a place to read its article.</p></header>'
                '%s') % (len(pts), self.mapbox(maps.EUROPE, "rj-big", "The places of the encyclopedia", big=True,
                                               fallback="The map needs JavaScript."))
        return self.page("Map", body, active="map/", scripts=("map.js",), cls="rj-wide")

    def search_page(self):
        body = ('<header class="rj-head"><h1>Search</h1><p class="rj-sub">The headings of all articles: Russian, '
                'transliterated, and the translated titles.</p></header><form class="rj-bigsearch" role="search">'
                '<label for="rj-q" class="rj-vh">Search</label><input id="rj-q" name="q" type="search" autofocus '
                'autocomplete="off" placeholder="Бердичев, Berdichev, Nimzowitsch …"><button>Search</button></form>'
                '<div class="rj-filter" role="group" aria-label="Kind"><label><input type="radio" name="k" value="" '
                'checked> All</label><label><input type="radio" name="k" value="person"> People</label><label><input '
                'type="radio" name="k" value="place"> Places</label></div><p id="rj-count" class="rj-meta"></p>'
                '<ul id="rj-results" class="rj-list rj-results"></ul>')
        return self.page("Search", body, scripts=("search.js",), cls="rj-searchpage")

    def resolve_page(self):
        body = ('<header class="rj-head"><h1>Resolve</h1><p class="rj-sub" id="rj-resolve-msg">Looking up the '
                'article…</p></header>')
        return self.page("Resolve", body, scripts=("resolve.js",))

    def about(self):
        R = self.R
        arts = list(R.articles.values())
        body = """
<header class="rj-head"><h1>About</h1></header>
<div class="rj-prose">
<p>This edition presents the articles of rujen.ru again, as a reading edition; it does not imitate the old wiki.
The texts are those of the encyclopedia and its editors.</p>
<h2 id="history">The encyclopedia</h2>
<p>The <span lang="ru">Российская еврейская энциклопедия</span> (Russian Jewish Encyclopedia) has been published in
Moscow since 1994 by the Russian Academy of Natural Sciences (РАЕН) and the Israel-Russia Encyclopedia Center
<span lang="ru">«Эпос»</span>, with Herman Branover as editor-in-chief and Zeev Vagner (Wagner) as editor. It was the
first encyclopedia devoted entirely to the Jews of Russia, the Soviet Union and the CIS: volumes of biographies,
then volumes on the places and the history of the Jewish communities, with a thematic part on concepts, organisations
and the contribution of the Jews of Russia to many fields. An English edition, <i>The Encyclopedia of Russian
Jewry</i>, edited by Herman Branover with Isaiah Berlin as chief consultant and Zeev Wagner as associate editor, began
in 1998 with the biographies A–I.</p>
<ul>
<li>The English edition: <a href="https://collections.ushmm.org/search/catalog/bib33354"{ext}>catalogue record of the
United States Holocaust Memorial Museum Library</a>; volume 1 at <a
href="https://www.jrbooks.org/product/encyclopedia-of-russian-jewry-vol-1-english/"{ext}>JR Books</a> (published by
the Academy of Natural Sciences of Russia).</li>
<li>The Russian edition and its place among the Jewish encyclopedias in Russian: <a
href="https://www.library.illinois.edu/slavic/subsourgen/encyclopedias/judaicaenc/"{ext}>Slavic Reference Service,
University of Illinois Library</a>.</li>
</ul>
<h2>rujen.ru</h2>
<p>From 2009, rujen.ru offered the encyclopedia online, a MediaWiki with corrections and new articles. Its start page
named whom it owed: the print encyclopedia was published with the help of the Ministry of Culture and Sport of the State
of Israel, Yad Hanadiv (Israel), the NADAV Fund (Israel), the Memorial Foundation for Jewish Culture (USA) and Access
Industries; the online adaptation was made possible by a grant from the Conference on Jewish Material Claims against
Germany. The site named no further editors; for the encyclopedia, Zeev Vagner is the contact. rujen.ru has been
offline since October 2026; its pages are kept by the Internet Archive (<a
href="https://web.archive.org/web/2020/http://rujen.ru/"{ext}>start page</a>).</p>
<h2>rujen in JudaicaLink</h2>
<ul>
<li>2013: Rav Zeev Vagner, editor of the encyclopedia, permitted JudaicaLink to publish a Linked Data version: the
encyclopedia was the first to join JudaicaLink (<a
href="https://web.judaicalink.org/news/encyclopedia-of-russian-jewry-is-first-to-join-judaicalink/">news of 13 July
2013</a>). JudaicaLink publishes the data under CC0; this page gives the attribution all the same.</li>
<li>2014: the first harvest of rujen.ru; 2016: the first dataset; 2018: a revised version.</li>
<li>2020: a new harvest, the same texts; English and German machine translations (Google Translate).</li>
<li>2026: the articles as texts of their own, each record linked to its archived page; 4,249 places linked to GeoNames;
this edition; a new English translation of all articles (see below).</li>
</ul>
<p>The dataset: <a href="https://web.judaicalink.org/datasets/rujen/">rujen on web.judaicalink.org</a>.</p>
<h2>What is here</h2>
<ul>
<li><strong>{n:,} articles</strong> ({np:,} people, {nl:,} places), each at <code>{base}a/&lt;name&gt;/</code>, the name
of its JudaicaLink IRI <code>http://data.judaicalink.org/data/rujen/&lt;name&gt;</code>.</li>
<li><strong>The Russian text</strong> as it was on rujen.ru. The site had lost its paragraph breaks; this edition
starts a new paragraph where one sentence runs into the next without a space, and splits long paragraphs at
sentence ends.</li>
<li><strong>The English translation</strong> of {ntr:,} articles, a machine translation (see <a
href="#translation">below</a>). The Russian text is authoritative.</li>
<li><strong>The archived page</strong>: {nc:,} articles link the latest capture of their page in the Wayback Machine
of the Internet Archive; for the others, the link looks the old address up there.</li>
<li><strong>Linked data</strong>: every article links its record and its entity page in JudaicaLink, and through the
entity page {nlk:,} articles link Wikidata, the GND, GeoNames, VIAF or Wikipedia. {nm:,} places have coordinates
(from GeoNames, by the dataset rujen-geonames).</li>
<li><strong>Headings</strong> are written as in running text (rujen writes them in capitals), with the English
title: the headword of the English article, a transliteration by the rules of the translation.</li>
</ul>
<h2 id="download">Download</h2>
<p><a href="{zip}">The whole edition as a ZIP file</a> (<!--zip-size-->): unpack it and open <code>index.html</code>.
It works without a server and without a connection, search and map included; only the links into JudaicaLink, to the
Internet Archive and to other sites need one. It is made from the same data as this site.</p>
<h2 id="translation">The English translation</h2>
<p>The English was made in November 2026 for JudaicaLink with Claude, a language model by Anthropic: Claude Haiku 5.5
translated all articles following written guidelines (the abbreviations of the encyclopedia, the headword that the
articles abbreviate to its initial, one transliteration of names, the usual English terms of Jewish studies, a
present-day name in brackets where a place has changed its name); automatic checks flagged articles with likely
errors, which Claude Sonnet 5.5 corrected; a script made headwords, references and the spelling of names uniform.
In a blind review of 30 random articles against the Russian (by Claude Opus 5.5), the translation scored 4.2 of 5,
with an error of meaning in 2 of them; the Google translation of 2020 scored 1.6, with an error in 18 of 20.
It is a machine translation all the same: names, abbreviations and garbled passages of the source can be wrong.
The guidelines and the method are in <a href="https://github.com/judaicalink/judaicalink-data/tree/main/generators/rujen-translation"{ext}>the generator of
rujen-translation</a>. The German translation of 2020 (Google) is not shown; a new one will follow.</p>
<h2 id="data">The data</h2>
<ul>
<li><a href="/datasets/rujen">rujen</a> {vr}: the articles, their texts, related articles and the archived
pages.</li>
<li><a href="/datasets/rujen-translation">rujen-translation</a> {vt}: the translated titles and texts.</li>
<li><a href="/datasets/ep">ep</a> {ve}: the entity pages, for coordinates, life dates and links to other
sources.</li>
</ul>
<p>Built {date}. Links into the knowledge graph open the views of this platform. <code>{base}resolve/?iri=…</code>
opens the article of any rujen IRI or of its entity page.</p>
</div>
""".format(n=len(arts), np=sum(a.kind == "person" for a in arts), nl=sum(a.kind == "place" for a in arts),
           ntr=sum("en" in a.tr for a in arts), nc=sum(bool(a.capture) for a in arts),
           nlk=sum(bool(a.links) for a in arts), nm=sum(bool(a.point) for a in arts), base=esc(self.base),
           vr=self.v["rujen"], vt=self.v["rujen-translation"], ve=self.v["ep"], ext=EXT, zip=esc(self.href(ZIP)),
           date=datetime.date.today().isoformat())
        return self.page("About", body, active="about/")

    # --- data for the scripts --------------------------------------------------------------------------------
    def index_json(self):
        rows = []
        for a in self.R.sorted():
            h = a.heading()
            tl = translit(h)
            keys = " ".join(dict.fromkeys(fold(x) for x in [h, tl, a.heading("en")] + a.alt if x))
            tl = latin(a)
            rows.append([a.slug, h, tl, a.kind[:2], a.life, keys, 1 if len(a.text) > 1500 and "en" in a.tr else 0])
        return json.dumps(rows, ensure_ascii=False, separators=(",", ":"))

    def resolve_json(self):
        m = {}
        for a in self.R.articles.values():
            if a.ep:
                m[a.ep[len(D):]] = a.slug
        return json.dumps(m, separators=(",", ":"))

    def build(self):
        if self.out.exists():
            shutil.rmtree(self.out)
        self.out.mkdir(parents=True)
        (ROOT / "assets" / "index.json").write_text(self.index_json(), encoding="utf-8")
        (ROOT / "assets" / "resolve.json").write_text(self.resolve_json(), encoding="utf-8")
        self.copy_assets()   # basemap first: places.json names it
        (ROOT / "assets" / "places.json").write_text(self.places_json(), encoding="utf-8")
        self.copy_assets()
        (ROOT / "assets" / "places.json").unlink()
        (ROOT / "assets" / "index.json").unlink()
        (ROOT / "assets" / "resolve.json").unlink()
        self.write("index.html", self.home())
        self.write("letters/index.html", self.letters_index())
        for L, arts in self.letters.items():
            self.write(self.letter_path(L if L in ALPHABET else "other") + "index.html",
                       self.letter("other" if L not in ALPHABET else L,
                                   arts if L in ALPHABET else
                                   [a for K, v in self.letters.items() if K not in ALPHABET for a in v]))
        self.write("map/index.html", self.map_page())
        self.write("search/index.html", self.search_page())
        self.write("resolve/index.html", self.resolve_page())
        self.write("about/index.html", self.about())
        for a in self.R.articles.values():
            self.write("a/%s/index.html" % a.slug, self.article(a))
        self.write("build.json", json.dumps({"built": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
                                             "datasets": self.v, "articles": len(self.R.articles)}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--store", type=Path, required=True)
    ap.add_argument("--index", type=Path, required=True, help="dataindex.json of judaicalink-data (stable versions)")
    ap.add_argument("--out", type=Path, default=ROOT / "dist")
    ap.add_argument("--base", default="/rujen/")
    args = ap.parse_args()
    idx = json.loads(args.index.read_text(encoding="utf-8"))["datasets"]
    versions = {s: idx[s]["stable"] for s in ("rujen", "rujen-translation", "ep")}
    R = Rujen(args.store.expanduser(), versions)
    Site(R, args.out, args.base, versions).build()
    z = portable.build(args.out, args.base, ZIP_NAME, "%s (%s)" % (NAME_EN, NAME_RU), "https://mannheim.judaicalink.org",
                       exclude=["resolve/*", "assets/resolve.*"])
    about = args.out / "about" / "index.html"
    about.write_text(about.read_text(encoding="utf-8").replace("<!--zip-size-->", "%.0f MB" % (z.stat().st_size / 1e6), 1),
                     encoding="utf-8")
    print("download: %s, %.0f MB" % (z, z.stat().st_size / 1e6))
    print("%d articles -> %s" % (len(R.articles), args.out))


if __name__ == "__main__":
    main()
