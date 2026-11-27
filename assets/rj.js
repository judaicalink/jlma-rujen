/* Shared by every page: the index of the articles (loaded once, on demand) and the random article. */
(function () {
  "use strict";
  var body = document.body, base = body.dataset.base, idx = null;
  window.RJ = {
    base: base,
    index: function () {
      if (!idx) idx = fetch(body.dataset.index).then(function (r) { return r.json(); });
      return idx;
    },
    fold: function (s) {
      return (s || "").toLowerCase().replace(/ё/g, "е").replace(/й/g, "и").normalize("NFKD")
        .replace(/[̀-ͯ]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
    },
    esc: function (s) {
      return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
    },
    href: function (slug) { return base + "a/" + encodeURIComponent(slug) + "/" + (window.JL_INDEX || ""); }   /* JL_INDEX: the download, opened from disk */
  };
  var rnd = document.getElementById("rj-random");
  if (rnd) rnd.addEventListener("click", function () {
    RJ.index().then(function (rows) {
      var good = rows.filter(function (r) { return r[6]; });
      var r = good[Math.floor(Math.random() * good.length)];
      location.href = RJ.href(r[0]);
    });
  });
})();
