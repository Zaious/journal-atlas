import { useState } from "react";
import { useCoverage, type Coverage, type CoverageField } from "../api";
import { localePath, useLang, type Lang } from "../i18n";
import { fieldLabel } from "../locales/home";
import { tierName } from "../locales/tiers";
import { JOURNALS_PATH } from "../site";
import { slugify } from "../slug";

/**
 * Where the entries are, by field and by how they were written.
 *
 * Every number here is read from /api/coverage when the page opens: the
 * per-field rows (`fields`) and the corpus total (`total`). None is typed into
 * the front end, so the chart and the knowledge base cannot disagree. Before
 * the API answers the chart says it is loading; if the API cannot be reached
 * it says so instead of drawing an empty chart that would read as "nothing".
 *
 * Two pictures of the same rows:
 * - a donut of each field's share of all entries (the largest fields as their
 *   own slices, the small ones grouped as "Other fields", whose members are
 *   listed when the slice is hovered or focused);
 * - one stacked bar per field, split by tier, in counts or as a share of the
 *   field. Each row links to that field on the journals index.
 *
 * The CSP allows no style attribute, so every length is an SVG geometry
 * attribute; colours are classes over the tokens in index.css. Colour is never
 * the only cue: slices and segments are named in legends, and every number is
 * in an accessible name and in a visually hidden table.
 */

const TEXT = {
  en: {
    title: "Entries by field",
    loading: "Loading the field counts from the API.",
    failed: "The API could not be reached, so the field counts are not shown. They are not zero; this page just could not read them.",
    donutAria: (total: number) => `Share of all ${total} entries by field`,
    entries: "entries",
    other: "Other fields",
    hintDonut: "Hover over or focus a slice or a legend item for its count.",
    slice: (name: string, n: number, pct: string) => `${name}: ${n} ${n === 1 ? "entry" : "entries"}, ${pct} of all entries`,
    otherMembers: (list: string) => `. It groups ${list}.`,
    listSep: ", ",
    byTier: "By field and tier",
    modeAria: "Bar length",
    counts: "Counts",
    share: "Share of field",
    row: (name: string, f: CoverageField) =>
      `${name}: ${f.total} ${f.total === 1 ? "entry" : "entries"}; Sourced ${f.tier1}, AI-Researched ${f.ai}${f.tier2 ? `, Estimated ${f.tier2}` : ""}`,
    rowLink: "Opens the field on the journals index.",
    tableCaption: "Entries by field and tier, from the API",
    cols: { field: "Field", total: "Entries" },
    hintBars: "Hover over or focus a row for its exact counts.",
  },
  "zh-Hant": {
    title: "各領域的條目",
    loading: "正在從 API 載入各領域的數量。",
    failed: "無法連上 API，所以沒有顯示各領域的數量。這不代表數量為零，只是本頁讀不到。",
    donutAria: (total: number) => `全部 ${total} 筆條目在各領域的占比`,
    entries: "筆條目",
    other: "其他領域",
    hintDonut: "將游標移到扇形或圖例項目上（或以鍵盤聚焦）可看到數量。",
    slice: (name: string, n: number, pct: string) => `${name}：${n} 筆條目，占全部條目的 ${pct}`,
    otherMembers: (list: string) => `；包含${list}。`,
    listSep: "、",
    byTier: "各領域與標籤",
    modeAria: "長條長度",
    counts: "數量",
    share: "領域內占比",
    row: (name: string, f: CoverageField) =>
      `${name}：${f.total} 筆條目；附來源 ${f.tier1}、AI 研究 ${f.ai}${f.tier2 ? `、估計值 ${f.tier2}` : ""}`,
    rowLink: "開啟期刊索引中的該領域。",
    tableCaption: "各領域、各種標籤的條目數，取自 API",
    cols: { field: "領域", total: "條目數" },
    hintBars: "將游標移到某一列上（或以鍵盤聚焦）可看到確切數量。",
  },
} as const;

/** The tiers in the order the site lists them, with their badge names and colour classes. */
const TIERS = [
  { key: "tier1", name: "Sourced", cls: "seg-tier1" },
  { key: "ai", name: "AI-Researched", cls: "seg-ai" },
  { key: "tier2", name: "Estimated", cls: "seg-tier2" },
] as const;

/** Slices smaller than this share of all entries are grouped as "Other fields". */
const MIN_SLICE = 0.04;
/** As many named slices as there are categorical colour tokens (--cat-1 to --cat-7). */
const MAX_NAMED = 7;


function percent(n: number, of: number): string {
  if (of <= 0) return "0%";
  const p = (n / of) * 100;
  return p > 0 && p < 1 ? "<1%" : `${Math.round(p)}%`;
}

interface Slice {
  key: string;
  name: string;
  count: number;
  cls: string;
  members: string[];
}

