/**
 * The subscription files: new calls and deadlines per area, and the weekly
 * pages. Written by prerender.js, so a feed is as new as the page it belongs
 * to. A reader fetches it; nobody signs up for anything.
 */
import { AREAS, areaOf, type Area, type CallsData, type Due, type EntryCall, type Terms } from "./calls";
import { LANG_TAG, localePath, type Lang } from "./i18n";
import { aiInList, aiLead, CALLS } from "./locales/calls";
import { LENGTH_NOTES_ZH } from "./locales/length-notes";
import { absoluteUrl, CALLS_PATH, SITE } from "./site";

/** A newer call pushes the oldest out; what is pushed out is still on /calls/. */
const NEWEST = 500;
export type FeedName = "all" | Area;
export const FEED_NAMES: FeedName[] = ["all", ...AREAS];
export const callsFeed = (lang: Lang, name: FeedName) => localePath(lang, `${CALLS_PATH}feeds/${name}.xml`);
/** There is none for "all": hundreds of deadlines would bury a calendar. */
export const callsCalendar = (lang: Lang, name: Area) => localePath(lang, `${CALLS_PATH}feeds/${name}.ics`);

interface FeedCall {
  id: string;
  title: string;
  venue: string | null;
  deadline: string;
  due: Due | null;
  /** The day it was first seen here; null where that is not on record. */
  seen: string | null;
  url: string;
  area: Area | null;
  terms: Terms | null;
}

/** What /calls/ lists, one row per call. A row that describes several calls in a sentence is no call of its own. */
export function feedCalls(raw: { calls: { id: string; sources: { first_seen: string }[] }[] }, data: CallsData, entries: EntryCall[]): FeedCall[] {
  const first = new Map(raw.calls.map((c) => [c.id, c.sources.map((s) => s.first_seen).sort()[0]]));
  const listed = data.calls.map((c) => ({ id: c.id, title: c.title, venue: c.venueName ?? c.organizer, deadline: c.deadline, due: c.due, seen: first.get(c.id) ?? null, url: c.official ?? c.sources[0].url, area: c.area, terms: c.terms }));
  const own = entries
    .filter((c) => c.title || c.kind === "conference")
    .map((c) => ({ id: c.id, title: c.title ?? c.venue, venue: c.title ? c.venue : null, deadline: c.next_date, due: c.due, seen: c.read, url: c.urls[0] ?? absoluteUrl(`/journals/${c.entry}/`), area: areaOf(c.terms), terms: c.terms }));
  return [...listed, ...own];
}

// eslint-disable-next-line no-control-regex -- XML 1.0 forbids them, escaped or not
const xml = (s: string) => s.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const rfc822 = (day: string) => new Date(`${day}T00:00:00Z`).toUTCString();

interface Item {
  title: string;
  link: string;
  guid: string;
  day: string;
  text: string;
}

export function rss(lang: Lang, channel: { title: string; text: string; page: string; self: string }, items: Item[]): string {
  const rows = items.map((i) => `<item>\n<title>${xml(i.title)}</title>\n<link>${xml(i.link)}</link>\n<guid isPermaLink="false">${xml(i.guid)}</guid>\n<pubDate>${rfc822(i.day)}</pubDate>\n<description>${xml(i.text)}</description>\n</item>\n`);
  return `<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n<title>${xml(channel.title)}</title>\n<link>${xml(absoluteUrl(channel.page))}</link>\n<atom:link href="${xml(absoluteUrl(channel.self))}" rel="self" type="application/rss+xml"/>\n<description>${xml(channel.text)}</description>\n<language>${LANG_TAG[lang]}</language>\n${rows.join("")}</channel>\n</rss>\n`;
}

interface FeedWords {
  new: (area: string | null) => string;
  newText: string;
  due: (area: string) => string;
  goBy: string;
  stop: string;
  colon: string;
}

const WORDS: Record<Lang, FeedWords> = {
  en: {
    new: (area) => `New calls for papers${area ? `: ${area}` : ""} | ${SITE.name}`,
    newText: "Calls for papers in the order in which they were added here. One can have been announced earlier. Dates can change: go by the official page.",
    due: (area) => `Deadlines: ${area} | ${SITE.name}`,
    goBy: "Dates can change: go by the official page.",
    stop: ". ",
    colon: ": ",
  },
  "zh-Hant": {
    new: (area) => `新徵稿${area ? `：${area}` : ""}｜${SITE.name}`,
    newText: "依加入本站的先後列出的徵稿，原公告可能更早。日期可能有變，以官方頁為準。",
    due: (area) => `徵稿截止日：${area}｜${SITE.name}`,
    goBy: "日期可能有變，以官方頁為準。",
    stop: "。",
    colon: "：",
  },
};

