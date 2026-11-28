"""Text helpers: a transliteration of Russian (the rules of rujen-translation), folding for search, and
paragraphs for the articles."""

import html
import re
import unicodedata

esc = html.escape

TR = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i", "й": "y",
      "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
      "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
      "я": "ya", "і": "i", "ї": "yi", "є": "ye", "ґ": "g", "ў": "u"}


def _word(w):
    """One word by the rules of the translation (rujen-translation, guidelines section 4): ye only at the start and
    after ь/ъ, й and -ий/-ый as y, ь and ъ dropped; the case of the word kept (АБАКАН, Абакан, абакан)."""
    low = w.lower()
    low = low[:-2] + "\x00" if len(low) > 2 and low[-2:] in ("ий", "ый") else low
    out = []
    for i, c in enumerate(low):
        if c == "\x00":
            out.append("y")
        elif c in "её" and (i == 0 or low[i - 1] in "ьъ"):
            out.append("ye")
        else:
            out.append(TR.get(c, c))
    t = "".join(out)
    if len(w) > 1 and w.isupper():
        return t.upper()
    return t[:1].upper() + t[1:] if w[:1].isupper() else t


def translit(s):
    return re.sub(r"[А-Яа-яЁёІЇЄҐЎіїєґў]+", lambda m: _word(m.group(0)), s)


def fold(s):
    s = s.lower().replace("ё", "е").replace("й", "и")
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", s).strip()


# rujen.ru lost its line breaks: a sentence ends and the next begins without a space ("губ.В 1939")
_JOIN = re.compile(r"(?<=[а-яё\d\)»])\.(?=[А-ЯЁ][а-яё ])")
_SENT = re.compile(r"(?<=[^\sА-ЯЁA-Z]{2}[.!?])\s+(?=[«\"(]?[A-ZА-ЯЁÄÖÜ\d])")


def paragraphs(text, lang):
    parts = _JOIN.sub(".\n", text).split("\n") if lang == "ru" else [text]
    out = []
    for p in parts:
        p = p.strip()
        if len(p) <= 900:
            if p:
                out.append(p)
            continue
        buf = ""
        for s in _SENT.split(p):
            buf = (buf + " " + s).strip()
            if len(buf) >= 600:
                out.append(buf)
                buf = ""
        if buf:
            out.append(buf)
    return out


def headword_html(par):
    """The paragraph in HTML with the headword at its start in bold (up to the first bracket or comma)."""
    m = re.match(r"^([^(,]{2,70}?)(?=\s*[(,])", par)
    if m and sum(c.isupper() for c in m.group(1)) >= 2:
        return '<b class="rj-hw">%s</b>%s' % (esc(m.group(1)), esc(par[m.end():]))
    return esc(par)
