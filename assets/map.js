/* The map component: every <div class="rj-mapbox"> becomes a map of all places (assets/places.json, loaded once),
   with pan and zoom (drag, wheel, pinch, buttons), names of the places once zoomed in, a popup for a place, and a
   button that expands a small map to the whole window. Attributes of the box:
     data-view="x y w h"   the first view, in the units of the base map (rj/maps.py)
     data-at="<name>"      the place of the page: drawn in the accent colour, always named
     data-big              the map page: no expand button, buttons for the views "Europe" and "All", #<name> in the URL */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg", data = null;
  var boxes = document.querySelectorAll(".rj-mapbox");
  if (!boxes.length) return;

  function places() {
    if (!data) data = fetch(document.body.dataset.places).then(function (r) { return r.json(); });
    return data;
  }
  function el(name, attrs, parent) {
    var e = document.createElementNS(NS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function button(bar, label, aria, fn) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    if (aria) b.setAttribute("aria-label", aria);
    b.addEventListener("click", fn);
    bar.appendChild(b);
    return b;
  }

  boxes.forEach(function (box) {
    places().then(function (P) { make(box, P); });
  });

  function make(box, P) {
    var big = box.hasAttribute("data-big"), at = box.dataset.at || "";
    var full = [0, 0, P.width, P.height], start = box.dataset.view.split(" ").map(Number), vb = start.slice();
    var pts = P.places, here = -1;
    box.textContent = "";
    var svg = el("svg", { "class": "rj-map", role: "img", "aria-label": box.dataset.label || "Map of the places",
                          preserveAspectRatio: "xMidYMid meet" }, box);
    el("rect", { "class": "rj-sea", x: -2000, y: -2000, width: P.width + 4000, height: P.height + 4000 }, svg);
    ["land", "lakes", "rivers"].forEach(function (p) {
      el("use", { href: P.basemap + "#" + p, "class": "rj-" + p }, svg);
    });
    var g = el("g", { "class": "rj-pts" }, svg), circles = [];
    pts.forEach(function (p, i) {
      if (p[0] === at) here = i;
      circles.push(el("circle", { "class": "rj-pt", cx: p[3], cy: p[4], "data-i": i }, g));
    });
    var lg = el("g", { "class": "rj-lbls", "aria-hidden": "true" }, svg);
    var hg = el("g", {}, svg), hc = null, ht = null;
    if (here >= 0) {
      hc = el("circle", { "class": "rj-pt rj-here", cx: pts[here][3], cy: pts[here][4], "data-i": here }, hg);
      ht = el("text", { "class": "rj-lbl", lang: "ru" }, hg);
      ht.textContent = pts[here][1];
    }
    var sel = el("circle", { "class": "rj-pt rj-sel" }, hg);
    sel.style.display = "none";

    var bar = document.createElement("div");
    bar.className = "rj-mapbar";
    box.appendChild(bar);
    var pop = document.createElement("div");
    pop.className = "rj-pop";
    pop.hidden = true;
    box.appendChild(pop);

    /* --- view ------------------------------------------------------------------------------------------- */
    var px = 1, queued = false;
    function apply() {
      svg.setAttribute("viewBox", vb.join(" "));
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () {
        queued = false;
        var w = svg.getBoundingClientRect().width || 300;
        px = Math.max(vb[2] / w, vb[3] / (svg.getBoundingClientRect().height || 200));   /* units per pixel */
        var k = vb[2] / start[2];
        var rpx = Math.max(2.4, Math.min(5.5, (big ? 3.2 : 2.8) * Math.pow(1 / Math.max(k, 0.02), 0.3)));
        svg.style.setProperty("--r", (rpx * px).toFixed(4) + "px");
        svg.style.setProperty("--sw", px.toFixed(4) + "px");
        if (hc) {
          var fs = 13 * px;
          ht.setAttribute("x", +pts[here][3] + rpx * 2.6 * px);
          ht.setAttribute("y", +pts[here][4] + fs * 0.35);
          ht.setAttribute("font-size", fs.toFixed(4));
          ht.setAttribute("stroke-width", (fs * 0.28).toFixed(4));
        }
        labels(rpx);
      });
    }
    function labels(rpx) {   /* names of the places in view, where they do not overlap */
      lg.textContent = "";
      var fs = 12 * px, n = 0, placed = [];
      if (ht) {
        var hx = +pts[here][3], hy = +pts[here][4];
        placed.push([hx, hy - fs * 0.6, hx + rpx * 2.6 * px + pts[here][1].length * fs * 0.62 * 13 / 12, hy + fs * 0.6]);
      }
      var inView = [];
      for (var i = 0; i < pts.length; i++) {
        var x = pts[i][3], y = pts[i][4];
        if (i !== here && x >= vb[0] && x <= vb[0] + vb[2] && y >= vb[1] && y <= vb[1] + vb[3]) inView.push(i);
      }
      /* places.json lists the places by the length of their articles: the important ones are named first */
      for (var j = 0; j < inView.length && n < 200; j++) {
        var p = pts[inView[j]], w = p[1].length * fs * 0.62;
        var b = [p[3] + rpx * px * 1.6, p[4] - fs * 0.55, p[3] + rpx * px * 1.6 + w, p[4] + fs * 0.55];
        if (placed.some(function (q) { return !(b[2] < q[0] || b[0] > q[2] || b[3] < q[1] || b[1] > q[3]); })) continue;
        placed.push(b);
        var t = el("text", { x: b[0], y: p[4] + fs * 0.35, "font-size": fs.toFixed(4), "class": "rj-lbl rj-lbl-s",
                             "stroke-width": (fs * 0.25).toFixed(4), lang: "ru" }, lg);
        t.textContent = p[1];
        n++;
      }
    }
    function toSvg(x, y) {
      var b = svg.getBoundingClientRect(), s = Math.max(vb[2] / b.width, vb[3] / b.height);
      var ox = (b.width * s - vb[2]) / 2, oy = (b.height * s - vb[3]) / 2;
      return [vb[0] - ox + (x - b.left) * s, vb[1] - oy + (y - b.top) * s, s];
    }
    function zoom(f, cx, cy) {
      var w = Math.min(full[2] * 1.2, Math.max(full[2] / 600, vb[2] * f)), k = w / vb[2];
      if (cx === undefined) { cx = vb[0] + vb[2] / 2; cy = vb[1] + vb[3] / 2; }
      vb = [cx - (cx - vb[0]) * k, cy - (cy - vb[1]) * k, vb[2] * k, vb[3] * k];
      apply();
    }
    function centre(i, w) {
      var x = +pts[i][3], y = +pts[i][4];
      w = w || vb[2];
      var h = w * vb[3] / vb[2];
      vb = [x - w / 2, y - h / 2, w, h];
      apply();
    }

    /* --- input ------------------------------------------------------------------------------------------ */
    svg.addEventListener("wheel", function (e) {
      if (!big && !box.classList.contains("rj-expanded") && !e.ctrlKey && !box.dataset.active) return;  /* let the page scroll */
      e.preventDefault();
      var p = toSvg(e.clientX, e.clientY);
      zoom(Math.pow(1.0015, e.deltaY), p[0], p[1]);
    }, { passive: false });
    box.addEventListener("pointerdown", function () { box.dataset.active = ""; });   /* small maps: wheel zooms after a click */
    box.addEventListener("pointerleave", function () { delete box.dataset.active; });

    var drag = null, moved = false, touches = {};
    svg.addEventListener("pointerdown", function (e) {
      touches[e.pointerId] = [e.clientX, e.clientY];
      drag = { x: e.clientX, y: e.clientY, vb: vb.slice() };
      moved = false;
      svg.setPointerCapture(e.pointerId);
    });
    svg.addEventListener("pointermove", function (e) {
      if (!drag) return;
      var ids = Object.keys(touches);
      if (ids.length === 2) {   /* pinch */
        var a = touches[ids[0]], b = touches[ids[1]], d0 = Math.hypot(a[0] - b[0], a[1] - b[1]);
        touches[e.pointerId] = [e.clientX, e.clientY];
        a = touches[ids[0]]; b = touches[ids[1]];
        var d1 = Math.hypot(a[0] - b[0], a[1] - b[1]), p = toSvg((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
        if (d0 && d1) zoom(d0 / d1, p[0], p[1]);
        moved = true;
        return;
      }
      var s = toSvg(0, 0)[2], dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) moved = true;
      if (!moved) return;
      svg.classList.add("rj-drag");
      vb = [drag.vb[0] - dx * s, drag.vb[1] - dy * s, vb[2], vb[3]];
      apply();
    });
    function up(e) {
      delete touches[e.pointerId];
      drag = null;
      svg.classList.remove("rj-drag");
    }
    svg.addEventListener("pointerup", up);
    svg.addEventListener("pointercancel", up);

    function select(i) {
      var p = pts[i];
      sel.setAttribute("cx", p[3]);
      sel.setAttribute("cy", p[4]);
      sel.style.display = i === here ? "none" : "";
      pop.innerHTML = '<a href="' + RJ.href(p[0]) + '" lang="ru">' + RJ.esc(p[1]) + '</a><div class="rj-tl">' +
        RJ.esc(p[2]) + "</div>";
      pop.hidden = false;
      var c = (i === here ? hc : circles[i]).getBoundingClientRect(), w = box.getBoundingClientRect();
      pop.style.left = Math.min(w.width - pop.offsetWidth - 8, Math.max(8, c.left - w.left + 14)) + "px";
      pop.style.top = Math.min(w.height - pop.offsetHeight - 8, Math.max(8, c.top - w.top - 12)) + "px";
      if (big) try { history.replaceState(null, "", "#" + p[0]); } catch (e) { /* not from disk in every browser */ }
    }
    svg.addEventListener("click", function (e) {
      if (moved) return;
      var i = e.target.getAttribute && e.target.getAttribute("data-i");
      if (i !== null && i !== undefined && i !== "") select(+i);
      else { pop.hidden = true; sel.style.display = "none"; }
    });

    /* --- buttons ---------------------------------------------------------------------------------------- */
    button(bar, "+", "Zoom in", function () { zoom(1 / 1.6); });
    button(bar, "−", "Zoom out", function () { zoom(1.6); });
    if (big) {
      button(bar, "Europe", "", function () { vb = start.slice(); apply(); });
      button(bar, "All", "", function () { vb = full.slice(); apply(); });
    } else {
      var ex = button(bar, "⤢", "Expand the map", function () { expand(!box.classList.contains("rj-expanded")); });
      ex.className = "rj-expand";
    }
    function expand(on) {   /* keep the centre and the scale: the large map shows more around it */
      var c = [vb[0] + vb[2] / 2, vb[1] + vb[3] / 2], b0 = svg.getBoundingClientRect();
      var upp = Math.max(vb[2] / b0.width, vb[3] / b0.height);
      box.classList.toggle("rj-expanded", on);
      document.documentElement.classList.toggle("rj-noscroll", on);
      ex.textContent = on ? "✕" : "⤢";
      ex.setAttribute("aria-label", on ? "Close the large map" : "Expand the map");
      pop.hidden = true;
      var b = svg.getBoundingClientRect(), nw = upp * b.width, nh = upp * b.height;
      vb = [c[0] - nw / 2, c[1] - nh / 2, nw, nh];
      apply();
    }
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && box.classList.contains("rj-expanded")) expand(false);
    });
    if (!big) {
      var link = document.createElement("a");
      link.className = "rj-maplink";
      link.href = RJ.base + "map/" + (at ? "#" + at : "");
      link.textContent = "Map page →";
      bar.appendChild(link);
    }

    apply();
    if (big && location.hash.length > 1) {
      var want = decodeURIComponent(location.hash.slice(1));
      for (var i = 0; i < pts.length; i++) {
        if (pts[i][0] === want) {
          centre(i, start[2] / 5);
          requestAnimationFrame(function (i) { return function () { requestAnimationFrame(function () { select(i); }); }; }(i));
          break;
        }
      }
    }
  }
})();
