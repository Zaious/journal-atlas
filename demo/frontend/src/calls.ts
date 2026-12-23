/**
 * Open calls for papers as the site shows them: the shape of one record, and
 * how it is cut from data/calls-for-papers/calls.json at build time.
 *
 * prerender.js writes the result to /calls/data.json; the home page reads that
 * file and the API answers with ids. What each field means is in that folder's
 * README. A call that nothing could be checked about stands apart, folded away,
 * in /calls/unchecked.json.
 */

export type CallKind = "journal" | "conference" | "workshop" | "other";

/** The same grouping as KINDS in demo/backend/calls.py. */
const KIND_OF: Record<string, CallKind> = {
  "special-issue": "journal",
  "journal-call": "journal",
  publication: "journal",
  conference: "conference",
  workshop: "workshop",
};

/** What stands behind the venue or the host of a call. */
export type Basis =
  | { type: "entry" }
  | { type: "none" }
  | { type: "journal"; name: string; publisher: string | null; lists: string[]; byName: boolean; onlyOpenAlex: boolean }
  /** `how`: the call's own page is on the host's site, or a listing merely names the host. */
  | { type: "host"; name: string; how: "address" | "page" | "listed"; page?: string };

export interface CallSource {
  site: string;
  url: string;
  read: string;
  deadline: string | null;
}

export interface Call {
  id: string;
  title: string;
  kind: CallKind;
  deadline: string;
  extended: boolean;
  venue: string | null;
  venueName: string | null;
  organizer: string | null;
  place: string | null;
  mode: string | null;
  start: string | null;
  end: string | null;
  topics: string[];
  official: string | null;
  basis: Basis;
  sources: CallSource[];
}

/** A special issue or deadline that an entry records (search_entries in query_calls.py). */
export interface EntryCall {
  venue: string;
  entry: string;
  kind: "special-issue" | "conference";
  next_date: string;
  text: string;
  urls: string[];
  read: string | null;
}

export interface SourceInfo {
  site: string;
  home: string;
  read: string;
}

export interface CallsData {
  asOf: string;
  calls: Call[];
}

export const SITE_NAMES: Record<string, string> = { philevents: "PhilEvents", wikicfp: "WikiCFP" };
/** Sites whose licence asks to be named with what is taken from them. */
export const SITE_LICENCES: Record<string, { name: string; url: string }> = {
  wikicfp: { name: "CC BY-SA 3.0", url: "https://creativecommons.org/licenses/by-sa/3.0/" },
};
export const siteName = (site: string) => SITE_NAMES[site] ?? site;

/* eslint-disable @typescript-eslint/no-explicit-any -- the JSON is checked by validate_calls.py */
const LIST_NAMES: Record<string, string> = {
  openalex: "OpenAlex",
  doaj: "DOAJ",
  jufo: "JUFO",
  "norwegian-register": "Norwegian Register",
  cas: "CAS",
};

/** "1. multi-agent systems" is numbered in its listing only. */
const subject = (topic: string) => topic.replace(/^\d+[.)]\s*/, "").trim();

function basisOf(raw: any): Basis {
  const check = raw.verification;
  const signals: any[] = check.signals ?? [];
  if (check.status === "entry") return { type: "entry" };
  if (check.status === "unverified") return { type: "none" };
  if (check.matched_by) {
    const lists = signals
      .filter((s) => LIST_NAMES[s.source])
      .map((s) => [LIST_NAMES[s.source], s.level ?? s.zone].filter(Boolean).join(" "));
    // As in demo/backend/calls.py: a level of 0 or X is that list saying no.
    const ranked = signals.some(
      (s) => ["doaj", "cas"].includes(s.source) || (["jufo", "norwegian-register"].includes(s.source) && ["1", "2", "3"].includes(s.level)),
    );
    return { type: "journal", name: check.name, publisher: check.publisher ?? null, lists, byName: check.matched_by === "name", onlyOpenAlex: !ranked };
  }
  const page = signals.find((s) => s.basis === "host-page");
  if (page) return { type: "host", name: page.name, how: "page", page: page.page };
  const address = signals.find((s) => s.basis === "address") ?? signals.find((s) => s.source === "address");
  if (address) return { type: "host", name: address.name ?? address.society ?? address.host, how: "address" };
  const listed = signals.find((s) => s.basis === "listed-host");
  if (listed) return { type: "host", name: listed.listed_as ?? listed.name, how: "listed" };
  throw new Error(`calls: ${raw.id} is ${check.status} with no signal this page can describe`);
}

/** The open calls by deadline: the checked ones, and those with nothing found behind them. */
export function publicCalls(file: any): { data: CallsData; unchecked: Call[] } {
  const open = (file.calls as any[]).filter((c) => c.deadline && c.deadline >= file.as_of);
  const records: Call[] = open
        .map((c) => ({
          id: c.id,
          title: c.title,
          kind: KIND_OF[c.kind] ?? "other",
          deadline: c.deadline,
          extended: Boolean(c.extended),
          venue: c.venue ?? null,
          venueName: c.venue_name ?? null,
          organizer: c.organizer ?? null,
          place: [c.event?.city, c.event?.country].filter(Boolean).join(", ") || null,
          mode: c.event?.mode ?? null,
          start: c.event?.start ?? null,
          end: c.event?.end ?? null,
          topics: [...new Map((c.topics as string[]).map(subject).map((t) => [t.toLowerCase(), t])).values()],
          official: c.official_url ?? null,
          basis: basisOf(c),
          sources: c.sources.map((s: any) => ({ site: s.site, url: s.url, read: s.read, deadline: s.deadline ?? null })),
        }))
        .sort((a, b) => a.deadline.localeCompare(b.deadline) || a.title.localeCompare(b.title, "en"));
  return {
    unchecked: records.filter((c) => c.basis.type === "none"),
    data: { asOf: file.as_of, calls: records.filter((c) => c.basis.type !== "none") },
  };
}
