import type { Call } from "../calls";
import { siteName } from "../calls";
import { useLang } from "../i18n";
import { CALLS } from "../locales/calls";
import { JOURNALS_PATH } from "../site";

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
    <li className="call" data-d={call.deadline} data-k={call.kind} data-t={call.topics.join("|").toLowerCase()}>
      <p className="call-title">
        <span className="entry-tier">{t.kinds[call.kind]}</span> <strong lang="en">{call.title}</strong>
      </p>
      <p className="call-deadline">
        {t.deadline} <time dateTime={call.deadline}>{call.deadline}</time>
        {call.extended && ` (${t.extended})`}
      </p>
      {(venue || event) && <p>{[venue, event].filter(Boolean).join(" · ")}</p>}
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
        <button
          type="button"
          className="secondary call-ics"
          data-ics={call.id}
          data-title={`${t.deadline}: ${call.title}`}
          data-date={call.deadline}
          data-url={call.official ?? call.sources[0].url}
          data-note={t.confirm}
        >
          {t.calendar}
        </button>
      </p>
    </li>
  );
}
