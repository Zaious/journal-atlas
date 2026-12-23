/** Free searches left this month, beside the search button. The number comes
 * from the ledger the API refuses by (demo/backend/spend.py). */
import type { Budget } from "../api";
import { useLang } from "../i18n";
import { METER, dayName } from "../locales/meter";

/** undefined while loading or unreachable; null when there is no monthly cap. */
export function SearchMeter({ budget }: { budget: Budget | null | undefined }) {
  const lang = useLang();
  const t = METER[lang];
  if (budget === null) return null;
  const n = budget?.left ?? 0;
  return (
    <div className="search-meter">
      {!budget ? (
        <p>{t.label}</p>
      ) : (
        <>
          <p>{budget.state === "month" ? t.monthUsed : budget.state === "day" ? t.dayUsed : t.left(n > 100 ? Math.floor(n / 10) * 10 : n)}</p>
          <meter min={0} max={1} value={budget.state === "month" ? 0 : budget.left_share} aria-label={t.label} />
          <p>{budget.state === "day" ? t.dayBack : t.renews(dayName(budget.resets, lang))}</p>
        </>
      )}
    </div>
  );
}
