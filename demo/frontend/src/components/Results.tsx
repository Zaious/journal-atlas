/**
 * Everything a search returns, as its own chunk: the Markdown renderer it
 * needs is the largest part of the old bundle, and a visitor who only reads
 * the page never uses it. pages/Home.tsx holds the state and loads this file
 * as soon as the page is idle, so it is there before the first answer is.
 */
import { Fragment, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { useLang } from "../i18n";
import { englishShareNote, languageLabel, languageNames, leftOutLine, type LanguageClass, type LanguageItem, type LeftOut } from "../language";
import { HOME } from "../locales/home";
import {
  RESULTS,
  appliedLine,
  failureText,
  questionText,
  ruledOutLine,
  unstatedText,
  warningText,
  type Applied,
  type Failure,
} from "../locales/results";
import { JOURNALS_PATH } from "../site";

export interface ParsedPaper {
  topics: string[];
  methodology: string | null;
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
  warnings?: { code: string; text: string }[];
}

export interface Clarify {
  question: string;
  missing?: string[];
}

export interface Followup {
  q: string;
  a: string;
}

/** What one search has produced so far. */
export interface SearchState {
  paper: ParsedPaper | null;
  unstated: string[];
  unstatedKeys: string[];
  clarify: Clarify | null;
  candidates: Candidate[] | null;
  leftOutForLanguage: LeftOut | null;
  leftOut: { reason: string; count: number }[];
  text: string;
  failure: Failure | null;
}

interface Props {
  search: SearchState;
  running: boolean;
  onClarified: (answer: string | null) => void;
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

function PaperPanel({ search }: { search: SearchState }) {
  const lang = useLang();
  const m = HOME[lang];
  const paper = search.paper!;
  const sep = lang === "en" ? ", " : "、";
  const applied = (paper.applied ?? []).map((a) => appliedLine(a, lang)).filter((a) => a !== null);
  return (
    <div className="panel">
      <h2>{m.readHeading}</h2>
      <p>
        <strong>{m.topics}</strong> {paper.topics.join(sep) || "—"}
        <br />
        <strong>{m.methodology}</strong> {paper.methodology ?? "—"}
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
      {search.unstated.length > 0 && (
        <ul className="unstated-list">
          {search.unstated.map((u, i) => (
            <li key={u}>{unstatedText(u, search.unstatedKeys[i], lang)}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

function ClarifyPanel({ clarify, running, onClarified }: { clarify: Clarify; running: boolean; onClarified: Props["onClarified"] }) {
  const lang = useLang();
  const m = HOME[lang];
  const [answer, setAnswer] = useState("");
  const box = useRef<HTMLTextAreaElement>(null);
  // The search has stopped and waits for this, so the cursor goes here.
  useEffect(() => box.current?.focus(), []);
  return (
    <div className="panel clarify">
      <h2>{m.clarifyHeading}</h2>
      <div className="synthesis-text" id="clarify-question">
        <ReactMarkdown>{questionText(clarify.question, clarify.missing, lang)}</ReactMarkdown>
      </div>
      <label className="sr-only" htmlFor="clarify-answer">
        {m.clarifyAnswersLabel}
      </label>
      <textarea
        ref={box}
        id="clarify-answer"
        aria-describedby="clarify-question"
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        placeholder={m.clarifyPlaceholder}
        rows={3}
        disabled={running}
      />
      <div className="clarify-actions">
        <button onClick={() => onClarified(answer)} disabled={running || !answer.trim()}>
          {m.clarifyAnswer}
        </button>
        <button className="secondary" onClick={() => onClarified(null)} disabled={running}>
          {m.clarifySkip}
        </button>
      </div>
    </div>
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
          <span className={`tier-badge ${tierClass(c.tier)}`}>{c.tier}</span>
          {c.disputes?.length > 0 && <span className="tier-badge tier-disputed">{m.disputedTag}</span>}
          {c.publication_status && <span className="tier-badge tier-disputed">{r[c.publication_status]}</span>}
          {reason ? (
            <span>
              {c.name}
              <span className="entry-tier topic-reason">{m.topicReason[reason]}</span>
            </span>
          ) : (
            c.name
          )}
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
              <a href={`${JOURNALS_PATH}${c.slug}/`} target="_blank">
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
      {ruledOut && <p className="no-evidence">{ruledOut}</p>}
      {!!search.leftOutForLanguage?.count && <p className="no-evidence">{leftOutLine(search.leftOutForLanguage, lang)}</p>}
      {topicRuns(candidates).map((run, i) => (
        <Fragment key={run[0].name}>
          {!nothingMatches && (i > 0 || unmatched(run[0])) && (
            <h3>{unmatched(run[0]) ? m.noTopicMatchHeading : m.topicMatchHeading}</h3>
          )}
          <ul className="candidate-list">
            {run.map((c) => (
              <CandidateCard key={c.name} c={c} />
            ))}
          </ul>
        </Fragment>
      ))}
    </div>
  );
}

function FollowupPanel({ followups, followupsLeft, followupBusy, followupFailure, onAsk }: Omit<Props, "search" | "running" | "onClarified">) {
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
  const { search, running, onClarified } = props;
  const lang = useLang();
  const m = HOME[lang];
  return (
    <>
      {search.failure && (
        <div className="error" role="alert">
          {failureText(search.failure, lang)}
        </div>
      )}
      {search.paper && <PaperPanel search={search} />}
      {search.clarify && <ClarifyPanel clarify={search.clarify} running={running} onClarified={onClarified} />}
      {search.candidates && <CandidatesPanel search={search} />}
      {search.text && (
        <div className="panel synthesis">
          <h2>{m.recommendationHeading}</h2>
          <div className="synthesis-text">
            <ReactMarkdown>{search.text}</ReactMarkdown>
          </div>
        </div>
      )}
      {search.text && !running && !search.failure && <FollowupPanel {...props} />}
      {search.text && !running && !search.failure && (
        <p className="field-note feedback-line">
          {m.feedbackLead}{" "}
          <a href={`${lang === "en" ? "" : "/zh-hant"}/contribute/?about=recommendation`} target="_blank" rel="noreferrer">
            {m.feedbackLink}
          </a>
        </p>
      )}
    </>
  );
}
