/* The language of an article: Russian, English, German or Russian and English side by side; remembered. */
(function () {
  "use strict";
  var texts = document.querySelector(".rj-texts"), buttons = document.querySelectorAll(".rj-tabs button");
  if (!texts) return;
  var saved = null;
  try { saved = localStorage.getItem("rj-view"); } catch (e) { /* no storage */ }
  function show(v, keep) {
    texts.dataset.view = v;
    buttons.forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.view === v ? "true" : "false"); });
    if (keep) try { localStorage.setItem("rj-view", v); } catch (e) { /* no storage */ }
  }
  buttons.forEach(function (b) { b.addEventListener("click", function () { show(b.dataset.view, true); }); });
  function ok(v) { var b = document.querySelector('.rj-tabs button[data-view="' + v + '"]'); return b && !b.disabled; }
  show(ok(saved) ? saved : ok("both") ? "both" : "ru", false);
})();
