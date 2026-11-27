#!/usr/bin/env python3
"""The download of an edition: the built site (dist/) as a ZIP that works when opened from disk, without a server.

    python3 tools/portable.py --dist dist --base /haskala/ --name library-of-haskala --title "Library of Haskala"

Every page gets relative links (a folder link goes to its index.html), the stylesheet of the platform kit is copied
in, the include of the platform's dock is left out, and tools/portable.js is loaded first: from disk it serves the
.json and .svg files from a .js copy next to them (written here), since a page opened from disk may not fetch.
Links to the platform, and to what is left out (--exclude), go to the online site. Writes <dist>/download/<name>.zip
with one folder <name>/ and a README.txt; prints its size. Standard library only; the same file in every edition.
"""

import argparse
import fnmatch
import io
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATTR = re.compile(r'(\s(?:href|src|action|content|data-[\w-]+)=")(/[^"]*)"')
SSI = re.compile(r'<!--# include virtual="[^"]*" -->\n?')
KIT = HERE.parent.parent / "judaicalink-mannheim" / "site" / "static" / "kit" / "1" / "jl.css"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dist", type=Path, required=True)
    ap.add_argument("--base", required=True, help="the path of the edition on the platform, e.g. /haskala/")
    ap.add_argument("--name", required=True, help="the name of the ZIP and of its folder")
    ap.add_argument("--title", required=True)
    ap.add_argument("--site", default="https://mannheim.judaicalink.org")
    ap.add_argument("--kit", type=Path, default=KIT, help="jl.css of the platform kit")
    ap.add_argument("--exclude", nargs="*", default=[], help="paths in dist (globs) left out; links to them go online")
    ap.add_argument("--readme", default="", help="further paragraphs of README.txt")
    a = ap.parse_args()
    out = build(a.dist, a.base, a.name, a.title, a.site, a.kit, a.exclude, a.readme)
    print("%s: %.1f MB" % (out, out.stat().st_size / 1e6))


def build(dist, base, name, title, site, kit=KIT, exclude=(), readme=""):
    dist = Path(dist)
    exclude = list(exclude) + ["download/*"]
    out = dist / "download" / (name + ".zip")
    out.parent.mkdir(exist_ok=True)
    left_out = lambda rel: any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(rel + "/", g) for g in exclude)
    files = sorted(p for p in dist.rglob("*") if p.is_file() and not left_out(p.relative_to(dist).as_posix()))
    info = json.loads((dist / "build.json").read_text()) if (dist / "build.json").exists() else {}
    tmp = out.with_suffix(".zip.part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        put = lambda rel, data: z.writestr(zipfile.ZipInfo(name + "/" + rel, (2026, 1, 1, 0, 0, 0)), data,
                                           zipfile.ZIP_DEFLATED)   # fixed dates: the same site, the same ZIP
        for p in files:
            rel = p.relative_to(dist).as_posix()
            if p.suffix == ".html":
                put(rel, page(p.read_text(encoding="utf-8"), rel, base, site, left_out).encode("utf-8"))
                continue
            data = p.read_bytes()
            put(rel, data)
            if p.suffix in (".json", ".svg") and rel.startswith("assets/"):
                put(rel + ".js", b"JLP(" + (data if p.suffix == ".json" else json.dumps(data.decode("utf-8"))
                                            .encode("utf-8")) + b");\n")
        put("assets/kit/jl.css", Path(kit).read_bytes())
        put("assets/portable.js", (HERE / "portable.js").read_bytes())
        put("README.txt", readme_text(title, base, site, info, readme).encode("utf-8"))
    tmp.replace(out)
    return out


def page(html, rel, base, site, left_out):
    up = "../" * rel.count("/")

    def attr(m):
        v, link = m.group(2), m.group(1).strip().split("=")[0] in ("href", "action")
        if v == "/kit/1/jl.css":
            return m.group(1) + up + 'assets/kit/jl.css"'
        if not v.startswith(base):
            return m.group(1) + site + v + '"'
        path, _, rest = v[len(base):].partition("?")
        path, hash_, frag = path.partition("#")
        if left_out(path.rstrip("/") or "index.html"):
            return m.group(1) + site + v + '"'
        if path.endswith("/") or path == "":
            q = ("?" + rest) if rest else ""
            return m.group(1) + up + path + ("index.html" if link else "") + q + hash_ + frag + '"'
        return m.group(1) + up + path + hash_ + frag + '"'   # a file: without ?v= (a cache key of the server)

    html = SSI.sub("", html)
    head = ('<meta name="jl-base" content="%s"><meta name="jl-root" content="%s"><meta name="jl-online" content="%s">'
            '<script src="%sassets/portable.js"></script>' % (base, up or "./", site, up))
    html = ATTR.sub(attr, html)
    return html.replace("<head>", "<head>" + head, 1)


def readme_text(title, base, site, info, more):
    v = info.get("version")
    vs = info.get("datasets") or {}
    lines = [title, "=" * len(title), "",
             "A JudaicaLink edition, as a download: open index.html in this folder with a web browser. Everything",
             "works without a connection; links to JudaicaLink and to other sites need one.", "",
             "Online: %s%s" % (site, base)]
    if v:
        lines.append("Data: %s %s%s (built %s)" % (info.get("dataset", ""), v,
                     ", entity pages %s" % info["ep_version"] if info.get("ep_version") else "",
                     info.get("built", "")[:10]))
    elif vs:
        lines.append("Data: %s (built %s)" % (", ".join("%s %s" % kv for kv in vs.items()), info.get("built", "")[:10]))
    lines += ["", "Sources, licences and credits: about/index.html.", ""]
    if more:
        lines += [more, ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