/** What is due on the deadline: "Abstract due: ", "Deadline: ". */
const leadOf = (c: FeedCall, lang: Lang) => (c.due ? CALLS[lang].dueFor[c.due].trim() + (lang === "en" ? " " : "") : CALLS[lang].deadline + WORDS[lang].colon);

/** Venue, deadline and the three answers from the venue's entry, as beside the call on the page. */
function described(c: FeedCall, lang: Lang, withDate: boolean): string {
  const t = CALLS[lang], terms = c.terms;
  const note = terms?.length_note && ((lang === "zh-Hant" && LENGTH_NOTES_ZH[terms.length_note]) || terms.length_note);
  const length = terms?.words ? t.words(terms.words.toLocaleString("en")) : terms?.characters ? t.characters(terms.characters.toLocaleString("en")) : note || t.notStated;
  const said = [c.venue, withDate && leadOf(c, lang) + c.deadline, terms && `${t.fee} ${t.feeAnswer(terms.fee)}`, terms && `${t.length} ${length}`, terms && `${aiLead(t, terms)} ${aiInList(t, terms)}`];
  return (said.filter(Boolean).join(WORDS[lang].stop) + WORDS[lang].stop.trim()).replace(/：\s+/g, "：");
}

/** New calls, the newest first. */
export function callsRss(lang: Lang, name: FeedName, calls: FeedCall[]): string {
  const rows = calls
    .filter((c) => c.seen && (name === "all" || c.area === name))
    .sort((a, b) => b.seen!.localeCompare(a.seen!) || a.deadline.localeCompare(b.deadline) || a.id.localeCompare(b.id))
    .slice(0, NEWEST);
  return rss(
    lang,
    { title: WORDS[lang].new(name === "all" ? null : CALLS[lang].areas[name]), text: WORDS[lang].newText, page: localePath(lang, CALLS_PATH), self: callsFeed(lang, name) },
    rows.map((c) => ({ title: c.title, link: c.url, guid: `journal-atlas:${c.id}`, day: c.seen!, text: described(c, lang, true) })),
  );
}

const escaped = (s: string) => s.replace(/[\\;,]/g, (c) => `\\${c}`).replace(/[\r\n]+/g, " ");
/** RFC 5545: no line longer than 75 octets, the space of a continued one included. As in public/calls.js. */
function fold(line: string): string {
  let size = 0;
  return Array.from(line, (c) => {
    const bytes = new TextEncoder().encode(c).length;
    const next = size + bytes > 75;
    size = next ? 1 + bytes : size + bytes;
    return (next ? "\r\n " : "") + c;
  }).join("");
}

/** The deadlines of one area, without reminders: a subscriber did not choose each of them. */
export function callsIcs(lang: Lang, name: Area, calls: FeedCall[], asOf: string): string {
  const flat = (day: string) => day.replace(/-/g, "");
  const events = calls
    .filter((c) => c.area === name)
    .sort((a, b) => a.deadline.localeCompare(b.deadline) || a.id.localeCompare(b.id))
    .flatMap((c) => [
      "BEGIN:VEVENT",
      `UID:${c.id}@journal-atlas.chroniclecore.com`,
      `DTSTAMP:${flat(asOf)}T000000Z`,
      `DTSTART;VALUE=DATE:${flat(c.deadline)}`,
      `DTEND;VALUE=DATE:${flat(new Date(Date.parse(c.deadline) + 86400000).toISOString().slice(0, 10))}`,
      `SUMMARY:${escaped(leadOf(c, lang) + c.title)}`,
      `DESCRIPTION:${escaped(`${described(c, lang, false)} ${WORDS[lang].goBy} ${c.url}`)}`,
      `URL:${c.url}`,
      "TRANSP:TRANSPARENT",
      "END:VEVENT",
    ]);
  const title = escaped(WORDS[lang].due(CALLS[lang].areas[name]));
  return ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Journal Atlas//Calls//EN", `NAME:${title}`, `X-WR-CALNAME:${title}`, "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D", ...events, "END:VCALENDAR", ""].map(fold).join("\r\n");
}
