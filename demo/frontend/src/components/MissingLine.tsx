import { localePath, useLang } from "../i18n";
import { LAYOUT } from "../locales/layout";

/**
 * One line that asks for what is not here, next to where its absence shows. The
 * link opens the contribute form with the kind already chosen (`about`); it
 * carries nothing the visitor typed.
 */
export function MissingLine({ what, newTab = false }: { what: "call" | "venue"; newTab?: boolean }) {
  const lang = useLang();
  const { ask, link } = LAYOUT[lang].missing[what];
  return (
    <p className="field-note missing-line">
      {ask}{" "}
      <a href={`${localePath(lang, "/contribute/")}?about=${what}#form`} target={newTab ? "_blank" : undefined}>
        {link}
      </a>
    </p>
  );
}
