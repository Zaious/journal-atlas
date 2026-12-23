// The filter on /journals/ and /zh-hant/journals/. The list is already in the page; this only hides
// rows. Nothing is sent anywhere and nothing is stored.
(function () {
  "use strict";
  var form = document.getElementById("index-filter");
  if (!form) return;
  var fold = function (s) {
    return s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/&/g, " and ").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  };
  var el = function (id) { return document.getElementById(id); };
  var zh = document.documentElement.lang.indexOf("zh") === 0;
  var han = /\p{Script=Han}/u; // Chinese has no spaces, so a word may start anywhere in it
  // The address holds the name too, and stays as it is when a browser translates the page.
  var rows = Array.prototype.map.call(document.querySelectorAll(".entry-list > li"), function (li) {
    var a = li.querySelector("a");
    return {
      li: li,
      text: fold(a.textContent + " " + a.getAttribute("href").split("/").slice(-2)[0] + " " + (li.dataset.k || "")),
      tier: li.dataset.t,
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
      var ok = words.every(function (w) { return (" " + r.text).indexOf((han.test(w) ? "" : " ") + w) >= 0; }) &&
        (!tier || r.tier === tier) &&
        (!type || (type === "c") === r.conference) &&
        (!lang || r.languages.indexOf(lang) >= 0);
      r.li.hidden = !ok;
      if (ok) shown++;
    });
    sections.forEach(function (s) { s.hidden = !s.querySelector(".entry-list > li:not([hidden])"); });
    if (nav) nav.hidden = Boolean(active);
    el("index-count").textContent = !active
      ? ""
      : zh
      ? rows.length + " 個條目中有 " + shown + " 個符合" + (lang ? "。只有部分條目查過投稿語言，其他的也可能收" : "") + "。"
      : shown + " of " + rows.length + " venues" + (lang ? ". Languages are recorded for some venues only, so others may qualify" : "") + ".";
  }
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  form.addEventListener("input", apply);
  form.addEventListener("change", apply);
  form.hidden = false;
  apply(); // a browser may restore the box on Back
})();
