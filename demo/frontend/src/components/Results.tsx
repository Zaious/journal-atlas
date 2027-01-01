/**
 * Everything a search returns, as its own chunk: the Markdown renderer it
 * needs is the largest part of the old bundle, and a visitor who only reads
 * the page never uses it. pages/Home.tsx holds the state and loads this file
 * as soon as the page is idle, so it is there before the first answer is.
 */
import { Suspense, lazy, Fragment, useRef, useState, type FormEvent } from "react";
import { getTopicNames } from "../api";
import { ChunkBoundary } from "./ChunkBoundary";
import { MissingLine } from "./MissingLine";
import ReactMarkdown from "react-markdown";
import { localePath, useLang } from "../i18n";
import { englishShareNote, languageLabel, languageNames, leftOutLine, type LanguageClass, type LanguageItem, type LeftOut } from "../language";
import { HOME, type StartingPoint } from "../locales/home";
import type { EntryCall, Fee } from "../calls";
import { CALLS, feeLine } from "../locales/calls";
import { METER } from "../locales/meter";
import {
  RESULTS,
  appliedLine,
  failureText,
  rankingNote,
  ruledOutLine,
  unstatedText,
  warningText,
  type Applied,
  type Budget,
  type Conditions,
  type Failure,
  type RankingNote,
} from "../locales/results";
import { tierName } from "../locales/tiers";
import { JOURNALS_PATH } from "../site";

const RelatedCalls = lazy(() => import("./CallsResults").then((m) => ({ default: m.RelatedCalls })));

export interface ParsedPaper {
  topics: string[];
  methodology: string | null;
  /** The method as the journals' tables name it. */
  methodology_matched?: string | null;
  sensitive_content: string[];
  fields: string[];
  /** Every attribute the search acts on; absent from a server older than 2026-12-23. */
  applied?: Applied[];
}

interface TopicEvidence {
  name: string;
  count: number;
}

export interface Candidate {
  name: string;
  score: number;
  coverage?: number;
  tier: string;
  disputes: string[];
  top_topics: TopicEvidence[];
  // From the entry's Identity table. Any of these can be absent: the corpus
  // records a missing value as a blank rather than filling it, and a
  // conference has no ISSN to give. Render only what came back.
  venue_type?: string | null;
  publisher?: string | null;
  issn?: string | null;
  url?: string | null;
  // How many other candidates share this one's exact six-dimension profile.
  // Non-zero means the order between them came out of nothing, and saying so
  // is cheaper than letting the reader infer a ranking that is not there.
  tied_with?: number;
  // Absent from a server older than 2026-12-21.
  language_class?: LanguageClass;
  submission_languages?: LanguageItem[];
  english_share?: string | null;
  // Whether the venue is listed for its topics. Null when the description
  // named none; absent from a server older than 2026-12-22.
  topic_basis?: "match" | "none" | "no-data" | null;
  // Absent from a server older than 2026-12-23.
  slug?: string;
  publication_status?: "dormant" | "paused" | null;
  // The fee as the calls page and the venue's own page give it. This and the
  // next two are absent from a server older than 2026-12-25.
  fee?: Fee;
  wants_open_access?: boolean;
  /** The budget is enough only with a waiver, an agreement or an exemption. */
  needs_waiver?: boolean;
  /** The paper's subject that the venue says it does not take; absent from a server older than 2026-12-31. */
  not_taken?: string | null;
  /** It is below a venue with a lower score because it matches only part of the topics. */
  partial_topics?: boolean;
  warnings?: { code: string; text: string }[];
}

export interface Followup {
  q: string;
  a: string;
}

/** What one search has produced so far. */
export interface SearchState {
  start: StartingPoint;
  paper: ParsedPaper | null;
  unstated: string[];
  unstatedKeys: string[];
  candidates: Candidate[] | null;
  leftOutForLanguage: LeftOut | null;
  leftOut: { reason: string; count: number }[];
  /** What to know before trusting the order; empty from an older server. */
  notes: RankingNote[];
  /** Ids of a few open calls on the subject; null from a server that sends none. */
  calls: string[] | null;
  /** What the entries of the recommended venues record. */
  entryCalls: EntryCall[];
  text: string;
  failure: Failure | null;
}

