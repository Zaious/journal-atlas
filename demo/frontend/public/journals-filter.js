// The filter on /journals/. The list is already in the page; this only hides
// rows. Nothing is sent anywhere and nothing is stored.
(function () {
  "use strict";
  var form = document.getElementById("index-filter");
  if (!form) return;
  var fold = function (s) {
    return s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/&/g, " and ").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  };
  var el = function (id) { return document.getElementById(id); };
  var rows = Array.prototype.map.call(document.querySelectorAll(".entry-list > li"), function (li) {
    return {
      li: li,
      text: fold(li.querySelector("a").textContent + " " + (li.dataset.k || "")),
      tier: li.textContent,
      conference: li.dataset.c !== undefined,
      languages: li.dataset.l || ""
    };
  });
  var sections = document.querySelectorAll(".journals-index section[id]");
  var nav = document.querySelector(".journals-index nav");
  function apply() {
    var words = fold(el("index-q").value).split(" ").filter(Boolean);
    var tier = el("index-tier").value, type = el("index-type").value, lang = el("index-lang").value;
    var active = words.length > 0 || tier || type || lang;
    var shown = 0;
    rows.forEach(function (r) {
      var ok = words.every(function (w) { return (" " + r.text).indexOf(" " + w) >= 0; }) &&
        (!tier || r.tier.indexOf(tier) >= 0) &&
        (!type || (type === "c") === r.conference) &&
        (!lang || r.languages.indexOf(lang) >= 0);
      r.li.hidden = !ok;
      if (ok) shown++;
    });
    sections.forEach(function (s) { s.hidden = !s.querySelector(".entry-list > li:not([hidden])"); });
    if (nav) nav.hidden = Boolean(active);
    el("index-count").textContent = active
      ? shown + " of " + rows.length + " venues" + (lang ? ". Languages are recorded for some venues only, so others may qualify" : "") + "."
      : "";
  }
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  form.addEventListener("input", apply);
  form.addEventListener("change", apply);
  form.hidden = false;
  apply(); // a browser may restore the box on Back
})();
