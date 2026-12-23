// Open calls for papers. On /calls/ it filters the list that is already in the
// page and hides what has expired since the page was built. There and in the
// home page's results it makes the calendar file for a deadline. Nothing is
// sent anywhere and nothing is stored.
(function () {
  "use strict";
  if (window.__calls) return;
  window.__calls = true;

  var iso = function (d) {
    var two = function (n) { return (n < 10 ? "0" : "") + n; };
    return d.getFullYear() + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate());
  };

  // ---------- the calendar file ----------
  var BS = String.fromCharCode(92), CRLF = String.fromCharCode(13, 10);
  var escaped = function (s) {
    return s.split(BS).join(BS + BS).replace(/[;,]/g, function (c) { return BS + c; }).replace(/[\r\n]+/g, " ");
  };
  // RFC 5545: no line longer than 75 octets, the space of a continued one included.
  var fold = function (line) {
    var size = 0;
    return Array.from(line).map(function (c) {
      var bytes = new TextEncoder().encode(c).length, next = size + bytes > 75;
      size = next ? 1 + bytes : size + bytes;
      return (next ? CRLF + " " : "") + c;
    }).join("");
  };
  function calendar(b) {
    var day = b.dataset.date, next = new Date(day + "T12:00:00");
    next.setDate(next.getDate() + 1);
    var flat = function (d) { return d.replace(/-/g, ""); };
    return [
      "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Journal Atlas//Calls//EN", "BEGIN:VEVENT",
      "UID:" + b.dataset.ics + "@journal-atlas.chroniclecore.com",
      "DTSTAMP:" + new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, ""),
      "DTSTART;VALUE=DATE:" + flat(day), "DTEND;VALUE=DATE:" + flat(iso(next)),
      "SUMMARY:" + escaped(b.dataset.title), "DESCRIPTION:" + escaped(b.dataset.note + " " + b.dataset.url),
      "URL:" + b.dataset.url, "TRANSP:TRANSPARENT",
      "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + escaped(b.dataset.title), "TRIGGER:-P7D", "END:VALARM",
      "END:VEVENT", "END:VCALENDAR", ""
    ].map(fold).join(CRLF);
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("button[data-ics]");
    if (!b) return;
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([calendar(b)], { type: "text/calendar;charset=utf-8" }));
    a.download = b.dataset.ics + ".ics";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 10000);
  });

  // ---------- the filter on /calls/ ----------
  var form = document.getElementById("calls-filter");
  if (!form) return;
  var el = function (id) { return document.getElementById(id); };
  var FIELDS = ["q", "kind", "within", "field", "publisher"], CHECKS = ["nofee", "noban"];
  var now = iso(new Date());
  var plain = function (s) { return s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); };
  var rows = Array.prototype.filter.call(document.querySelectorAll(".call-list > li"), function (li) {
    if (li.dataset.d >= now) return true;
    // An entry can record later dates in its text; only the "next" one is over.
    if ("entry" in li.dataset) {
      li.querySelector(".call-deadline").hidden = true;
      li.querySelector(".call-ics").hidden = true;
      return true;
    }
    li.remove();
    return false;
  }).map(function (li) { return { li: li, text: plain(li.textContent) }; });
  var all = rows.length;
  document.querySelectorAll("[data-left]").forEach(function (s) {
    var days = Math.round((Date.parse(s.dataset.left) - Date.parse(now)) / 86400000);
    if (s !== form && days >= 0) s.textContent = form.dataset.left.replace("{n}", days).replace(/^\(1 days/, "(1 day");
  });
  function apply() {
    var words = plain(el("calls-q").value).split(/\s+/).filter(Boolean);
    var kind = el("calls-kind").value, field = el("calls-field").value, house = el("calls-publisher").value, within = Number(el("calls-within").value);
    var last = "9999";
    if (within) {
      var d = new Date();
      d.setDate(d.getDate() + within);
      last = iso(d);
    }
    var shown = 0;
    rows.forEach(function (r) {
      var ok = words.every(function (w) { return r.text.indexOf(w) >= 0; }) &&
        (!kind || r.li.dataset.k === kind) && r.li.dataset.d <= last && (!field || r.li.dataset.f === field) &&
        (!house || r.li.dataset.p === house) && (!el("calls-nofee").checked || r.li.dataset.pay === "no") &&
        (!el("calls-noban").checked || r.li.dataset.ai !== "banned");
      r.li.hidden = !ok;
      if (ok) shown++;
    });
    el("calls-count").textContent = form.dataset.count.replace("{n}", shown).replace("{all}", all);
    ["special-issues", "conferences", "from-sites"].forEach(function (id) {
      var note = el(id).nextElementSibling, list = note.tagName === "UL" ? note : note.nextElementSibling;
      el(id).hidden = note.hidden = !list.querySelector("li:not([hidden])");
    });
    el("calls-none").hidden = shown > 0;
    var query = new URLSearchParams();
    FIELDS.forEach(function (f) { if (el("calls-" + f).value) query.set(f, el("calls-" + f).value); });
    CHECKS.forEach(function (f) { if (el("calls-" + f).checked) query.set(f, "1"); });
    history.replaceState(null, "", location.pathname + (String(query) ? "?" + query : "") + location.hash);
  }
  var asked = new URLSearchParams(location.search);
  FIELDS.forEach(function (f) { if (asked.has(f)) el("calls-" + f).value = asked.get(f); });
  CHECKS.forEach(function (f) { el("calls-" + f).checked = asked.get(f) === "1"; });
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  form.addEventListener("input", apply);
  form.addEventListener("change", apply);
  form.hidden = false;
  apply();
})();
