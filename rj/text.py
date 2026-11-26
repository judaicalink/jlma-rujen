"""Text helpers: a transliteration of Russian (close to BGN/PCGN, without diacritics), folding for search, and
paragraphs for the articles."""

import html
import re
import unicodedata

esc = html.escape

TR = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "zh", "з": "z", "и": "i", "й": "y",
      "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
      "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
      "я": "ya", "і": "i", "ї": "yi", "є": "ye", "ґ": "g", "ў": "u"}


def translit(s):
    out = []
    for i, c in enumerate(s):
        low = c.lower()
        if low in TR:
            t = TR[low]
            if low == "е" and (i == 0 or not s[i - 1].isalpha() or s[i - 1].lower() in "аеёиоуыэюяъь"):
                t = "ye" if i and s[i - 1].isalpha() else "e"
            if c != low and t:
                t = t[0].upper() + t[1:]
            out.append(t)
        else:
            out.append(c)
    return "".join(out)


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
