import { lazy, Suspense } from "react";
import { RailLayout } from "../components/PageRail";
import { useLang } from "../i18n";
import { CONTRIBUTE_PAGE } from "../locales/contributePage";
import { SERVER_COMPONENTS, hasPrerendered, prerendered } from "../prerendered";

/**
 * The form is its own chunk in the browser, so a page that never shows it does
 * not pay for it in the JS budget. The build hands the component over directly
 * (entry-server.tsx puts it in SERVER_COMPONENTS), so the prerendered page
 * contains the whole form; in the browser React keeps that markup inside the
 * Suspense boundary until the chunk arrives, then hydrates it.
 */
const LazyForm = lazy(() => import("../components/ContributeForm"));

/**
 * How to take part, for people who do not write code, and the no-account form.
 *
 * The prose and the recent-changes list are build-time markup (see
 * prerendered.ts and locales/contributeProse.tsx): the browser hydrates the
 * markup it was sent and downloads only the form. One component for both
 * languages; scripts/check-site.mjs holds the translation's shape to the
 * original.
 */
export default function Contribute() {
  const lang = useLang();
  const t = CONTRIBUTE_PAGE[lang];
  const Form = SERVER_COMPONENTS.ContributeForm ?? LazyForm;
  const recent = hasPrerendered(`contribute-recent:${lang}`, ".contribute-recent");
  const toc = [
    { id: "open-data", label: t.toc.openData },
    { id: "ways", label: t.toc.ways },
    { id: "form", label: t.toc.form },
    { id: "after", label: t.toc.after },
    ...(recent ? [{ id: "recent-changes", label: t.toc.recent }] : []),
  ];
  return (
    <RailLayout toc={toc}>
      <article className="prose contribute">
        <div
          className="contribute-intro"
          dangerouslySetInnerHTML={{ __html: prerendered(`contribute-intro:${lang}`, ".contribute-intro") }}
        />
        <section id="form" aria-labelledby="form-title">
          <h2 id="form-title">{t.formTitle}</h2>
          <Suspense fallback={<p className="field-note">{t.loading}</p>}>
            <Form />
          </Suspense>
        </section>
        <div
          className="contribute-after"
          dangerouslySetInnerHTML={{ __html: prerendered(`contribute-after:${lang}`, ".contribute-after") }}
        />
        {recent && (
          <div
            className="contribute-recent"
            dangerouslySetInnerHTML={{ __html: prerendered(`contribute-recent:${lang}`, ".contribute-recent") }}
          />
        )}
      </article>
    </RailLayout>
  );
}
