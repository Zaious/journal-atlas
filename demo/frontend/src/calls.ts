/**
 * Open calls for papers as the site shows them: the shape of one record, and
 * how it is cut from data/calls-for-papers/calls.json at build time.
 *
 * prerender.js writes the result to /calls/data.json; the home page reads that
 * file and the API answers with ids. What each field means is in that folder's
 * README. A call that nothing could be checked about is not shown.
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
  /** On conference lists that people keep by hand, each with the official page. */
  | { type: "list"; lists: string[] }
  | { type: "journal"; name: string; publisher: string | null; lists: string[]; byName: boolean; onlyOpenAlex: boolean }
  /** `how`: the call's own page is on the host's site, or a listing merely names the host. */
  | { type: "host"; name: string; how: "address" | "page" | "listed"; page?: string };

/** What an entry says about fees (author_fees.py, which says what each field means). null: not stated. */
export interface Fee {
  /** The one answer of lists, filters and counts. "free": usually free, by the entry's words or because a paper can appear by subscription with no charge on record. */
  answer: "free" | "charged" | "unknown";
  /** "no": the entry says that authors pay nothing on some route. */
  pay: "yes" | "no" | null;
  route: "open" | "subscription" | null;
  open_access: string | null;
  submission: string | null;
  asks_to_submit: boolean | null;
  publication: string | null;
  /** What authors abroad pay instead of a price in New Taiwan dollars. */
  abroad: string | null;
  page: string | null;
  page_unpriced: boolean;
  donation: boolean;
  /** An amount above differs by author or by kind of paper; the entry's Open Access section says how. */
  conditions: boolean;
  /** The amounts that not every author owes. */
  some: ("submission" | "publication" | "page")[];
  /** Charges that depend on the paper, said beside the answer. `over` null: over the limit. */
  extra: (
    | { kind: "page"; amount: string; over: number | null }
    | { kind: "colour"; amount: string; print: boolean }
    | { kind: "words"; amount: string; each: string; over: string }
    | { kind: "editing"; amount: string }
    | { kind: "references" }
  )[];
}

/** What an entry says about sending something to its venue (venue_terms.py). null: not stated. */
export interface Terms {
  field: string;
  publisher: string | null;
  fee: Fee;
  words: number | null;
  characters: number | null;
  ai_text: "banned" | "editing_only" | "limited" | null;
  /** Where ai_text is null: what else the entry records (ai_notice.py). For display only: the filter and the scores go by ai_text. */
  ai_notice: { kind: "disclose"; by: "journal" | "conference" | "publisher" | "cited" } | { kind: "silent" } | { kind: "not_a_target" }
    | { kind: "writing"; by: "no_disclosure" | "allowed" | "polishing" | "research" | "authorship" | "authorship_research" | "short_type" }
    | { kind: "unknown"; by: "refused" | "unread" | "unpublished" | "two_rules" } | null;
  /** What the entry says about AI; null when it records no rule. */
  /** Where the entry gives no word count: what it does say about length, in its own words. */
  length_note: string | null;
  ai_policy: string | null;
}

/** Whether a rule refuses a text drafted by AI: the wording and the filter both go by this. */
export const REFUSES_DRAFTS: Record<NonNullable<Terms["ai_text"]>, boolean> = { banned: true, editing_only: true, limited: false };

/** The subject areas a reader picks from, in the order shown. */
export const AREAS = ["biomed", "engineering", "hci", "computing", "humanities-social", "business-economics", "education", "multidisciplinary"] as const;
export type Area = (typeof AREAS)[number];
const AREA_OF_FIELD: Record<string, Area> = {
  medical: "biomed",
  biology: "biomed",
  physics: "engineering",
  environment: "engineering",
  hci: "hci",
  ml: "computing",
  nlp: "computing",
  "data-mining": "computing",
  "ai-society": "computing",
  "game-studies": "computing",
  "library-science": "computing",
  philosophy: "humanities-social",
  psychology: "humanities-social",
  "cognitive-science": "humanities-social",
  sociology: "humanities-social",
  anthropology: "humanities-social",
  "political-science": "humanities-social",
  communication: "humanities-social",
  linguistics: "humanities-social",
  "qualitative-methods": "humanities-social",
  economics: "business-economics",
  management: "business-economics",
  education: "education",
  multidisciplinary: "multidisciplinary",
};
/** An entry's folder names its field, so every folder needs an area. */
export function areaOfField(field: string): Area {
  const area = AREA_OF_FIELD[field];
  if (!area) throw new Error(`calls: the field "${field}" has no area in calls.ts`);
  return area;
}
export const areaOf = (terms: Terms | null | undefined): Area | null => (terms ? areaOfField(terms.field) : null);

/**
 * Computing conferences come from lists that say which are on human-computer
 * interaction: one lists nothing else, the other files them under "HI".
 */
const onHciList = (raw: { sources: { site: string; url: string }[] }) =>
  raw.sources.some((s) => s.site === "hci-deadlines" || (s.site === "ccfddl" && s.url.includes("/conference/HI/")));

/** What a conference takes: an abstract alone, a paper, or only late contributions. */
export type Submit = "abstract" | "paper" | "late";

/**
 * What becomes of an accepted paper (cfp/outcome.py, which says what each means).
 * "selected": some papers are invited to a journal or volume afterwards and reviewed again.
 */
