/** Shown when the free searches are used up: what the visitor can still do,
 * with the text they typed carried along. */
import { localePath, useLang } from "../i18n";
import type { StartingPoint } from "../locales/home";
import { METER } from "../locales/meter";
import { CALLS_PATH, JOURNALS_PATH } from "../site";
import { CodeBlock, INSTALL_COMMANDS } from "./CodeBlock";

const USED_UP = ["budget_month", "budget_day", "global_day", "rate_day", "quota"];
export const isUsedUp = (code: string | null | undefined) => !!code && USED_UP.includes(code);

export function UsedUp({ text, start }: { text: string; start: StartingPoint }) {
  const lang = useLang();
  const t = METER[lang];
  return (
    <div className="panel used-up">
      <h2>{t.stillWorks}</h2>
      <p>{t.ownAi}</p>
      <p>{t.install}</p>
      <CodeBlock text={INSTALL_COMMANDS} />
      <p>{t.thenPaste}</p>
      <CodeBlock text={`${t.prompt[start === "direction" ? "direction" : "paper"]}\n\n${text.trim()}`} label={t.copyPrompt} />
      <p>{t.browse}</p>
      <ul>
        <li>
          <a href={localePath(lang, CALLS_PATH)}>{t.calls}</a>
        </li>
        <li>
          <a href={localePath(lang, JOURNALS_PATH)}>{t.entries}</a>
        </li>
      </ul>
    </div>
  );
}
