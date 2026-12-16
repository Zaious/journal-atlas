import type { Coverage } from "../api";
import { useLang } from "../i18n";

/**
 * How many entries carry a first-hand report, and how many people outside the
 * project have contributed. Both come from /api/coverage (`human_evidence`):
 * the report counts are read off the entries' `### First-hand reports`
 * sections, split by `via` (a contributor wrote it, or it is quoted from the
 * author's own public submission log); the contributor count is written by
 * hand, so it carries the date it was recorded. Rendering nothing when the
 * server does not report the record is deliberate: an absent record must not
 * read as "zero".
 *
 * The Chinese says the same thing and no more. Neither language may soften
 * this into "verified" or "reviewed" (scripts/check-site.mjs fails the build
 * on that): nobody here has checked these reports.
 */
export function HumanEvidence({ coverage }: { coverage: Coverage | null }) {
  const lang = useLang();
  const h = coverage?.human_evidence;
  if (!coverage || !h) return null;
  const n = h.first_hand_reports;
  const p = h.first_hand_public_log ?? 0;
  const m = h.external_contributors;

  if (lang === "zh-Hant") {
    const reports =
      n === 0
        ? `${coverage.total} 筆條目中沒有任何一筆記錄投稿過或審查過該期刊者的第一手報告`
        : `${coverage.total} 筆條目中有 ${n} 筆記錄了投稿過或審查過該期刊者的第一手報告` +
          (p > 0 ? `，其中 ${p} 筆的報告引自作者本人公開的投稿紀錄` : "");
    const people = m === 0 ? "專案以外還沒有人貢獻" : `有 ${m} 位專案以外的人貢獻`;
    return (
      <>
        {reports}。截至 {h.recorded}，{people}。
      </>
    );
  }

  const reports =
    n === 0
      ? `None of the ${coverage.total} entries records`
      : `${n} of the ${coverage.total} entries ${n === 1 ? "records" : "record"}`;
  const quoted =
    n > 0 && p > 0
      ? `; in ${p} of them the report is quoted from the author's own public submission log`
      : "";
  const people =
    m === 0
      ? "no one outside the project has contributed yet"
      : `${m} ${m === 1 ? "person" : "people"} outside the project ${m === 1 ? "has" : "have"} contributed`;
  return (
    <>
      {reports} a first-hand report from someone who submitted to, or reviewed
      for, that venue{quoted}. As of {h.recorded}, {people}.
    </>
  );
}
