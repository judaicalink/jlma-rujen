"""A small Turtle reader (standard library only), copied from jlma-haskala (hk/turtle.py), enough for the files of the JudaicaLink framework.

It reads @prefix/PREFIX, IRIs, prefixed names, `a`, literals (short and long quotes, language tags, datatypes),
numbers and booleans, and the `;` and `,` lists. Blank nodes and collections are not supported (JudaicaLink data
has none). Terms come back as tuples:

    ("I", iri)                    an IRI
    ("L", text, datatype, lang)   a literal; datatype is an IRI or "", lang is "" or the tag
"""

import gzip
import re

XSD = "http://www.w3.org/2001/XMLSchema#"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"

_TOKEN = re.compile(r'''
  (?P<ws>\s+|\#[^\n]*)
| (?P<iri><[^>\s]*>)
| (?P<lit3>"""(?:[^"\\]|\\.|"(?!""))*""")
| (?P<lit3s>\'\'\'(?:[^'\\]|\\.|'(?!''))*\'\'\')
| (?P<lit>"(?:[^"\\\n]|\\.)*")
| (?P<lits>'(?:[^'\\\n]|\\.)*')
| (?P<lang>@[a-zA-Z]+(?:-[a-zA-Z0-9]+)*)
| (?P<dt>\^\^)
| (?P<punct>[;,.\[\]()])
| (?P<num>[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)
| (?P<kw>(?:a|true|false)(?![\w:-]))
| (?P<pname>[A-Za-z_][\w.-]*?:(?:[\w%#/-]|\\.|\.(?=[\w%#/-]))*|:(?:[\w%#/-]|\.(?=[\w%#/-]))*)
''', re.X | re.S)

_ESC = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", '"': '"', "'": "'", "\\": "\\"}


def _unescape(s):
    if "\\" not in s:
        return s
    return re.sub(r"\\(u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|.)",
                  lambda m: _ESC.get(m.group(1)) or chr(int(m.group(1)[1:], 16)), s)


def _tokens(text):
    pos, n = 0, len(text)
    while pos < n:
        m = _TOKEN.match(text, pos)
        if not m:
            raise ValueError("Turtle: cannot read at %r" % text[pos:pos + 80])
        pos = m.end()
        kind = m.lastgroup
        if kind != "ws":
            yield kind, m.group()


def parse(text, prefixes=None):
    """Return the list of triples (s, p, o) of a Turtle text."""
    pre = dict(prefixes or {})
    toks = list(_tokens(text))
    out = []
    i = 0

    def term(i):
        kind, v = toks[i]
        if kind == "iri":
            return ("I", _unescape(v[1:-1])), i + 1
        if kind == "pname":
            p, local = v.split(":", 1)
            return ("I", pre[p] + re.sub(r"\\(.)", r"\1", local)), i + 1
        if kind == "kw":
            if v == "a":
                return ("I", RDF_TYPE), i + 1
            return ("L", v, XSD + "boolean", ""), i + 1
        if kind == "num":
            dt = "decimal" if "." in v else "integer"
            if "e" in v.lower():
                dt = "double"
            return ("L", v, XSD + dt, ""), i + 1
        if kind in ("lit", "lits", "lit3", "lit3s"):
            raw = v[3:-3] if kind in ("lit3", "lit3s") else v[1:-1]
            s = _unescape(raw)
            i += 1
            if i < len(toks) and toks[i][0] == "lang":
                return ("L", s, "", toks[i][1][1:]), i + 1
            if i < len(toks) and toks[i][0] == "dt":
                d, i = term(i + 1)
                return ("L", s, d[1], ""), i
            return ("L", s, "", ""), i
        raise ValueError("Turtle: unexpected %r" % (toks[i:i + 5],))

    while i < len(toks):
        kind, v = toks[i]
        if v in ("@prefix", "PREFIX") or (kind == "lang" and v == "@prefix"):
            p = toks[i + 1][1][:-1]
            pre[p] = toks[i + 2][1][1:-1]
            i += 3
            if i < len(toks) and toks[i][1] == ".":
                i += 1
            continue
        if v in ("@base", "BASE"):
            raise ValueError("Turtle: @base is not supported")
        s, i = term(i)
        while True:
            p, i = term(i)
            while True:
                o, i = term(i)
                out.append((s, p, o))
                if toks[i][1] == ",":
                    i += 1
                    continue
                break
            if toks[i][1] == ";":
                while toks[i][1] == ";":
                    i += 1
                if toks[i][1] == ".":
                    break
                continue
            break
        if toks[i][1] != ".":
            raise ValueError("Turtle: expected '.', got %r" % (toks[i:i + 3],))
        i += 1
    return out


def read(path):
    """Triples of a .ttl or .ttl.gz file."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        return parse(f.read())


def read_blocks(path, keep):
    """Triples of the subject blocks of a large .ttl(.gz) file whose text contains `keep` (a fast filter for
    files written one subject per block, separated by blank lines, as the framework writes them)."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        text = f.read()
    blocks = text.split("\n\n")
    head = [b for b in blocks if b.lstrip().startswith(("@prefix", "PREFIX", "#"))]
    prefixes = {}
    for h in head:
        for m in re.finditer(r"@prefix\s+([\w-]*):\s*<([^>]*)>", h):
            prefixes[m.group(1)] = m.group(2)
    chosen = "\n\n".join(b for b in blocks if keep in b and not b.lstrip().startswith(("@prefix", "PREFIX")))
    return parse(chosen, prefixes)
