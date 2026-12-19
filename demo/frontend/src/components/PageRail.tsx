import type { ReactNode } from "react";
import { useLang } from "../i18n";

export interface TocItem {
  id: string;
  label: string;
}

const TEXT = {
  en: { toc: "On this page" },
  "zh-Hant": { toc: "本頁目錄" },
} as const;

/**
 * A page's sections, written once: the ids and headings the page renders and
 * the list the rail shows come from the same table, so the two cannot drift.
 * The ids are the same in both languages (scripts/check-site.mjs compares a
 * translation's ids with the original's), so a link to /ai/#written-by lands
 * where /zh-hant/ai/#written-by does.
 */
export function sections<K extends string>(entries: readonly (readonly [K, string])[]) {
  const label = Object.fromEntries(entries) as Record<K, string>;
  return {
    items: entries.map(([id, l]) => ({ id, label: l })) as TocItem[],
    h: (id: K) => label[id],
  };
}

/**
 * The text column plus a right-hand rail on wide screens.
 *
 * The rail carries the page's section list (and, on the How-it's-made page, the
 * field chart above it). Below the breakpoint in App.css the rail is not shown
 * and the page is the single column it always was; the text column keeps its
 * measure either way.
 */
export function RailLayout({
  toc,
  top,
  children,
}: {
  toc: TocItem[];
  top?: ReactNode;
  children: ReactNode;
}) {
  const t = TEXT[useLang()];
  return (
    <div className="rail-layout">
      <div className="rail-main">{children}</div>
      <aside className="page-rail">
        {top}
        {toc.length > 0 && (
          <nav className="rail-toc" aria-label={t.toc}>
            <p className="rail-title">{t.toc}</p>
            <ol>
              {toc.map((s) => (
                <li key={s.id}>
                  <a href={`#${s.id}`}>{s.label}</a>
                </li>
              ))}
            </ol>
          </nav>
        )}
      </aside>
    </div>
  );
}
