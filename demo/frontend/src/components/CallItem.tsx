import type { Area, Call, EntryCall, Submit, Terms } from "../calls";
import { areaOf, siteName } from "../calls";
import { useLang } from "../i18n";
import { CALLS } from "../locales/calls";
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

/** Fee, length limit and AI rule, as the journal's entry states them. */
function CallTerms({ terms }: { terms: Terms | null | undefined }) {
  const t = CALLS[useLang()];
  const length = terms?.words ? t.words(terms.words.toLocaleString("en")) : terms?.characters ? t.characters(terms.characters.toLocaleString("en")) : t.notStated;
  return (
    <ul className="call-terms">
      <li>
        <strong>{t.fee}</strong> {terms ? t.feeText(terms.fee) : t.notStated}
      </li>
      <li>
        <strong>{t.length}</strong> {length}
      </li>
      <li>
        <strong>{t.aiDraft}</strong> {terms?.ai_text ? t.aiText[terms.ai_text] : t.notStated}
      </li>
    </ul>
  );
}

/** What public/calls.js filters by. */
const filterData = (terms: Terms | null | undefined, area: Area | null, submit?: Submit | null) => ({
  "data-a": area ?? "",
  "data-s": submit ?? "",
  "data-p": terms?.publisher ?? "",
  "data-pay": terms?.fee.pay ?? "",
  "data-ai": terms?.ai_text ?? "",
});

/** One special issue, read on the journal's own page. */
function SpecialIssue({ call }: { call: EntryCall }) {
  const t = CALLS[useLang()];
  const page = `${JOURNALS_PATH}${call.entry}/`;
  const url = call.urls[0] ?? SITE.url + page;
  return (
    <li className="call" data-d={call.next_date} {...filterData(call.terms, areaOf(call.terms))}>
      <p className="call-title">
        <strong lang="en">{call.title}</strong>
      </p>
      <p>
        <a href={page} target="_blank" lang="en">
          {call.venue}
        </a>
        {call.terms?.publisher && ` · ${call.terms.publisher}`}
      </p>
      <p className="call-deadline">
        {call.due ? t.dueFor[call.due] : t.deadline} <time dateTime={call.next_date}>{call.next_date}</time> <DaysLeft date={call.next_date} />
      </p>
      <CallTerms terms={call.terms} />
      <p className="call-links">
        <span>
          <a href={url} target="_blank" rel="noreferrer">
            {call.urls[0] ? t.journalPage : t.seeEntry}
          </a>
          {call.read && ` (${t.readOn(call.read)})`}
        </span>
        <CalendarButton id={`entry-${call.id ?? call.entry}`} title={`${call.title} (${call.venue})`} date={call.next_date} url={url} />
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
  const t = CALLS[useLang()];
  const dates = call.start && (call.end && call.end !== call.start ? `${call.start} – ${call.end}` : call.start);
  const event = [call.organizer, call.place, call.mode && t.modes[call.mode], dates].filter(Boolean).join(" · ");
  const venue = call.venueName && !call.title.includes(call.venueName) ? call.venueName : null;
  return (
    <li className="call" data-d={call.deadline} {...filterData(call.terms, call.area, call.submit)}>
      <p className="call-title">
        <span className="entry-tier">{t.kinds[call.kind]}</span> <strong lang="en">{call.title}</strong>
      </p>
      <p className="call-deadline">
        {t.deadline} <time dateTime={call.deadline}>{call.deadline}</time>
        {call.extended && ` (${t.extended})`} <DaysLeft date={call.deadline} />
      </p>
      {(venue || event) && <p>{[venue, event].filter(Boolean).join(" · ")}</p>}
      {call.kind === "journal" ? (
        call.terms && <CallTerms terms={call.terms} />
      ) : (
        <p>
          <strong>{t.submitLabel}</strong> {call.submit ? t.submit[call.submit] : t.submitUnknown}
        </p>
      )}
      {call.topics.length > 0 && (
        <p>
          {t.subjects} <span lang="en">{call.topics.join(", ")}</span>
        </p>
      )}
      <p className="call-basis">
        {call.basis.type === "entry" ? (
          <a href={`${JOURNALS_PATH}${call.venue}/`} target="_blank">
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
          <a href={call.official} target="_blank" rel="noreferrer">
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
                {siteName(s.site)}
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
  const t = CALLS[useLang()];
  return (
    <button type="button" className="secondary call-ics" data-ics={id} data-title={title} data-date={date} data-url={url} data-note={t.confirm}>
      {t.calendar}
    </button>
  );
}

const TEXT_CHARS = 320;

/** What an entry records about its own venue, from the venue's official page. */
export function EntryCallItem({ call }: { call: EntryCall }) {
  const t = CALLS[useLang()];
  if (call.title) return <SpecialIssue call={call} />;
  const page = `${JOURNALS_PATH}${call.entry}/`;
  const text = call.text.length > TEXT_CHARS ? `${call.text.slice(0, TEXT_CHARS).replace(/\s+\S*$/, "")} …` : call.text;
  return (
    <li className="call" data-d={call.next_date} {...filterData(call.terms, areaOf(call.terms))} data-entry="">
      <p className="call-title">
        <span className="entry-tier">{call.kind === "conference" ? t.kinds.conference : t.specialIssue}</span>{" "}
        <strong lang="en">{call.venue}</strong>
      </p>
      <p className="call-deadline">
        {t.nextDate} <time dateTime={call.next_date}>{call.next_date}</time> <DaysLeft date={call.next_date} />
      </p>
      <p lang="en">{text}</p>
      {call.kind === "special-issue" && <CallTerms terms={call.terms} />}
      <p className="call-links">
        <span>
          {t.source}{" "}
          {call.urls[0] ? (
            <a href={call.urls[0]} target="_blank" rel="noreferrer">
              {t.venuePage}
            </a>
          ) : (
            t.seeEntry
          )}
          {call.read && ` (${t.readOn(call.read)})`}
        </span>
        <a href={page} target="_blank">
          {t.entry}
        </a>
        <CalendarButton id={`entry-${call.entry}`} title={`${call.venue}: ${call.next_date}`} date={call.next_date} url={call.urls[0] ?? SITE.url + page} />
      </p>
    </li>
  );
}
