import type { Area, Call, EntryCall, Outcome, Submit, Terms } from "../calls";
import { areaOf, REFUSES_DRAFTS, siteName } from "../calls";
import { LENGTH_NOTES_ZH } from "../locales/length-notes";
import { localePath, useLang } from "../i18n";
import { aiInList, aiLead, CALLS } from "../locales/calls";
import { JOURNALS_PATH, SITE } from "../site";

/** Days to a deadline: filled in by public/calls.js on /calls/, which is built once. */
function DaysLeft({ date }: { date: string }) {
  const t = CALLS[useLang()];
  const now = typeof window === "undefined" ? null : new Date().toLocaleDateString("sv-SE");
  const days = now && Math.round((Date.parse(date) - Date.parse(now)) / 86400000);
  return (
    <span className="call-left" data-left={date}>
      {days !== null && days !== "" && days >= 0 && t.daysLeft(days)}
    </span>
  );
}

/** A date before the main deadline: who misses it misses that part. public/calls.js hides it on /calls/ once it is over. */
function Earlier({ date, part }: NonNullable<Call["earlier"]>) {
  const t = CALLS[useLang()];
  if (typeof window !== "undefined" && date < new Date().toLocaleDateString("sv-SE")) return null;
  return (
    <span data-until={date}>
      {" · "}
      {t.earlier(part)} <time dateTime={date}>{date}</time>
    </span>
  );
}

/** Fee, length limit and AI rule, as the journal's entry states them. */
function CallTerms({ terms }: { terms: Terms | null | undefined }) {
  const lang = useLang();
  const t = CALLS[lang];
  const length = terms?.words ? t.words(terms.words.toLocaleString("en")) : terms?.characters ? t.characters(terms.characters.toLocaleString("en")) : terms?.length_note ? (LENGTH_NOTES_ZH[terms.length_note] && lang === "zh-Hant" ? LENGTH_NOTES_ZH[terms.length_note] : <span lang="en">{terms.length_note}</span>) : t.notStated;
  return (
    <ul className="call-terms">
      <li>
        <strong>{t.fee}</strong> {t.feeAnswer(terms?.fee)}
      </li>
      <li>
        <strong>{t.length}</strong> {length}
      </li>
      <li>
        <strong>{aiLead(t, terms)}</strong> {aiInList(t, terms)}
        {terms?.ai_policy && (
          <details>
            <summary>{t.aiPolicy}</summary>
            <span lang="en">{terms.ai_policy}</span>
          </details>
        )}
      </li>
    </ul>
  );
}

/** The next date of an entry's call, and the dates that follow it. */
function Dates({ call }: { call: EntryCall }) {
  const t = CALLS[useLang()];
  return (
    <p className="call-deadline">
      {call.due ? t.dueFor[call.due] : call.title ? t.deadline : t.nextDate} <time dateTime={call.next_date}>{call.next_date}</time> <DaysLeft date={call.next_date} />
      {call.later
        .filter((d) => d.for)
        .map((d) => (
          <span key={d.date}>
            {" · "}
            {t.dueFor[d.for!]} <time dateTime={d.date}>{d.date}</time>
          </span>
        ))}
    </p>
  );
}

const officialLabel = (url: string, t: { journalPage: string; archivedPage: string }) => (url.startsWith("https://web.archive.org/") ? t.archivedPage : t.journalPage);

/** Said of every conference: many take an abstract and publish no paper. */
function WhatToSend({ submit }: { submit: Submit | null }) {
  const t = CALLS[useLang()];
  return (
    <p>
      <strong>{t.submitLabel}</strong> {submit ? t.submit[submit] : t.submitUnknown}
    </p>
  );
}

/** Where an accepted paper ends up. No line where nobody has looked; the note over the list says so. */
function Accepted({ outcome }: { outcome: Outcome | null }) {
  const lang = useLang();
  const t = CALLS[lang];
  if (!outcome) return null;
  const [and, colon] = lang === "en" ? ["; ", ": "] : ["；", "："];
  return (
    <p>
      <strong>{t.outcomeLabel}</strong>{" "}
      {outcome.results.map((r, i) => (
        <span key={r.type}>
          {i > 0 && and}
          {t.outcome[r.type]}
          {r.where && (
            <>
              {colon}
              <span lang="en">{r.where}</span>
            </>
          )}
        </span>
      ))}{" "}
      (
      <a href={outcome.pages[0]} target="_blank" rel="noreferrer">
        {t.readOn(outcome.read)}
      </a>
      )
    </p>
  );
}

