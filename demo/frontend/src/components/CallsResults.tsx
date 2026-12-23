/**
 * Open calls on the home page: the answer to a sentence, and the few shown
 * under a recommendation. Its own chunk, loaded when one of them is needed.
 * The records come from /calls/data.json, a file of this site; the API only
 * said which.
 */
import { useEffect, useState } from "react";
import type { Call, CallKind, CallsData } from "../calls";
import { localePath, useLang } from "../i18n";
import { CALLS } from "../locales/calls";
import { failureText, type Failure } from "../locales/results";
import { CALLS_PATH } from "../site";
import { CallItem } from "./CallItem";

const FIRST = 10;

export interface CallsRead {
  labels: string[];
  title_words: string[];
  kinds: CallKind[];
  deadline_from: string | null;
  deadline_to: string | null;
}

export interface CallsSearch {
  running: boolean;
  ids: string[] | null;
  read: CallsRead | null;
  failure: Failure | null;
}

/** Local date: a deadline counts as open through its own day. */
const today = () => new Date().toLocaleDateString("sv-SE");

/** The calendar buttons work through the list page's own script. */
function loadButtons() {
  if (document.querySelector('script[src="/calls.js"]')) return;
  const script = document.createElement("script");
  script.src = "/calls.js";
  document.head.append(script);
}

let loading: Promise<CallsData> | null = null;
function loadData(): Promise<CallsData> {
  loading ??= fetch(`${CALLS_PATH}data.json`, { cache: "no-cache" }).then((r) => {
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  });
  loading.catch(() => (loading = null));
  return loading;
}

/** undefined while loading, null when it failed. */
function useCalls(ids: string[]): Call[] | null | undefined {
  const [data, setData] = useState<CallsData | null>();
  useEffect(() => {
    loadButtons();
    loadData().then(setData, () => setData(null));
  }, []);
  if (!data) return data;
  const byId = new Map(data.calls.map((c) => [c.id, c]));
  return ids.map((id) => byId.get(id)).filter((c): c is Call => !!c && c.deadline >= today());
}

function FilterLinks() {
  const lang = useLang();
  const t = CALLS[lang];
  const list = localePath(lang, CALLS_PATH);
  const links: [string, string][] = [
    [t.kinds.conference, "?kind=conference"],
    [t.kinds.journal, "?kind=journal"],
    [t.kinds.workshop, "?kind=workshop"],
    [t.within(30), "?within=30"],
    [t.within(90), "?within=90"],
    [t.all, ""],
  ];
  return (
    <>
      <p>{t.filters}</p>
      <ul className="call-filters">
        {links.map(([label, query]) => (
          <li key={query}>
            <a className="button-link secondary" href={list + query} target="_blank">
              {label}
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}

function CallList({ ids, empty }: { ids: string[]; empty: string }) {
  const t = CALLS[useLang()];
  const calls = useCalls(ids);
  const [all, setAll] = useState(false);
  if (calls === undefined) return <p>{t.searching}</p>;
  if (calls === null) return <p className="error">{t.noData}</p>;
  if (!calls.length)
    return (
      <p>
        {empty} {t.coverage}
      </p>
    );
  return (
    <>
      <p className="no-evidence">{t.confirm}</p>
      <ul className="call-list">
        {(all ? calls : calls.slice(0, FIRST)).map((c) => (
          <CallItem key={c.id} call={c} />
        ))}
      </ul>
      {!all && calls.length > FIRST && (
        <button type="button" className="secondary" onClick={() => setAll(true)}>
          {t.more(calls.length - FIRST)}
        </button>
      )}
    </>
  );
}

export function RelatedCalls({ ids }: { ids: string[] }) {
  const lang = useLang();
  const t = CALLS[lang];
  return (
    <div className="panel related-calls">
      <h2>{t.relatedHeading}</h2>
      <p className="no-evidence">{t.relatedNote}</p>
      <CallList ids={ids} empty={t.relatedNone} />
      <p>
        <a href={localePath(lang, CALLS_PATH)} target="_blank">
          {t.all}
        </a>
      </p>
    </div>
  );
}

/** Failures with something of their own to say; the rest is "cannot be read right now". */
const OWN_WORDS = ["rate_hour", "rate_day", "global_day", "budget_month", "budget_day", "network"];

export default function CallsResults({ search }: { search: CallsSearch }) {
  const lang = useLang();
  const t = CALLS[lang];
  const sep = lang === "en" ? ", " : "、";
  const { ids, read, failure } = search;
  if (search.running) return <p role="status">{t.searching}</p>;
  if (failure)
    return (
      <div className="panel">
        {failure.code && OWN_WORDS.includes(failure.code) && (
          <p className="error" role="alert">
            {failureText(failure, lang)}
          </p>
        )}
        <p role="status">{t.unreadable}</p>
        <FilterLinks />
      </div>
    );
  if (!ids || !read) return null;
  const subject = [...new Set([...read.labels, ...read.title_words.map((w) => w.toLowerCase())])];
  const dates = [read.deadline_from && t.from(read.deadline_from), read.deadline_to && t.to(read.deadline_to)].filter(Boolean);
  return (
    <>
      <div className="panel">
        <h2>{t.read}</h2>
        {!subject.length && !read.kinds.length && !dates.length && <p>{t.readNothing}</p>}
        <ul className="call-read">
          {subject.length > 0 && (
            <li>
              <strong>{t.readSubject}</strong> <span lang="en">{subject.join(", ")}</span>
            </li>
          )}
          {read.kinds.length > 0 && (
            <li>
              <strong>{t.readKind}</strong> {read.kinds.map((k) => t.kinds[k]).join(sep)}
            </li>
          )}
          {dates.length > 0 && (
            <li>
              <strong>{t.readDeadline}</strong> {dates.join(sep)}
            </li>
          )}
        </ul>
      </div>
      <div className="panel">
        <h2>{ids.length > 0 ? t.found(ids.length) : t.none}</h2>
        <CallList key={ids.join()} ids={ids} empty="" />
        <FilterLinks />
      </div>
    </>
  );
}