export const OUTCOMES = ["journal", "proceedings", "selected", "abstracts", "none", "unstated"] as const;
export type OutcomeType = (typeof OUTCOMES)[number];
export interface Outcome {
  results: { type: OutcomeType; where?: string }[];
  pages: string[];
  read: string;
}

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
  area: Area | null;
  submit: Submit | null;
  /** null: nobody has looked yet, which is not "nothing is published". */
  outcome: Outcome | null;
  /** The full name of a conference whose title is an acronym. */
  series: string | null;
  /** What is due on the deadline, and the day the paper follows an abstract. */
  due: Due | null;
  paperDue: string | null;
  /** Where the deadline is for one part of the program only: "poster", "talk". */
  part: string | null;
  /** A date before the main deadline, for one part or some submissions. */
  earlier: { date: string; part: string | null } | null;
  /** The source marks its dates as provisional. */
  provisional: boolean;
  terms: Terms | null;
}

/** What an author hands in on a date. */
export type Due = "proposal" | "abstract" | "manuscript";

/**
 * A special issue or deadline that an entry records, read on the venue's own
 * page (query_calls.py). With a `title` it is one special issue; without one,
 * the entry's own sentence about its calls.
 */
export interface EntryCall {
  id: string;
  title: string | null;
  /** What is due on `next_date`, when the page says so. */
  due: Due | null;
  later: { date: string; for: Due | null }[];
  venue: string;
  entry: string;
  kind: "special-issue" | "conference";
  next_date: string;
  text: string;
  urls: string[];
  read: string | null;
  outcome: Outcome | null;
  terms: Terms | null;
}

export interface SourceInfo {
  site: string;
  home: string;
  read: string;
  name?: string;
  licence?: { name: string; url: string };
}

export interface CallsData {
  asOf: string;
  calls: Call[];
}

export const SITE_NAMES: Record<string, string> = { philevents: "PhilEvents", upenn: "UPenn CFP", linguistlist: "LINGUIST List", "conference-map": "Conference Map", "hci-deadlines": "hci-deadlines", ccfddl: "CCF Deadlines", "venue-radar": "Venue Radar", springer: "Springer Nature Link", "taylor-francis": "Taylor & Francis", elsevier: "ScienceDirect", wiley: "Wiley Online Library", sage: "Sage Journals", oxford: "Oxford Academic", cambridge: "Cambridge Core", apa: "APA Journals", informs: "INFORMS PubsOnLine", aom: "Academy of Management", aaa: "American Accounting Association" };
/** The site's name; a call that was read by hand goes by the host of its page. */
export const siteName = (site: string, url?: string) => (site === "by-hand" && url ? new URL(url).host : SITE_NAMES[site] ?? site);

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

/** An abstract that comes before a paper, told apart from a paper's own date, and what is due before the main deadline. */
function dueOn(raw: any, asOf: string): Pick<Call, "due" | "paperDue" | "part" | "earlier"> {
  const dates: any[] = (raw.dates ?? []).filter((d: any) => d.track !== "invited");
  const onDeadline = dates.filter((d) => d.date === raw.deadline);
  const main = onDeadline.find((d) => d.track === "regular") ?? onDeadline[0];
  const due = main?.for;
  const first = dates.filter((d) => d.date >= asOf && d.date < raw.deadline).sort((a, b) => a.date.localeCompare(b.date))[0];
  const paper = due === "abstract" && raw.submit === "paper" ? dates.find((d) => d.for === "paper" && d.date >= raw.deadline) : null;
  return { due: due === "abstract" ? "abstract" : due === "paper" ? "manuscript" : null, paperDue: paper?.date ?? null, part: main?.part ?? null, earlier: first ? { date: first.date, part: first.part ?? null } : null };
}

function basisOf(raw: any): Basis {
  const check = raw.verification;
  const signals: any[] = check.signals ?? [];
  if (check.status === "entry") return { type: "entry" };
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
  const curated = signals.filter((s) => s.source === "curated-list").map((s) => siteName(s.site));
  if (curated.length) return { type: "list", lists: curated };
  throw new Error(`calls: ${raw.id} is ${check.status} with no signal this page can describe`);
}

/** In order of deadline, but after two calls of one publisher the next of another comes first, if it is due within two weeks of its turn. */
export function spread<T>(rows: T[], day: (row: T) => string, publisher: (row: T) => string | null): T[] {
  const left = [...rows].sort((a, b) => day(a).localeCompare(day(b)));
  const out: T[] = [];
  while (left.length) {
    const house = publisher(left[0]);
    let next = 0;
    if (house && out.length > 1 && out.slice(-2).every((r) => publisher(r) === house)) {
      const other = left.findIndex((r) => publisher(r) !== house);
      if (other > 0 && Date.parse(day(left[other])) - Date.parse(day(left[0])) <= 14 * 86400000) next = other;
    }
    out.push(...left.splice(next, 1));
  }
  return out;
}

/** The open calls whose venue or host could be checked, by deadline. */
export function publicCalls(file: any, terms: Record<string, Terms>): CallsData {
  const open = (file.calls as any[]).filter((c) => c.deadline && c.deadline >= file.as_of && c.verification.status !== "unverified");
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
          area: onHciList(c) ? "hci" : areaOf(terms[c.venue]) ?? c.area ?? null,
          submit: c.submit ?? null,
          outcome: c.outcome ?? null,
          series: c.dates && c.series && !c.title.includes(c.series) ? c.series : null,
          ...dueOn(c, file.as_of),
          provisional: /\bprovisional\b/i.test(c.note ?? ""),
          terms: terms[c.venue] ?? null,
          sources: c.sources.map((s: any) => ({ site: s.site, url: s.url, read: s.read, deadline: s.deadline ?? null })),
        }))
        .sort((a, b) => a.deadline.localeCompare(b.deadline) || a.title.localeCompare(b.title, "en"));
  return { asOf: file.as_of, calls: records };
}