/** What public/calls.js filters by, and the journal whose calls it folds together. */
const filterData = (terms: Terms | null | undefined, area: Area | null, submit?: Submit | null, journal?: string | null, outcome?: Outcome | null) => ({
  "data-j": journal ?? undefined,
  "data-a": area ?? "",
  "data-s": submit ?? "",
  "data-o": outcome?.results.map((r) => r.type).join(" "),
  "data-p": terms?.publisher ?? "",
  "data-pay": terms?.fee.answer ?? "unknown",
  "data-noai": terms?.ai_text && REFUSES_DRAFTS[terms.ai_text] ? "1" : undefined,
});

/** One special issue, read on the journal's own page. */
function SpecialIssue({ call }: { call: EntryCall }) {
  const lang = useLang();
  const t = CALLS[lang];
  const page = localePath(lang, `${JOURNALS_PATH}${call.entry}/`);
  const url = call.urls[0] ?? SITE.url + page;
  return (
    <li className="call" data-d={call.next_date} {...filterData(call.terms, areaOf(call.terms), null, call.venue)}>
      <p className="call-title">
        <strong lang="en">{call.title}</strong>
      </p>
      <p>
        <a href={page} target="_blank" lang="en">
          {call.venue}
        </a>
        {call.terms?.publisher && ` · ${call.terms.publisher}`}
      </p>
      <Dates call={call} />
      <CallTerms terms={call.terms} />
      <p className="call-links">
        <span>
          <a href={url} target="_blank" rel="noreferrer" aria-label={`${call.urls[0] ? officialLabel(call.urls[0], t) : t.seeEntry}${lang === "en" ? ": " : "："}${call.title}`}>
            {call.urls[0] ? officialLabel(call.urls[0], t) : t.seeEntry}
          </a>{" "}
          ({call.read ? t.readOn(call.read) : t.noReadDate})
        </span>
        <CalendarButton id={`entry-${call.id}`} title={`${call.title} (${call.venue})`} date={call.next_date} url={url} />
      </p>
    </li>
  );
}

/**
 * One open call: the same markup on /calls/ (built once, no React in the
 * browser) and in the home page's results. The calendar button does its work
 * in public/calls.js, which reads its data attributes on both.
 */
