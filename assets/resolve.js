/* resolve/?iri=…: a rujen IRI or the IRI of its entity page to the article here (resolve.json maps entity pages). */
(function () {
  "use strict";
  var msg = document.getElementById("rj-resolve-msg");
  var iri = new URLSearchParams(location.search).get("iri") || "";
  var D = /^https?:\/\/(data\.judaicalink\.org|mannheim\.judaicalink\.org)\/data\//;
  var local = iri.replace(D, "").replace(/^\/data\//, "");
  function fail() { msg.textContent = "No article of the encyclopedia for " + (iri || "(no iri given)") + "."; }
  if (local.indexOf("rujen/") === 0 && local.indexOf("/", 6) < 0) {
    location.replace(RJ.href(local.slice(6)));
  } else if (local.indexOf("ep/") === 0) {
    fetch(document.body.dataset.resolve).then(function (r) { return r.json(); }).then(function (m) {
      if (m[local]) location.replace(RJ.href(m[local])); else fail();
    }, fail);
  } else fail();
})();