function slicesOf(c: Coverage, lang: Lang, otherName: string): Slice[] {
  const sorted = [...c.fields].sort((a, b) => b.total - a.total);
  const all = c.total || sorted.reduce((n, f) => n + f.total, 0);
  let named = sorted.filter((f, i) => i < MAX_NAMED && f.total / all >= MIN_SLICE);
  let rest = sorted.slice(named.length);
  // One leftover field is shown by name rather than as a group of one.
  if (rest.length === 1 && named.length < MAX_NAMED) {
    named = sorted;
    rest = [];
  }
  const out: Slice[] = named.map((f, i) => ({
    key: f.field,
    name: fieldLabel(lang, f),
    count: f.total,
    cls: `cat-${i + 1}`,
    members: [],
  }));
  if (rest.length) {
    out.push({
      key: "other",
      name: `${otherName} (${rest.length})`,
      count: rest.reduce((n, f) => n + f.total, 0),
      cls: "cat-other",
      members: rest.map((f) => `${fieldLabel(lang, f)} ${f.total}`),
    });
  }
  return out;
}

/** An annulus sector from angle a0 to a1 (radians, 0 at twelve o'clock). */
function arc(a0: number, a1: number, r: number, r0: number, cx = 100, cy = 100): string {
  const pt = (a: number, rad: number) => `${(cx + rad * Math.sin(a)).toFixed(2)} ${(cy - rad * Math.cos(a)).toFixed(2)}`;
  const large = a1 - a0 > Math.PI ? 1 : 0;
  return `M ${pt(a0, r)} A ${r} ${r} 0 ${large} 1 ${pt(a1, r)} L ${pt(a1, r0)} A ${r0} ${r0} 0 ${large} 0 ${pt(a0, r0)} Z`;
}

function Donut({ coverage, lang }: { coverage: Coverage; lang: Lang }) {
  const t = TEXT[lang];
  const slices = slicesOf(coverage, lang, t.other);
  const all = slices.reduce((n, s) => n + s.count, 0);
  const [active, setActive] = useState<string | null>(null);
  const [pinned, setPinned] = useState<string | null>(null);
  const shown = slices.find((s) => s.key === (active ?? pinned)) ?? null;

  let angle = 0;
  const TAU = Math.PI * 2;
  const paths = slices.map((s) => {
    const span = all > 0 ? (s.count / all) * TAU : 0;
    const a0 = angle;
    angle += span;
    // A slice that is the whole circle cannot be one arc; draw it as two halves.
    const d =
      span >= TAU - 1e-6
        ? `${arc(0, Math.PI, 90, 56)} ${arc(Math.PI, TAU, 90, 56)}`
        : arc(a0, a0 + span, 90, 56);
    return { s, d };
  });

  const describe = (s: Slice) =>
    t.slice(s.name, s.count, percent(s.count, all)) + (s.members.length ? t.otherMembers(s.members.join(t.listSep)) : "");
  const on = (key: string) => ({
    onMouseEnter: () => setActive(key),
    onMouseLeave: () => setActive(null),
    onFocus: () => setActive(key),
    onBlur: () => setActive(null),
  });

  return (
    <div className="fieldmap-donut">
      <svg viewBox="0 0 200 200" className="donut" role="group" aria-label={t.donutAria(coverage.total)}>
        {paths.map(({ s, d }) => (
          <path
            key={s.key}
            d={d}
            className={`slice ${s.cls}${shown && shown.key !== s.key ? " is-dim" : ""}`}
            tabIndex={0}
            role="img"
            aria-label={describe(s)}
            {...on(s.key)}
          />
        ))}
        <text x="100" y="98" textAnchor="middle" className="donut-total" aria-hidden="true">
          {coverage.total}
        </text>
        <text x="100" y="120" textAnchor="middle" className="donut-unit" aria-hidden="true">
          {t.entries}
        </text>
      </svg>
      <ul className="donut-legend">
        {slices.map((s) => (
          <li key={s.key}>
            <button
              type="button"
              className={`legend-item${shown?.key === s.key ? " is-active" : ""}`}
              aria-pressed={pinned === s.key}
              onClick={() => setPinned(pinned === s.key ? null : s.key)}
              {...on(s.key)}
            >
              <svg className="swatch" viewBox="0 0 10 10" aria-hidden="true">
                <rect className={`slice ${s.cls}`} width="10" height="10" rx="2" />
              </svg>
              <span className="legend-name">{s.name}</span>
              <span className="legend-count">{percent(s.count, all)}</span>
            </button>
          </li>
        ))}
      </ul>
      <p className="fieldmap-readout" aria-live="polite">
        {shown ? describe(shown) : t.hintDonut}
      </p>
    </div>
  );
}