export function CallItem({ call }: { call: Call }) {
  const lang = useLang();
  const t = CALLS[lang];
  const dates = call.start && (call.end && call.end !== call.start ? `${call.start} – ${call.end}` : call.start);
  const event = [call.organizer, call.place, call.mode && t.modes[call.mode], dates].filter(Boolean).join(" · ");
  const venue = call.venueName && !call.title.includes(call.venueName) ? call.venueName : null;
  return (
    <li className="call" data-d={call.deadline} {...filterData(call.terms, call.area, call.submit, call.kind === "journal" ? call.venueName : null, call.outcome)}>
      <p className="call-title">
        <span className="entry-tier">{t.kinds[call.kind]}</span> <strong lang="en">{call.title}</strong>
      </p>
      <p className="call-deadline">
        {call.due ? t.dueFor[call.due] : t.deadline} <time dateTime={call.deadline}>{call.deadline}</time>
        {call.part && ` (${t.forPart(call.part)})`}
        {call.extended && ` (${t.extended})`} <DaysLeft date={call.deadline} />
        {call.earlier && <Earlier {...call.earlier} />}
        {call.paperDue && (
          <span>
            {" · "}
            {t.dueFor.manuscript} <time dateTime={call.paperDue}>{call.paperDue}</time>
          </span>
        )}
        {call.provisional && ` · ${t.provisional}`}
      </p>
      {call.series && <p lang="en">{call.series}</p>}
      {(venue || event) && <p>{[venue, event].filter(Boolean).join(" · ")}</p>}
      {call.kind === "journal" ? (
        call.terms && <CallTerms terms={call.terms} />
      ) : (
        <>
          <WhatToSend submit={call.submit} />
          <Accepted outcome={call.outcome} />
        </>
      )}
      {call.topics.length > 0 && (
        <p>
          {t.subjects} <span lang="en">{call.topics.join(", ")}</span>
        </p>
      )}
      <p className="call-basis">
        {call.basis.type === "entry" ? (
          <a href={localePath(lang, `${JOURNALS_PATH}${call.venue}/`)} target="_blank">
            {t.entry}
          </a>
        ) : call.basis.type === "host" && call.basis.page ? (
          <a href={call.basis.page} target="_blank" rel="noreferrer">
            {t.basis(call.basis)}
          </a>
        ) : (
          t.basis(call.basis)
        )}
      </p>
      <p className="call-links">
        {call.official ? (
          <a href={call.official} target="_blank" rel="noreferrer" aria-label={`${t.official}${lang === "en" ? ": " : "："}${call.title}`}>
            {t.official}
          </a>
        ) : (
          <span>{t.noOfficial}</span>
        )}
        <span>
          {t.source}{" "}
          {call.sources.map((s, i) => (
            <span key={s.url}>
              {i > 0 && ", "}
              <a href={s.url} target="_blank" rel="noreferrer">
                {siteName(s.site, s.url)}
              </a>{" "}
              ({t.readOn(s.read)}
              {s.deadline && s.deadline !== call.deadline ? `; ${t.saysDeadline(s.deadline)}` : ""})
            </span>
          ))}
        </span>
        <CalendarButton id={call.id} title={`${t.deadline}: ${call.title}`} date={call.deadline} url={call.official ?? call.sources[0].url} />
      </p>
    </li>
  );
}

function CalendarButton({ id, title, date, url }: { id: string; title: string; date: string; url: string }) {
  const lang = useLang();
  const t = CALLS[lang];
  return (
    <button type="button" className="secondary call-ics" data-ics={id} data-title={title} data-date={date} data-url={url} data-note={t.confirm} aria-label={`${t.calendar}${lang === "en" ? ": " : "："}${title}`}>
      {t.calendar}
    </button>
  );
}

const TEXT_CHARS = 320;

/** What an entry records about its own venue, from the venue's official page. */
export function EntryCallItem({ call }: { call: EntryCall }) {
  const lang = useLang();
  const t = CALLS[lang];
  if (call.title) return <SpecialIssue call={call} />;
  const page = localePath(lang, `${JOURNALS_PATH}${call.entry}/`);
  const submit = [call.due, ...call.later.map((d) => d.for)].includes("manuscript") ? "paper" : null;
  const text = call.text.length > TEXT_CHARS ? `${call.text.slice(0, TEXT_CHARS).replace(/\s+\S*$/, "")} …` : call.text;
  return (
    <li className="call" data-d={call.next_date} {...filterData(call.terms, areaOf(call.terms), submit, null, call.outcome)} data-entry="">
      <p className="call-title">
        <span className="entry-tier">{call.kind === "conference" ? t.kinds.conference : t.specialIssue}</span>{" "}
        <strong lang="en">{call.venue}</strong>
      </p>
      <Dates call={call} />
      <p lang="en">{text}</p>
      {call.kind === "special-issue" ? <CallTerms terms={call.terms} /> : <WhatToSend submit={submit} />}
      <Accepted outcome={call.outcome} />
      <p className="call-links">
        <span>
          {t.source}{" "}
          {call.urls[0] ? (
            <a href={call.urls[0]} target="_blank" rel="noreferrer">
              {officialLabel(call.urls[0], t)}
            </a>
          ) : (
            t.seeEntry
          )}{" "}
          ({call.read ? t.readOn(call.read) : t.noReadDate})
        </span>
        <a href={page} target="_blank">
          {t.entry}
        </a>
        <CalendarButton id={`entry-${call.id}`} title={`${call.venue}: ${call.next_date}`} date={call.next_date} url={call.urls[0] ?? SITE.url + page} />
      </p>
    </li>
  );
}
