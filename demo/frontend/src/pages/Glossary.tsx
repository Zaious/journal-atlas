import { GLOSSARY } from "virtual:glossary";
import { RailLayout, type TocItem } from "../components/PageRail";
import { localePath, useLang } from "../i18n";

/** A way back to the tool for a reader who arrived from a search. */
const TO_TOOL = {
  en: "Have an abstract? See which journals fit it",
  "zh-Hant": "手上有摘要？看看適合投哪些期刊",
} as const;

/** The glossary's own "Contents" section is already a list of links; the rail skips it. */
const SKIP = new Set(["contents"]);

const ENTITIES: Record<string, string> = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#x27;": "'", "&#39;": "'" };

/** The level-2 headings of the rendered glossary, for the rail's section list. */
function headingsOf(html: string): TocItem[] {
  return [...html.matchAll(/<h2 id="([^"]+)">([\s\S]*?)<\/h2>/g)]
    .map(([, id, inner]) => ({
      id,
      label: inner.replace(/<[^>]*>/g, "").replace(/&(?:amp|lt|gt|quot|#x27|#39);/g, (e) => ENTITIES[e]),
    }))
    .filter((h) => !SKIP.has(h.id));
}

/**
 * The repository's glossary, rendered to HTML at build time (src/glossary.ts,
 * via the `glossary` plugin in vite.config.ts). On the server the HTML comes
 * from the build; in the browser the page is already prerendered, so the
 * component keeps the markup it was sent instead of shipping the text and a
 * Markdown parser in the bundle. There is no client-side navigation, so the
 * browser only ever hydrates this component over its own prerendered page.
 * The rail's section list is read from the same HTML, so it matches the
 * headings on both sides of hydration.
 *
 * One component for both languages; scripts/check-site.mjs holds the
 * translation's shape to the original.
 */
export default function Glossary() {
  const lang = useLang();
  const html = GLOSSARY
    ? GLOSSARY[lang].html
    : (document.querySelector("article.glossary")?.innerHTML ?? "");
  // The link sits outside the rendered Markdown on purpose: the advisor skill
  // reads the same file, and a link to this site's home page means nothing there.
  return (
    <RailLayout toc={headingsOf(html)}>
      <article className="prose glossary" dangerouslySetInnerHTML={{ __html: html }} />
      <p className="prose glossary-next">
        <a href={localePath(lang, "/")}>{TO_TOOL[lang]}</a>
      </p>
    </RailLayout>
  );
}
