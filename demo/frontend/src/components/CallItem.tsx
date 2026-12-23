import type { Call, EntryCall } from "../calls";
import { SITE_LICENCES, siteName } from "../calls";
import { useLang } from "../i18n";
import { CALLS } from "../locales/calls";
import { JOURNALS_PATH, SITE } from "../site";

/**
 * One open call: the same markup on /calls/ (built once, no React in the
 * browser) and in the home page's results. The calendar button does its work
 * in public/calls.js, which reads its data attributes on both. `brief` is for
 * the long folded list on /calls/.
 */
export function CallItem({ call, brief = false }: { call: Call; brief?: boolean }) {
  const t = CALLS[useLang()];
  const dates = call.start && (call.end && call.end !== call.start ? `${call.start} – ${call.end}` : call.start);
  const event = [call.organizer, call.place, call.mode && t.modes[call.mode], dates].filter(Boolean).join(" · ");
  const venue = call.venueName && !call.title.includes(call.venueName) ? call.venueName : null;
  return (
    <li className="call" data-d={call.deadline} data-k={call.kind} data-t={call.topics.join("|").toLowerCase()}>
      <p className="call-title">
        <span className="entry-tier">{t.kinds[call.kind]}</span> <strong lang="en">{call.title}</strong>
      </p>
      <p className="call-deadline">
        {t.deadline} <time dateTime={call.deadline}>{call.deadline}</time>
        {call.extended && ` (${t.extended})`}
      </p>
      {(venue || event) && <p>{[venue, event].filter(Boolean).join(" · ")}</p>}
      {!brief && call.topics.length > 0 && (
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
              <SiteLicence site={s.site} />
              ({t.readOn(s.read)}
              {s.deadline && s.deadline !== call.deadline ? `; ${t.saysDeadline(s.deadline)}` : ""})
            </span>
          ))}
        </span>
        {!brief && (
          <CalendarButton id={call.id} title={`${t.deadline}: ${call.title}`} date={call.deadline} url={call.official ?? call.sources[0].url} />
        )}
      </p>
    </li>
  );
}

export function SiteLicence({ site }: { site: string }) {
  const licence = SITE_LICENCES[site];
  if (!licence) return null;
  return (
    <>
      <a href={licence.url} target="_blank" rel="noreferrer">
        {licence.name}
      </a>{" "}
    </>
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
  const page = `${JOURNALS_PATH}${call.entry}/`;
  const text = call.text.length > TEXT_CHARS ? `${call.text.slice(0, TEXT_CHARS).replace(/\s+\S*$/, "")} …` : call.text;
  return (
    <li className="call" data-d={call.next_date} data-k={call.kind === "conference" ? "conference" : "journal"} data-t="" data-entry="">
      <p className="call-title">
        <span className="entry-tier">{call.kind === "conference" ? t.kinds.conference : t.specialIssue}</span>{" "}
        <strong lang="en">{call.venue}</strong>
      </p>
      <p className="call-deadline">
        {t.nextDate} <time dateTime={call.next_date}>{call.next_date}</time>
      </p>
      <p lang="en">{text}</p>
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
