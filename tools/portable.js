/* The download of an edition, opened from disk (file://): what the web server does otherwise.
   - fetch() of the edition's .json and .svg files loads <file>.js instead (a script may load from disk, fetch may not);
   - <use href="…basemap.svg#land"> gets the symbols of that file into the page (no external SVG from disk);
   - links to a folder go to its index.html, and absolute paths of the edition (base) become paths in the download.
   Written once for the editions (tools/portable.js in each of them); does nothing when the page comes from a server. */
(function () {
  "use strict";
  if (location.protocol !== "file:") return;
  var meta = function (n) { var m = document.querySelector('meta[name="' + n + '"]'); return m ? m.content : ""; };
  var BASE = meta("jl-base"), ROOT = new URL(meta("jl-root") || "./", location.href).href, ONLINE = meta("jl-online");
  window.JL_INDEX = "index.html";

  /* an URL of the edition as a file of the download; null if it is not in the download */
  function local(u) {
    if (BASE && u.indexOf(BASE) === 0) u = ROOT + u.slice(BASE.length);
    else if (u.charAt(0) === "/" && u.charAt(1) !== "/") return ONLINE ? ONLINE + u : null;
    return new URL(u, location.href);
  }

  var got = {};
  window.JLP = function (data) { got[document.currentScript.src] = data; };
  function load(url) {
    url.search = ""; url.hash = "";
    var src = url.href + ".js";
    return new Promise(function (ok, fail) {
      var s = document.createElement("script");
      s.src = src;
      s.onload = function () { ok(got[src]); delete got[src]; s.remove(); };
      s.onerror = function () { fail(new TypeError("not in the download: " + url.pathname)); };
      document.head.appendChild(s);
    });
  }
  var net = window.fetch;
  window.fetch = function (u) {
    var url = typeof u === "string" ? local(u) : null;
    if (url && url.protocol === "file:" && /\.(json|svg)$/.test(url.pathname)) {
      return load(url).then(function (d) {
        return { ok: true, status: 200,
                 json: function () { return Promise.resolve(typeof d === "string" ? JSON.parse(d) : d); },
                 text: function () { return Promise.resolve(typeof d === "string" ? d : JSON.stringify(d)); } };
      });
    }
    return net.apply(this, arguments);
  };

  /* the SVG files used by <use>: their symbols once into the page */
  var svgs = {};
  function symbols(file) {
    if (!svgs[file]) svgs[file] = load(new URL(file)).then(function (text) {
      var box = document.createElement("div");
      box.setAttribute("aria-hidden", "true");
      box.style.cssText = "position:absolute;width:0;height:0;overflow:hidden";
      box.innerHTML = text;
      document.body.appendChild(box);
    });
    return svgs[file];
  }
  function fixUse(el) {
    var h = el.getAttribute("href") || el.getAttribute("xlink:href") || "";
    var i = h.indexOf(".svg#");
    if (i < 0) return;
    var url = local(h.slice(0, i + 4));
    if (!url || url.protocol !== "file:") return;
    var id = h.slice(i + 5);
    symbols(url.href).then(function () { el.setAttribute("href", "#" + id); el.removeAttribute("xlink:href"); });
  }
  function fixLink(a) {
    var h = a.getAttribute("href");
    if (!h || h.charAt(0) === "#" || /^[a-z]+:/i.test(h)) return;
    var url = local(h);
    if (!url) return;
    if (typeof url === "string") { a.setAttribute("href", url); return; }   /* also the <a> of SVG */
    if (url.protocol === "file:" && /\/$/.test(url.pathname)) url.pathname += "index.html";
    a.setAttribute("href", url.href);
  }
  function fix(root) {
    if (root.nodeType !== 1) return;
    if (root.matches("a[href]")) fixLink(root); else if (root.matches("use")) fixUse(root);
    root.querySelectorAll("a[href]").forEach(fixLink);
    root.querySelectorAll("use").forEach(fixUse);
  }
  new MutationObserver(function (ms) {
    ms.forEach(function (m) {
      if (m.type === "attributes") fix(m.target); else m.addedNodes.forEach(fix);
    });
  }).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ["href"] });
  document.addEventListener("DOMContentLoaded", function () { fix(document.body); });
})();
