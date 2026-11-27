/* Search over the headings (Russian, transliterated, translated, alternative names): on the search page with
   ?q= and a filter by kind, and as live results under the search box of the start page. */
(function () {
  "use strict";
  var input = document.getElementById("rj-q");
  if (!input) return;
  var live = document.getElementById("rj-live"), list = document.getElementById("rj-results"),
    count = document.getElementById("rj-count"), page = !!list;

  function search(rows, q, kind) {
    var f = RJ.fold(q);
    if (!f) return [];
    var words = f.split(" "), out = [];
    rows.forEach(function (r) {
      if (kind && r[3] !== kind.slice(0, 2)) return;
      var keys = r[5], score = 0;
      for (var i = 0; i < words.length; i++) {
        var w = words[i], at = keys.indexOf(w);
        if (at < 0) return;
        score += at === 0 ? 3 : keys.charAt(at - 1) === " " ? 2 : 1;
      }
      if (keys.indexOf(f) === 0) score += 5;
      out.push([score, r]);
    });
    out.sort(function (a, b) { return b[0] - a[0] || (a[1][1] < b[1][1] ? -1 : 1); });
    return out.map(function (x) { return x[1]; });
  }

  function item(r) {
    return '<li class="rj-it rj-k-' + (r[3] === "pe" ? "person" : "place") + '"><a href="' + RJ.href(r[0]) +
      '"><span lang="ru">' + RJ.esc(r[1]) + "</span></a>" + (r[4] ? ' <span class="rj-life">' + RJ.esc(r[4]) + "</span>" : "") +
      '<span class="rj-tl">' + RJ.esc(r[2]) + "</span></li>";
  }

  function kind() {
    var k = document.querySelector('input[name="k"]:checked');
    return k ? k.value : "";
  }

  function run() {
    var q = input.value;
    RJ.index().then(function (rows) {
      var res = search(rows, q, kind());
      if (page) {
        list.innerHTML = res.slice(0, 300).map(item).join("");
        count.textContent = q.trim() ? res.length + (res.length === 1 ? " article" : " articles") +
          (res.length > 300 ? ", the first 300 shown" : "") : "";
        var u = new URL(location.href);
        if (q.trim()) u.searchParams.set("q", q); else u.searchParams.delete("q");
        if (kind()) u.searchParams.set("k", kind()); else u.searchParams.delete("k");
        try { history.replaceState(null, "", u); } catch (e) { /* not from disk in every browser */ }
      } else {
        live.hidden = !q.trim();
        live.innerHTML = res.length ? '<ul class="rj-list">' + res.slice(0, 8).map(item).join("") + "</ul>" +
          (res.length > 8 ? '<a class="rj-more" href="' + RJ.base + "search/?q=" + encodeURIComponent(q) + '">All ' +
            res.length + " results →</a>" : "") : '<p class="rj-meta">Nothing found.</p>';
      }
    });
  }

  var t;
  input.addEventListener("input", function () { clearTimeout(t); t = setTimeout(run, 120); });
  input.form.addEventListener("submit", function (e) {
    if (page) { e.preventDefault(); run(); }
  });
  document.querySelectorAll('input[name="k"]').forEach(function (r) { r.addEventListener("change", run); });
  if (page) {
    var p = new URLSearchParams(location.search);
    input.value = p.get("q") || "";
    var k = document.querySelector('input[name="k"][value="' + (p.get("k") || "") + '"]');
    if (k) k.checked = true;
    if (input.value) run();
  } else {
    RJ.index();   /* load early, so the first keystroke answers at once */
  }
})();