function Bars({ coverage, lang }: { coverage: Coverage; lang: Lang }) {
  const t = TEXT[lang];
  const [mode, setMode] = useState<"counts" | "share">("counts");
  const [active, setActive] = useState<string | null>(null);
  const rows = [...coverage.fields].sort((a, b) => b.total - a.total);
  const max = rows.reduce((n, f) => Math.max(n, f.total), 0);

  return (
    <div className="fieldmap-bars">
      <div className="fieldmap-bars-head">
        <p className="fieldmap-subtitle">{t.byTier}</p>
        <div className="seg-toggle" role="group" aria-label={t.modeAria}>
          <button type="button" aria-pressed={mode === "counts"} onClick={() => setMode("counts")}>
            {t.counts}
          </button>
          <button type="button" aria-pressed={mode === "share"} onClick={() => setMode("share")}>
            {t.share}
          </button>
        </div>
      </div>
      <ul className="tier-legend" aria-hidden="true">
        {TIERS.map((k) => (
          <li key={k.key}>
            <svg className="swatch" viewBox="0 0 10 10">
              <rect className={k.cls} width="10" height="10" rx="2" />
            </svg>
            {tierName(k.name, lang)}
          </li>
        ))}
      </ul>
      <ul className="fieldmap-rows">
        {rows.map((f) => {
          const name = fieldLabel(lang, f);
          const length = mode === "share" ? 100 : max > 0 ? (f.total / max) * 100 : 0;
          let x = 0;
          const segs = TIERS.map((k) => {
            const w = f.total > 0 ? (f[k.key] / f.total) * length : 0;
            const seg = { k, x, w };
            x += w;
            return seg;
          }).filter((s) => s.w > 0);
          const isActive = active === f.field;
          return (
            <li key={f.field}>
              <a
                className={`fieldmap-row${isActive ? " is-active" : ""}`}
                href={`${localePath(lang, JOURNALS_PATH)}#${slugify(f.field)}`}
                aria-label={`${t.row(name, f)}. ${t.rowLink}`}
                onMouseEnter={() => setActive(f.field)}
                onMouseLeave={() => setActive(null)}
                onFocus={() => setActive(f.field)}
                onBlur={() => setActive(null)}
              >
                <span className="row-head" aria-hidden="true">
                  <span className="row-name">{name}</span>
                  <span className="row-total">{f.total}</span>
                </span>
                <svg className="row-bar" viewBox="0 0 100 8" preserveAspectRatio="none" aria-hidden="true">
                  <rect className="row-track" width="100" height="8" rx="2" />
                  {segs.map((s) => (
                    <rect key={s.k.key} className={s.k.cls} x={s.x.toFixed(3)} width={s.w.toFixed(3)} height="8" />
                  ))}
                </svg>
                {isActive && (
                  <span className="row-detail" aria-hidden="true">
                    {TIERS.map((k) => `${tierName(k.name, lang)} ${f[k.key]} (${percent(f[k.key], f.total)})`).join(" · ")}
                  </span>
                )}
              </a>
            </li>
          );
        })}
      </ul>
      <p className="fieldmap-hint">{t.hintBars}</p>
      {/* A table ignores the 1 px box of .sr-only, so the wrapper carries it. */}
      <div className="sr-only">
      <table>
        <caption>{t.tableCaption}</caption>
        <thead>
          <tr>
            <th scope="col">{t.cols.field}</th>
            <th scope="col">{t.cols.total}</th>
            {TIERS.map((k) => (
              <th key={k.key} scope="col">
                {tierName(k.name, lang)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((f) => (
            <tr key={f.field}>
              <th scope="row">{fieldLabel(lang, f)}</th>
              <td>{f.total}</td>
              {TIERS.map((k) => (
                <td key={k.key}>{f[k.key]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </div>
  );
}

/**
 * `placement` picks where the instance is shown: "rail" only in the wide
 * layout's right-hand rail, "inline" only in the text column below that
 * width. The page renders both and CSS shows one, so neither moves the other.
 */
export function FieldMap({ placement }: { placement: "rail" | "inline" }) {
  const lang = useLang();
  const t = TEXT[lang];
  const { data, settled } = useCoverage();
  const body =
    data && data.fields.length > 0 ? (
      <>
        <Donut coverage={data} lang={lang} />
        <Bars coverage={data} lang={lang} />
      </>
    ) : (
      <p className="fieldmap-state">{settled ? t.failed : t.loading}</p>
    );
  // In the text column (narrow screens) the chart is long, so it starts
  // collapsed behind its title (maintainer, 2026-12-19). <details> needs no
  // script, so it also works in the prerendered page before hydration.
  if (placement === "inline") {
    return (
      <details className="fieldmap fieldmap--inline">
        <summary className="fieldmap-title fieldmap-summary">{t.title}</summary>
        <div className="fieldmap-body">{body}</div>
      </details>
    );
  }
  return (
    <figure className="fieldmap fieldmap--rail">
      <figcaption className="fieldmap-title">{t.title}</figcaption>
      {body}
    </figure>
  );
}
