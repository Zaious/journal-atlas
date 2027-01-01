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

  // ---------- the addresses to subscribe to ----------
  if (navigator.clipboard) document.querySelectorAll("button[data-copy]").forEach(function (b) {
    var label = b.textContent;
    b.hidden = false;
    b.addEventListener("click", function () {
      navigator.clipboard.writeText(b.dataset.copy).then(function () {
        b.textContent = b.dataset.copied;
        setTimeout(function () { b.textContent = label; }, 2000);
      });
    });
  });

  // ---------- the filter on /calls/ ----------
  var form = document.getElementById("calls-filter");
  if (!form) return;
  var el = function (id) { return document.getElementById(id); };
  var tabs = el("calls-tabs"), sections = { journals: el("journals"), conferences: el("conferences") };
  var FIELDS = ["q", "within", "publisher", "submit", "outcome"], CHECKS = ["nofee", "noban"], tab = "journals", area = "";
  // Every call is in the page; this many of those that fit are shown at first.
  var FIRST = 20, STEP = 40, limit = FIRST;
  // Of one journal two calls are shown in a list; the rest unfold under them.
  var EACH = 2, unfolded = {}, moved = false;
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
  }).map(function (li) { return { li: li, list: li.parentNode, tab: li.closest("section").id, text: plain(li.textContent) }; });
  document.querySelectorAll("[data-left]").forEach(function (s) {
    var days = Math.round((Date.parse(s.dataset.left) - Date.parse(now)) / 86400000);
    if (s !== form && days >= 0) s.textContent = days === 0 ? form.dataset.today : form.dataset.left.replace("{n}", days).replace(/^\(1 days/, "(1 day");
  });
  document.querySelectorAll("[data-until]").forEach(function (s) { s.hidden = s.dataset.until < now; });
  // A filter that belongs to the other tab is out of sight and does nothing.
  var value = function (f) {
    var input = el("calls-" + f), owner = input.closest("[data-only]");
    if (owner && owner.dataset.only !== tab) return "";
    return input.type === "checkbox" ? (input.checked ? "1" : "") : input.value;
  };
  // Shows what fits, up to the limit, and folds what one journal has beyond its
  // two. Returns how many calls are on the page or behind a button on it.
  function arrange() {
    document.querySelectorAll(".call-rest").forEach(function (li) { li.remove(); });
    if (moved) rows.forEach(function (r) { r.list.appendChild(r.li); });
    moved = false;
    var shown = 0, reached = 0, lists = [], groups = {};
    rows.forEach(function (r) {
      r.li.hidden = true;
      if (!r.fits) return;
      if (lists.indexOf(r.list) < 0) lists.push(r.list);
      var name = r.li.dataset.j, key = lists.indexOf(r.list) + " " + name;
      var g = name ? groups[key] = groups[key] || { name: name, n: 0, rest: [] } : null;
      if (g && g.n === EACH) return g.rest.push(r.li);
      if (g) { g.n++; g.last = r.li; }
      if (++shown > limit) return;
      r.li.hidden = false;
      reached++;
    });
    Object.keys(groups).forEach(function (key) {
      var g = groups[key], n = g.rest.length;
      if (!n || g.last.hidden) return;
      reached += n;
      var li = document.createElement("li"), b = document.createElement("button"), open = !!unfolded[key];
      li.className = "call-rest";
      b.type = "button";
      b.className = "secondary";
      b.dataset.key = key;
      b.setAttribute("aria-expanded", String(open));
      b.textContent = (open ? form.dataset.fold : form.dataset.rest).replace("{n}", n).replace("{journal}", function () { return g.name; });
      li.appendChild(b);
      g.last.after(li);
      if (!open) return;
      g.rest.forEach(function (row) { row.hidden = false; });
      li.after.apply(li, g.rest);
      moved = true;
    });
    return reached;
  }
  function apply() {
    var words = plain(value("q")).split(/\s+/).filter(Boolean), house = value("publisher"), submit = value("submit"), outcome = value("outcome");
    var free = value("nofee"), noban = value("noban"), within = Number(value("within")), last = "9999";
    if (within) {
      var d = new Date();
      d.setDate(d.getDate() + within);
      last = iso(d);
    }
    var inTab = { journals: 0, conferences: 0 }, inArea = { "": 0 };
    rows.forEach(function (r) {
      var d = r.li.dataset, ok = words.every(function (w) { return r.text.indexOf(w) >= 0; }) && d.d <= last;
      if (ok && r.tab === tab) ok = (!house || d.p === house) && (!submit || d.s === submit) && (!outcome || (d.o || "").split(" ").indexOf(outcome) >= 0) && (!free || d.pay === "free") && (!noban || !("noai" in d));
      if (ok && r.tab === tab) {
        inArea[""]++;
        inArea[d.a] = (inArea[d.a] || 0) + (d.a ? 1 : 0);
      }
      ok = ok && (!area || d.a === area);
      if (ok) inTab[r.tab]++;
      r.fits = ok && r.tab === tab;
    });
    var left = inTab[tab] - arrange();
    tabs.querySelectorAll("button").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.tab === tab));
      b.querySelector("span").textContent = inTab[b.dataset.tab];
    });
    form.querySelectorAll("[data-area]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.area === area));
      b.querySelector("span").textContent = inArea[b.dataset.area] || 0;
    });
    form.querySelectorAll("[data-only]").forEach(function (l) { l.hidden = l.dataset.only !== tab; });
    Object.keys(sections).forEach(function (name) {
      sections[name].hidden = name !== tab || !inTab[name];
      sections[name].querySelectorAll("div").forEach(function (part) { part.hidden = !part.querySelector("li.call:not([hidden])"); });
    });
    el("calls-count").textContent = form.dataset.count.replace("{n}", inTab[tab]);
    el("calls-none").hidden = inTab[tab] > 0;
    el("calls-none").querySelectorAll("[data-go]").forEach(function (b) {
      var n = inTab[b.dataset.go];
      b.hidden = b.dataset.go === tab || !n;
      b.textContent = (area && !words.length && !within ? b.dataset.inArea : b.dataset.inAny).replace("{n}", n);
    });
    el("calls-next").hidden = left <= 0;
    el("calls-next").textContent = el("calls-next").dataset.more.replace("{n}", left);
    var query = new URLSearchParams();
    if (tab !== "journals") query.set("kind", "conference");
    if (area) query.set("area", area);
    FIELDS.concat(CHECKS).forEach(function (f) { if (value(f)) query.set(f, value(f)); });
    history.replaceState(null, "", location.pathname + (String(query) ? "?" + query : "") + location.hash);
  }
  var asked = new URLSearchParams(location.search);
  FIELDS.forEach(function (f) { if (asked.has(f)) el("calls-" + f).value = asked.get(f); });
  CHECKS.forEach(function (f) { el("calls-" + f).checked = asked.get(f) === "1"; });
  if ((asked.get("kind") || "journal") !== "journal" || location.hash === "#conferences") tab = "conferences";
  if (form.querySelector('[data-area="' + (asked.get("area") || "").replace(/[^a-z-]/g, "") + '"]')) area = (asked.get("area") || "").replace(/[^a-z-]/g, "");
  function refilter() { limit = FIRST; unfolded = {}; apply(); }
  tabs.addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (b) { tab = b.dataset.tab; refilter(); }
  });
  // The area stays; the button that was pressed goes, so the focus moves to the tab.
  el("calls-none").addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.go) tab = b.dataset.go;
    else { form.reset(); area = ""; }
    refilter();
    tabs.querySelector('[data-tab="' + tab + '"]').focus();
  });
  el("calls-next").addEventListener("click", function () {
    var hidden = rows.filter(function (r) { return r.li.hidden; });
    limit += STEP;
    apply();
    var next = hidden.filter(function (r) { return !r.li.hidden; })[0];
    if (next) { next.li.tabIndex = -1; next.li.focus({ preventScroll: true }); }
  });
  sections.journals.addEventListener("click", function (e) {
    var b = e.target.closest(".call-rest button"), key = b && b.dataset.key;
    if (!b) return;
    unfolded[key] = !unfolded[key];
    apply();
    document.querySelectorAll(".call-rest button").forEach(function (again) {
      if (again.dataset.key === key) again.focus({ preventScroll: true });
    });
  });
  form.addEventListener("click", function (e) {
    var b = e.target.closest("[data-area]");
    if (b) { area = b.dataset.area; refilter(); }
  });
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  form.addEventListener("input", refilter);
  form.addEventListener("change", refilter);
  // On a phone the calls come first; there the rest of the filters stay folded.
  el("calls-more").open = window.innerWidth > 700 || FIELDS.some(function (f) { return asked.has(f); });
  form.hidden = tabs.hidden = false;
  apply();
})();
