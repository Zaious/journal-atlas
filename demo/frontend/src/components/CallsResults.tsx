/**
 * Open calls on the home page: the answer to a sentence, and the few shown
 * under a recommendation. Its own chunk, loaded when one of them is needed.
 * The records come from /calls/data.json, a file of this site; the API only
 * said which.
 */
import { useEffect, useState } from "react";
import type { Call, CallKind, CallsData, EntryCall } from "../calls";
import { localePath, useLang } from "../i18n";
import { CALLS } from "../locales/calls";
import { failureText, type Failure } from "../locales/results";
import { CALLS_PATH } from "../site";
import { CallItem, EntryCallItem } from "./CallItem";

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
  /** What the entries record, and ids with nothing found behind them. */
  entries?: EntryCall[];
  unchecked?: string[];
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

type File = "data" | "unchecked";
const loading = new Map<File, Promise<CallsData>>();
function loadData(file: File): Promise<CallsData> {
  let data = loading.get(file);
  if (!data) {
    data = fetch(`${CALLS_PATH}${file}.json`, { cache: "no-cache" }).then((r) => {
      if (!r.ok) throw new Error(String(r.status));
      return r.json() as Promise<CallsData>;
    });
    loading.set(file, data);
    data.catch(() => loading.delete(file));
  }
  return data;
}

/** undefined while loading, null when it failed. */
function useCalls(ids: string[], file: File): Call[] | null | undefined {
  const [data, setData] = useState<CallsData | null>();
  useEffect(() => {
    loadButtons();
    loadData(file).then(setData, () => setData(null));
  }, [file]);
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

function EntryList({ entries }: { entries: EntryCall[] }) {
  const t = CALLS[useLang()];
  const [all, setAll] = useState(false);
  useEffect(loadButtons, []);
  return (
    <>
      <h3>{t.fromVenues}</h3>
      <ul className="call-list">
        {(all ? entries : entries.slice(0, FIRST)).map((c) => (
          <EntryCallItem key={c.entry + c.kind} call={c} />
        ))}
      </ul>
      {!all && entries.length > FIRST && (
        <button type="button" className="secondary" onClick={() => setAll(true)}>
          {t.more(entries.length - FIRST)}
        </button>
      )}
    </>
  );
}

/** Folded, and only then loaded. */
function Unchecked({ ids }: { ids: string[] }) {
  const t = CALLS[useLang()];
  const [open, setOpen] = useState(false);
  return (
    <details className="calls-unchecked" onToggle={(e) => e.currentTarget.open && setOpen(true)}>
      <summary>{t.unchecked(ids.length)}</summary>
      {open && <CallList ids={ids} file="unchecked" />}
    </details>
  );
}

function CallList({ ids, file = "data" }: { ids: string[]; file?: File }) {
  const t = CALLS[useLang()];
  const calls = useCalls(ids, file);
  const [all, setAll] = useState(false);
  if (calls === undefined) return <p>{t.searching}</p>;
  if (calls === null) return <p className="error">{t.noData}</p>;
  return (
    <>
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

export function RelatedCalls({ ids, entries }: { ids: string[]; entries: EntryCall[] }) {
  const lang = useLang();
  const t = CALLS[lang];
  return (
    <div className="panel related-calls">
      <h2>{t.relatedHeading}</h2>
      <p className="no-evidence">{t.relatedNote}</p>
      {!ids.length && !entries.length ? (
        <p>
          {t.relatedNone} {t.coverage}
        </p>
      ) : (
        <p className="no-evidence">{t.confirm}</p>
      )}
      {entries.length > 0 && <EntryList entries={entries} />}
      {ids.length > 0 && (
        <>
          <h3>{t.fromSites}</h3>
          <CallList ids={ids} />
        </>
      )}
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
  const { ids, read, failure, entries = [], unchecked = [] } = search;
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
        <h2>{ids.length + entries.length > 0 ? t.found(ids.length + entries.length) : t.none}</h2>
        <p className="no-evidence">{ids.length + entries.length > 0 ? t.confirm : t.coverage}</p>
        {entries.length > 0 && <EntryList entries={entries} />}
        {ids.length > 0 && (
          <>
            <h3>{t.fromSites}</h3>
            <CallList ids={ids} />
          </>
        )}
        {unchecked.length > 0 && <Unchecked ids={unchecked} />}
        <FilterLinks />
      </div>
    </>
  );
}
