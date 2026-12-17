import { GLOSSARY } from "virtual:glossary";
import { useLang } from "../i18n";

/**
 * The repository's glossary, rendered to HTML at build time (src/glossary.ts,
 * via the `glossary` plugin in vite.config.ts). On the server the HTML comes
 * from the build; in the browser the page is already prerendered, so the
 * component keeps the markup it was sent instead of shipping the text and a
 * Markdown parser in the bundle. There is no client-side navigation, so the
 * browser only ever hydrates this component over its own prerendered page.
 *
 * One component for both languages; scripts/check-site.mjs holds the
 * translation's shape to the original.
 */
export default function Glossary() {
  const lang = useLang();
  const html = GLOSSARY
    ? GLOSSARY[lang].html
    : (document.querySelector("article.glossary")?.innerHTML ?? "");
  return <article className="prose glossary" dangerouslySetInnerHTML={{ __html: html }} />;
}
