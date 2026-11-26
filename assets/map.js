/* The map page: pan and zoom by changing the viewBox, a popup for a place, #<name> opens the map at a place. */
(function () {
  "use strict";
  var svg = document.querySelector("svg.rj-big");
  if (!svg) return;
  var pop = document.querySelector(".rj-pop"), wrap = svg.parentNode, pts = svg.querySelector(".rj-pts");
  var full = svg.dataset.full.split(" ").map(Number), start = svg.getAttribute("viewBox").split(" ").map(Number);
  var vb = start.slice(), r0 = parseFloat(pts.dataset.r), circles = pts.querySelectorAll("circle");

  function apply() {
    svg.setAttribute("viewBox", vb.join(" "));
    var k = vb[2] / start[2];
    var r = (r0 * Math.pow(k, 0.8)).toFixed(3);
    circles.forEach(function (c) { c.setAttribute("r", c.classList.contains("rj-sel") ? r * 1.8 : r); });
    labels(k);
  }
  var lg = document.createElementNS("http://www.w3.org/2000/svg", "g");
  lg.setAttribute("class", "rj-lbls");
  lg.setAttribute("aria-hidden", "true");
  svg.appendChild(lg);
  function labels(k) {   /* names of the places in view, once the map is zoomed in far enough */
    lg.textContent = "";
    if (k > 0.25) return;
    var fs = 12 * vb[2] / svg.getBoundingClientRect().width, n = 0, placed = [];
    for (var i = 0; i < circles.length && n < 250; i++) {
      var c = circles[i], x = +c.getAttribute("cx"), y = +c.getAttribute("cy");
      if (x < vb[0] || x > vb[0] + vb[2] || y < vb[1] || y > vb[1] + vb[3]) continue;
      var name = c.querySelector("title").textContent, w = name.length * fs * 0.62;
      var box = [x + fs * 0.6, y - fs * 0.5, x + fs * 0.6 + w, y + fs * 0.5];
      if (placed.some(function (p) { return !(box[2] < p[0] || box[0] > p[2] || box[3] < p[1] || box[1] > p[3]); })) continue;
      placed.push(box);
      var t = document.createElementNS("http://www.w3.org/2000/svg", "text");
      t.setAttribute("x", box[0]); t.setAttribute("y", y + fs * 0.35);
      t.setAttribute("font-size", fs.toFixed(3)); t.setAttribute("class", "rj-lbl rj-lbl-s");
      t.setAttribute("stroke-width", (fs * 0.25).toFixed(3));
      t.textContent = name;
      lg.appendChild(t);
      n++;
    }
  }
  function toSvg(x, y) {
    var b = svg.getBoundingClientRect(), s = Math.max(vb[2] / b.width, vb[3] / b.height);
    var ox = (b.width * s - vb[2]) / 2, oy = (b.height * s - vb[3]) / 2;
    return [vb[0] - ox + (x - b.left) * s, vb[1] - oy + (y - b.top) * s, s];
  }
  function zoom(f, cx, cy) {
    var w = Math.min(full[2] * 1.2, Math.max(full[2] / 400, vb[2] * f)), k = w / vb[2];
    if (cx === undefined) { cx = vb[0] + vb[2] / 2; cy = vb[1] + vb[3] / 2; }
    vb = [cx - (cx - vb[0]) * k, cy - (cy - vb[1]) * k, vb[2] * k, vb[3] * k];
    apply();
  }
  svg.addEventListener("wheel", function (e) {
    e.preventDefault();
    var p = toSvg(e.clientX, e.clientY);
    zoom(Math.pow(1.0015, e.deltaY), p[0], p[1]);
  }, { passive: false });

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

  function select(a) {
    circles.forEach(function (c) { c.classList.remove("rj-sel"); });
    var c = a.querySelector("circle");
    c.classList.add("rj-sel");
    apply();
    var slug = decodeURIComponent(a.getAttribute("href").replace(RJ.base + "a/", "").replace(/\/$/, ""));
    var title = c.querySelector("title").textContent;
    RJ.index().then(function (rows) {
      var row = rows.find(function (r) { return r[0] === slug; });
      pop.innerHTML = '<a href="' + a.getAttribute("href") + '" lang="ru">' + RJ.esc(title) + "</a>" +
        (row ? '<div class="rj-tl">' + RJ.esc(row[2]) + "</div>" : "");
      var b = c.getBoundingClientRect(), w = wrap.getBoundingClientRect();
      pop.style.left = Math.min(w.width - 200, Math.max(8, b.left - w.left + 12)) + "px";
      pop.style.top = Math.max(8, b.top - w.top - 10) + "px";
      pop.hidden = false;
    });
    history.replaceState(null, "", "#" + slug);
  }
  pts.addEventListener("click", function (e) {
    var a = e.target.closest("a");
    if (!a) return;
    e.preventDefault();
    if (!moved) select(a);
  });
  svg.addEventListener("click", function (e) { if (!e.target.closest("a") && !moved) pop.hidden = true; });

  wrap.querySelectorAll(".rj-mapbar button").forEach(function (b) {
    b.addEventListener("click", function () {
      var z = b.dataset.z;
      if (z === "in") zoom(1 / 1.6);
      else if (z === "out") zoom(1.6);
      else { vb = (z === "all" ? full : start).slice(); apply(); }
    });
  });

  apply();
  if (location.hash.length > 1) {
    var slug = decodeURIComponent(location.hash.slice(1));
    var a = pts.querySelector('a[href="' + RJ.base + "a/" + encodeURIComponent(slug).replace(/%2F/g, "/") + '/"]') ||
      Array.prototype.find.call(pts.querySelectorAll("a"), function (x) {
        return decodeURIComponent(x.getAttribute("href")) === RJ.base + "a/" + slug + "/";
      });
    if (a) {
      var c = a.querySelector("circle"), cx = +c.getAttribute("cx"), cy = +c.getAttribute("cy");
      vb = [cx - start[2] / 8, cy - start[3] / 8, start[2] / 4, start[3] / 4];
      apply();
      select(a);
    }
  }
})();
