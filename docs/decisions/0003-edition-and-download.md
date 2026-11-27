# 0003 An edition with the dock and a download

Date: 2026-11-27. Status: accepted.

The encyclopedia is an edition on the platform (judaicalink-mannheim decision 0011): a preserved source in a design of
its own, fully static.

- Pages include `/kit/1/dock.html` (the platform's dock) instead of the bar; the texts call it "A JudaicaLink edition".
- `build.py` writes `dist/download/encyclopedia-of-russian-jewry.zip` (`tools/portable.py`): the whole edition, working
  opened from disk (search and maps included), with a README; linked from About. The resolver is left out (its links
  go online). About 57 MB, part of every deployment.
- `tools/portable.py` and `tools/portable.js` are the same files in every edition; a change goes into all of them.