interface Props {
  search: SearchState;
  running: boolean;
  onConditions: (conditions: Conditions) => void;
  followups: Followup[];
  followupsLeft: number;
  followupBusy: boolean;
  followupFailure: Failure | null;
  /** Resolves to false when the question was not answered, so it can be asked again. */
  onAsk: (question: string) => Promise<boolean>;
}

/** Why a venue has no topic match, or null when it has one or nothing says. */
const unmatched = (c: Candidate) => (c.topic_basis === "none" || c.topic_basis === "no-data" ? c.topic_basis : null);

/** The list in the order given, cut where matching and non-matching venues
 * meet. Matches come first, except when the author asked for multilingual
 * venues last: then there can be more than two runs. */
function topicRuns(candidates: Candidate[]): Candidate[][] {
  const runs: Candidate[][] = [];
  for (const c of candidates) {
    const run = runs.at(-1);
    if (run && !unmatched(run[0]) === !unmatched(c)) run.push(c);
    else runs.push([c]);
  }
  return runs;
}

/** Hostname only, so a long publisher URL does not wrap the card. */
function linkLabel(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

function tierClass(tier: string): string {
  if (tier.startsWith("Sourced")) return "tier-1";
  if (tier.startsWith("Estimated")) return "tier-2";
  if (tier.startsWith("AI-Researched")) return "tier-ai";
  return "tier-skeleton";
}

/** Limits that have a field in LimitsPanel, which says itself what is missing. */
const LIMIT_KEYS = ["budget", "word_count", "irb"];

function PaperPanel({ search }: { search: SearchState }) {
  const lang = useLang();
  const m = HOME[lang];
  const paper = search.paper!;
  const sep = lang === "en" ? ", " : "、";
  const unstated = search.unstated
    .map((text, i) => ({ text, key: search.unstatedKeys[i] }))
    .filter(({ key }) => !LIMIT_KEYS.includes(key));
  const applied = (paper.applied ?? []).map((a) => appliedLine(a, lang)).filter((a) => a !== null);
  return (
    <div className="panel">
      <h2>{m.readHeading}</h2>
      <p>
        <strong>{m.topics}</strong> {paper.topics.join(sep) || "—"}
        {(paper.methodology || search.start === "paper") && (
          <>
            <br />
            <strong>{m.methodology}</strong> {paper.methodology ?? "—"}
          </>
        )}
        {paper.sensitive_content.length > 0 && (
          <>
            <br />
            <strong>{m.sensitive}</strong> {paper.sensitive_content.join(sep)}
          </>
        )}
        {applied.map(({ label, text }) => (
          <Fragment key={label}>
            <br />
            <strong>
              {label}
              {lang === "en" ? ":" : "："}
            </strong>{" "}
            {text}
          </Fragment>
        ))}
      </p>
      {applied.length > 0 && <p className="no-evidence">{RESULTS[lang].appliedNote}</p>}
      {unstated.length > 0 && (
        <ul className="unstated-list">
          {unstated.map(({ text, key }) => (
            <li key={text}>{unstatedText(text, key, lang)}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

const MAX_TOPICS = 10;

/**
 * The topics the list is ranked by: each can be removed, and others added, by a
 * name on the knowledge base's list or in the visitor's own words.
 */
function TopicsField({ topics, draft, required, onTopics, onDraft }: {
  topics: string[];
  draft: string;
  required: boolean;
  onTopics: (topics: string[]) => void;
  onDraft: (draft: string) => void;
}) {
  const l = RESULTS[useLang()].limits;
  const [names, setNames] = useState<string[]>([]);
  const list = useRef<HTMLUListElement>(null);
  const input = useRef<HTMLInputElement>(null);

  function add() {
    onTopics(withDraft(topics, draft));
    onDraft("");
    input.current?.focus();
  }

  /** The button that was pressed is gone afterwards: the keyboard goes to the next one. */
  function remove(at: number) {
    const buttons = list.current?.querySelectorAll("button");
    (buttons?.[at + 1] ?? buttons?.[at - 1] ?? input.current)?.focus();
    onTopics(topics.filter((_, i) => i !== at));
  }

  return (
    <div className="topics-field" role="group" aria-labelledby="topics-label">
      <p className="topics-label" id="topics-label">{l.topics}</p>
      {topics.length > 0 && (
        <ul className="topics-list" ref={list}>
          {topics.map((name, i) => (
            <li key={name}>
              <span lang="en">{name}</span>
              <button type="button" aria-label={l.removeTopic(name)} title={l.removeTopic(name)} onClick={() => remove(i)}>
                <span aria-hidden="true">×</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {topics.length >= MAX_TOPICS ? (
        <p className="field-note">{l.topicsFull(MAX_TOPICS)}</p>
      ) : (
        <>
          <label htmlFor="topic-add">{l.addTopic}</label>
          <div className="topics-add">
            <input
              ref={input}
              id="topic-add"
              type="text"
              list="topic-names"
              autoComplete="off"
              maxLength={200}
              required={required}
              aria-describedby="topic-add-hint"
              value={draft}
              onFocus={() => void getTopicNames().then(setNames)}
              onChange={(e) => onDraft(e.target.value)}
              onKeyDown={(e) => {
                // Enter that ends the typing of a Chinese word is not this one.
                if (e.key !== "Enter" || e.nativeEvent.isComposing || !draft.trim()) return;
                e.preventDefault();
                add();
              }}
            />
            <button type="button" className="secondary" disabled={!draft.trim()} onClick={add}>
              {l.add}
            </button>
          </div>
          <datalist id="topic-names">
            {names.map((name) => (
              <option key={name} value={name} />
            ))}
          </datalist>
          <p className="field-note" id="topic-add-hint">{l.addTopicHint}</p>
        </>
      )}
    </div>
  );
}

function withDraft(topics: string[], draft: string): string[] {
  const name = draft.trim().replace(/\s+/g, " ");
  const there = topics.some((t) => t.toLowerCase() === name.toLowerCase());
  return !name || there || topics.length >= MAX_TOPICS ? topics : [...topics, name];
}

/**
 * The topics, and the three limits that rule venues out, set after a first
 * result instead of asked for before it. Starts from what was read, and is
 * mounted anew with every search, so it always shows what the list below was
 * made with.
 */
function LimitsPanel({ search, running, onConditions }: Pick<Props, "search" | "running" | "onConditions">) {
  const l = RESULTS[useLang()].limits;
  const read = (key: string) => search.paper?.applied?.find((a) => a.key === key)?.value;
  const characters = read("character_count") as number | undefined;
  const [budget, setBudget] = useState(String((read("budget") as Budget | undefined)?.usd ?? ""));
  const [length, setLength] = useState(String(read("word_count") ?? characters ?? ""));
  const [unit, setUnit] = useState(characters === undefined ? "words" : "characters");
  const [irb, setIrb] = useState(String(read("irb") ?? ""));
  const readTopics = search.paper?.topics ?? [];
  const [topics, setTopics] = useState(() => [...new Set(readTopics)]);
  const [draft, setDraft] = useState("");
  const missing = search.unstatedKeys.filter((k) => LIMIT_KEYS.includes(k)).map((k) => l.names[k]);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (running) return;
    const n = length === "" ? null : Number(length);
    // A name typed and not yet added is meant too.
    const wanted = withDraft(topics, draft);
    onConditions({
      topics: wanted.length ? wanted : null,
      methodology: search.paper?.methodology_matched ?? search.paper?.methodology ?? null,
      method_as_written: search.paper?.methodology ?? null,
      budget_usd: budget === "" ? null : Number(budget),
      word_count: unit === "words" ? n : null,
      character_count: unit === "characters" ? n : null,
      irb: irb === "" ? null : irb === "true",
    });
  }

  return (
    <form className="panel limits" onSubmit={submit} aria-labelledby="limits-heading">
      <h2 id="limits-heading">{l.heading}</h2>
      <TopicsField
        topics={topics}
        draft={draft}
        required={topics.length === 0 && readTopics.length > 0}
        onTopics={setTopics}
        onDraft={setDraft}
      />
      {missing.length > 0 && <p>{l.notApplied(missing)}</p>}
      <div className="limits-fields">
        <div>
          <label htmlFor="limit-budget">{l.budget}</label>
          <input
            id="limit-budget"
            type="number"
            inputMode="numeric"
            min={0}
            max={1000000}
            step={1}
            value={budget}
            onChange={(e) => setBudget(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="limit-length">{l.length}</label>
          <div className="limits-length">
            <input
              id="limit-length"
              type="number"
              inputMode="numeric"
              min={1}
              max={1000000}
              step={1}
              value={length}
              onChange={(e) => setLength(e.target.value)}
            />
            <select aria-label={l.unit} value={unit} onChange={(e) => setUnit(e.target.value)}>
              <option value="words">{l.words}</option>
              <option value="characters">{l.characters}</option>
            </select>
          </div>
        </div>
        <div>
          <label htmlFor="limit-irb">{l.irb}</label>
          <select id="limit-irb" value={irb} onChange={(e) => setIrb(e.target.value)}>
            <option value="">{l.irbUnsaid}</option>
            <option value="true">{l.irbYes}</option>
            <option value="false">{l.irbNo}</option>
          </select>
        </div>
      </div>
      <div className="limits-actions">
        <button type="submit" className="secondary" disabled={running}>
          {l.update}
        </button>
        <span className="field-note">{l.note}</span>
      </div>
    </form>
  );
}

function CandidateList({ candidates }: { candidates: Candidate[] }) {
  return (
    <ul className="candidate-list">
      {candidates.map((c) => (
        <CandidateCard key={c.name} c={c} />
      ))}
    </ul>
  );
}

/** For a direction: journals and conferences apart, and a plain sentence when
 * no conference matches. Each card says itself when its topics do not match. */
function ByKind({ search }: { search: SearchState }) {
  const r = RESULTS[useLang()];
  const isConference = (c: Candidate) => /^conference/i.test(c.venue_type ?? "");
  const journals = search.candidates!.filter((c) => !isConference(c));
  const conferences = search.candidates!.filter(isConference);
  const journalsOnly = search.paper?.applied?.some((a) => a.key === "venue_type" && a.value === "journals");
  return (
    <>
      {journals.length > 0 && (
        <>
          <h3>{r.journals}</h3>
          <CandidateList candidates={journals} />
        </>
      )}
      {!journalsOnly && (
        <>
          <h3>{r.conferences}</h3>
          {conferences.length > 0 ? <CandidateList candidates={conferences} /> : <p className="no-evidence">{r.noConference}</p>}
        </>
      )}
    </>
  );
}

function CandidateCard({ c }: { c: Candidate }) {
  const lang = useLang();
  const m = HOME[lang];
  const r = RESULTS[lang];
  const [isOpen, setOpen] = useState(false);
  const reason = unmatched(c);
  return (
    <li className="candidate-card">
      <button type="button" className="candidate-header" onClick={() => setOpen(!isOpen)} aria-expanded={isOpen}>
        <span className="candidate-name">
          <span className={`tier-badge ${tierClass(c.tier)}`}>{tierName(c.tier, lang)}</span>
          {c.disputes?.length > 0 && <span className="tier-badge tier-disputed">{m.disputedTag}</span>}
          {c.publication_status && <span className="tier-badge tier-disputed">{r[c.publication_status]}</span>}
          <span>
            {c.name}
            {reason && <span className="entry-tier topic-reason">{m.topicReason[reason]}</span>}
            {c.not_taken && <span className="entry-tier topic-reason">{m.notTaken(c.not_taken)}</span>}
            {c.fee && <span className="entry-tier candidate-fee">{feeLine(c.fee, !!c.wants_open_access, { waiver: !!c.needs_waiver, topics: !!c.partial_topics }, lang)}</span>}
          </span>
          {c.language_class && languageLabel(c.language_class, lang) && (
            <span className="entry-tier">
              {" "}
              {languageLabel(c.language_class, lang)} ({languageNames(c.submission_languages ?? [], lang)})
              {c.english_share && englishShareNote(c.english_share, lang)}
            </span>
          )}
        </span>
        <span className="score">
          {c.score.toFixed(1)}/100
          {c.coverage !== undefined && (
            <span className="coverage" title={m.evidencePctTitle}>
              {" "}· {m.evidencePct(Math.round(c.coverage * 100))}
            </span>
          )}
          {!!c.tied_with && c.tied_with > 0 && (
            <span className="coverage tied" title={m.tiedTitle(c.tied_with)}>
              {" "}· {m.tiedWith(c.tied_with)}
            </span>
          )}
        </span>
      </button>
      {isOpen && (
        <div className="candidate-evidence">
          {c.disputes?.length > 0 && (
            <ul className="dispute-list">
              {c.disputes.map((d) => (
                <li key={d}>
                  {m.disputedClaim} {d}
                </li>
              ))}
            </ul>
          )}
          {!!c.warnings?.length && (
            <ul className="dispute-list">
              {c.warnings.map((w) => (
                <li key={w.code + w.text}>{warningText(w, lang)}</li>
              ))}
            </ul>
          )}
          {/* Where no fee is on record the warning above says so, with the entry's words. */}
          {c.fee && !c.warnings?.some((w) => w.code === "fee_unread") && <p className="candidate-identity">{CALLS[lang].feeDetail(c.fee)}</p>}
          {(c.publisher || c.issn || c.url) && (
            <p className="candidate-identity">
              {c.publisher}
              {c.publisher && c.issn ? " · " : ""}
              {c.issn ? `ISSN ${c.issn}` : ""}
              {(c.publisher || c.issn) && c.url ? " · " : ""}
              {c.url && (
                <a href={c.url} target="_blank" rel="noopener noreferrer">
                  {linkLabel(c.url)}
                </a>
              )}
            </p>
          )}
          {c.top_topics.length > 0 ? (
            <ul className="topic-evidence-list">
              {c.top_topics.map((t) => (
                <li key={t.name}>
                  {t.name}
                  <span className="topic-count">{m.articles(t.count)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="no-evidence">{m.noTopicData}</p>
          )}
          {/* A new tab: this page keeps nothing, so leaving it loses the results. */}
          {c.slug && (
            <p className="candidate-entry">
              <a href={localePath(lang, `${JOURNALS_PATH}${c.slug}/`)} target="_blank">
                {r.readEntry}
                <span className="sr-only">
                  {" "}
                  ({c.name}, {r.newTab})
                </span>
              </a>
            </p>
          )}
        </div>
      )}
    </li>
  );
}

function CandidatesPanel({ search }: { search: SearchState }) {
  const lang = useLang();
  const m = HOME[lang];
  const candidates = search.candidates!;
  const nothingMatches = candidates.length > 0 && candidates.every(unmatched);
  const ruledOut = ruledOutLine(search.leftOut, lang);
  return (
    <div className="panel">
      <h2>{nothingMatches ? m.nothingMatchesHeading : m.candidatesHeading(candidates.length)}</h2>
      {nothingMatches && <p className="topic-none">{m.nothingMatchesNote}</p>}
      {search.notes.map((note) => (
        <p key={note.code} className="topic-none">
          {rankingNote(note, lang)}
        </p>
      ))}
      {ruledOut && <p className="no-evidence">{ruledOut}</p>}
      {!!search.leftOutForLanguage?.count && <p className="no-evidence">{leftOutLine(search.leftOutForLanguage, lang)}</p>}
      {search.start === "direction" ? (
        <ByKind search={search} />
      ) : (
        topicRuns(candidates).map((run, i) => (
          <Fragment key={run[0].name}>
            {!nothingMatches && (i > 0 || unmatched(run[0])) && (
              <h3>{unmatched(run[0]) ? m.noTopicMatchHeading : m.topicMatchHeading}</h3>
            )}
            <CandidateList candidates={run} />
          </Fragment>
        ))
      )}
    </div>
  );
}

function FollowupPanel({ followups, followupsLeft, followupBusy, followupFailure, onAsk }: Omit<Props, "search" | "running" | "onConditions">) {
  const lang = useLang();
  const m = HOME[lang];
  const [question, setQuestion] = useState("");
  async function ask() {
    const asked = question.trim();
    if (!asked || followupBusy) return;
    setQuestion("");
    // A question that got no answer goes back into the box, uncounted.
    if (!(await onAsk(asked))) setQuestion(asked);
  }
  return (
    <div className="panel">
      <h2>{m.followupHeading(followupsLeft)}</h2>
      {followups.map((f, i) => (
        <div key={i} className="followup">
          <p className="followup-q">{f.q}</p>
          <div className="synthesis-text">
            <ReactMarkdown>{f.a}</ReactMarkdown>
          </div>
        </div>
      ))}
      {followupFailure && (
        <div className="error" role="alert">
          {failureText(followupFailure, lang)}
        </div>
      )}
      {followupsLeft > 0 || followupBusy ? (
        <>
          <label className="sr-only" htmlFor="followup-q">
            {m.followupLabel}
          </label>
          <textarea
            id="followup-q"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={m.followupPlaceholder}
            rows={2}
            disabled={followupBusy}
          />
          <button onClick={ask} disabled={followupBusy || !question.trim()}>
            {followupBusy ? m.thinking : m.ask}
          </button>
        </>
      ) : (
        <p className="no-evidence">{m.followupLimit}</p>
      )}
    </div>
  );
}

export default function Results(props: Props) {
  const { search, running, onConditions } = props;
  const lang = useLang();
  const m = HOME[lang];
  const nothingFound = ["no_candidates", "no_topic"].includes(search.failure?.code ?? "");
  return (
    <>
      {search.failure && (
        <div className="error" role="alert">
          {failureText(search.failure, lang)}
        </div>
      )}
      {search.paper && <PaperPanel search={search} />}
      {(search.candidates || nothingFound) && (
        <LimitsPanel search={search} running={running} onConditions={onConditions} />
      )}
      {search.candidates && <CandidatesPanel search={search} />}
      {search.text && (
        <div className="panel synthesis">
          <h2>{m.recommendationHeading}</h2>
          <div className="synthesis-text">
            <ReactMarkdown>{search.text}</ReactMarkdown>
          </div>
          <p className="field-note">{METER[lang].aiNote}</p>
        </div>
      )}
      {search.text && !running && !search.failure && <FollowupPanel {...props} />}
      {search.calls && !running && (
        <ChunkBoundary fallback={null}>
          <Suspense fallback={null}>
            <RelatedCalls ids={search.calls} entries={search.entryCalls} />
          </Suspense>
        </ChunkBoundary>
      )}
      {search.text && !running && !search.failure && (
        <p className="field-note feedback-line">
          {m.feedbackLead}{" "}
          <a href={`${lang === "en" ? "" : "/zh-hant"}/contribute/?about=recommendation`} target="_blank" rel="noreferrer">
            {m.feedbackLink}
          </a>
        </p>
      )}
      {!running && (nothingFound || (search.text && !search.failure)) && <MissingLine what="venue" newTab />}
    </>
  );
}
