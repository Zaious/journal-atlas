/**
 * The Metrics table of an entry page, put in the order a reader can use.
 *
 * The entries keep the template's rows for the Impact Factor, which this
 * project never records (it is subscription data), so "pending" there promised
 * a figure that will not come. The rows are left out while the page is built
 * and one line under the table says why; the Markdown is not touched. A row
 * that says something else ("not indexed in Web of Science") stays. The rows for
 * CiteScore and the SCImago quartile are left out in the same way, with no line.
 *
 * Runs before localizeEntry(), on the English names. Server-only.
 */
import type { Element, ElementContent, Root } from "hast";
import type { Lang } from "./i18n";

const IMPACT_FACTOR = /^Impact Factor( \(JCR\))?$/;
const FIVE_YEAR = /^5-Year IF$/;
const OTHER = /^(CiteScore|Quartile \(by field\))$/;
const CITEDNESS = /^2-(yr|Year) Mean Citedness/;
const FIRST = [/^h-index$/, CITEDNESS];
/** A cell that only says there is no figure. */
const NO_FIGURE = /^\W*($|pending|blank|n\/a|not (stated|recorded|read|collected)|see (jcr|scopus|scimago)|see the publisher|none found|none — see above)/i;
/** Quartiles of an earlier version that nobody could confirm. */
const UNCONFIRMED = /^(the )?(earlier entry|previously recorded)|in the earlier version: unverified/i;
/** "Not stated", and then the journal's level on a national list or its SJR value: that is a figure. */
const OTHER_FIGURE = /JUFO|Norwegian|CAS-zone|SJR value of/i;
const NOT_FOR_CONFERENCES = /^\W*n\/a/i;

const NOTE = {
  en: {
    why: "Impact Factor is not recorded here, because Journal Citation Reports (JCR) is subscription data.",
    instead: " The two-year mean citedness in the table is a similar figure from OpenAlex, which is open.",
    link: " The publisher may show it: ",
    end: ".",
  },
  "zh-Hant": {
    why: "本站不收錄影響係數（Impact Factor），因為 JCR 是付費訂閱的資料。",
    instead: "表中的「兩年平均被引」是性質相近的數字，出自公開的 OpenAlex。",
    link: "出版社的頁面可能會列出：",
    end: "。",
  },
};

const isEl = (n: unknown, ...names: string[]): n is Element =>
  (n as Element)?.type === "element" && names.includes((n as Element).tagName);
const textOf = (n: ElementContent): string =>
  n.type === "text" ? n.value : "children" in n ? n.children.map(textOf).join("") : "";
const linksIn = (n: ElementContent): Element[] => (n.type !== "element" ? [] : n.tagName === "a" ? [n] : n.children.flatMap(linksIn));
const text = (value: string): ElementContent => ({ type: "text", value });

export function metricsTable(lang: Lang) {
  return () => (root: Root) => {
    const at = root.children.findIndex((n) => isEl(n, "h2") && textOf(n).trim() === "Metrics");
    if (at < 0) return;
    const next = root.children.findIndex((n, i) => i > at && isEl(n, "h2", "h3"));
    const where = root.children.findIndex((n, i) => i > at && (next < 0 || i < next) && isEl(n, "table"));
    const body = where < 0 ? undefined : (root.children[where] as Element).children.find((n): n is Element => isEl(n, "tbody"));
    if (!body) return;

    const rows = body.children.filter((n): n is Element => isEl(n, "tr")).map((row) => {
      const [name, value] = row.children.filter((n): n is Element => isEl(n, "td", "th"));
      return { row, value, name: textOf(name).trim(), says: value ? textOf(value).trim() : "" };
    });
    const jcr = rows.filter((r) => (IMPACT_FACTOR.test(r.name) || FIVE_YEAR.test(r.name)) && NO_FIGURE.test(r.says));
    const other = rows.filter((r) => OTHER.test(r.name) && (NO_FIGURE.test(r.says) || UNCONFIRMED.test(r.says)) && !OTHER_FIGURE.test(r.says));
    const out = [...jcr, ...other];
    const left = rows.filter((r) => !out.includes(r));
    // Only a figure moves up: a conference has neither, and "pending" is no way to begin.
    const first = FIRST.flatMap((name) => left.filter((r) => name.test(r.name) && /^\d/.test(r.says)));
    body.children = [...first, ...left.filter((r) => !first.includes(r))].map((r) => r.row);

    if (!jcr.some((r) => IMPACT_FACTOR.test(r.name) && !NOT_FOR_CONFERENCES.test(r.says))) return;
    const t = NOTE[lang];
    const links = jcr.flatMap((r) => (r.value ? linksIn(r.value) : []));
    const link = links.find((a) => /^https?:/.test(String(a.properties.href)));
    const note: Element = {
      type: "element",
      tagName: "p",
      properties: lang === "en" ? {} : { lang: "zh-Hant" },
      children: [text(t.why + (first.some((r) => CITEDNESS.test(r.name)) ? t.instead : ""))],
    };
    if (link) {
      const shown: Element = lang === "en" ? link : { ...link, children: [text("出版社的期刊頁")] };
      note.children.push(text(t.link), shown, text(t.end));
    }
    root.children.splice(where + 1, 0, text("\n"), note);
  };
}
