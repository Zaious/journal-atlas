import { Suspense, lazy, useEffect, useRef, useState } from "react";
import {
  API_BASE,
  fieldIsAllAi,
  providerLabel,
  useCoverage,
  useHealth,
  type Coverage,
} from "../api";
import type { CallsSearch } from "../components/CallsResults";
import { ChunkBoundary } from "../components/ChunkBoundary";
import { HeroShot } from "../components/HeroShot";
import { EvidenceVisual, UnknownVisual } from "../components/HomeVisuals";
import { HumanEvidence } from "../components/HumanEvidence";
import type { Followup, SearchState } from "../components/Results";
import { VersionLine } from "../components/VersionLine";
import { useLang } from "../i18n";
import { HOME, STARTING_POINTS, fieldLabel, type HomeText, type StageName, type StageStatus, type StartingPoint } from "../locales/home";
import { RESULTS, type Conditions, type Failure } from "../locales/results";

const loadResults = () => import("../components/Results");
const Results = lazy(loadResults);
const loadCalls = () => import("../components/CallsResults");
const CallsResults = lazy(loadCalls);

/**
 * What the corpus covers, stated before the user spends effort on a paste.
 *
 * Someone working in sociology or library science should learn that this tool
 * holds nothing for them from the page, not from a recommendation that quietly
 * reaches for the nearest psychology journal instead. Every count comes from
 * /api/coverage, so it is read off the corpus rather than written down here and
 * left to rot; a test fails the build if one is typed back in.
 */
function CoverageNotice({ data }: { data: Coverage | null }) {
  const lang = useLang();
  const m = HOME[lang];
  if (!data) return null;

  const philosophy = fieldIsAllAi(data, "philosophy");

  return (
    <details className="coverage-notice">
      <summary>{m.coverageSummary(data)}</summary>
      <div className="coverage-body">
        <table className="coverage-table">
          <caption className="sr-only">{m.coverageCaption}</caption>
          <thead>
            <tr>
              <th scope="col">{m.colField}</th>
              <th scope="col">{m.colEntries}</th>
              <th scope="col" title={m.tierTitles.t1}>
                Sourced
              </th>
              {data.tiers.tier2 > 0 && (
                <th scope="col" title={m.tierTitles.t2}>
                  Estimated
                </th>
              )}
              <th scope="col" title={m.tierTitles.ai}>
                AI
              </th>
            </tr>
          </thead>
          <tbody>
            {data.fields.map((f) => (
              <tr key={f.field}>
                <th scope="row">{fieldLabel(lang, f)}</th>
                <td className="num">{f.total}</td>
                <td className="num">{f.tier1 || "—"}</td>
                {data.tiers.tier2 > 0 && <td className="num">{f.tier2 || "—"}</td>}
                <td className="num">{f.ai || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <p>{m.coverageAbsent(data)}</p>
        <p>{m.coverageNotForYou}</p>
        <p>{m.coverageThin(data, philosophy)}</p>
        <p>{m.coverageSee(<HumanEvidence coverage={data} />)}</p>
        <VersionLine version={data.version} />
      </div>
    </details>
  );
}

/** An error with the API's code, so the page can use its own words for it. */
class ApiFailure extends Error {
  failure: Failure;
  constructor(failure: Failure) {
    super(failure.message ?? failure.code ?? "");
    this.failure = failure;
  }
}

/** Anything thrown while talking to the API. A plain exception is the browser
 * failing to reach it, whose own text ("Failed to fetch") helps nobody. */
const failureOf = (e: unknown): Failure => (e instanceof ApiFailure ? e.failure : { code: "network", message: null });

/**
 * Turn a non-OK response into a message worth reading.
 *
 * Rate-limit refusals (429) and oversized inputs (422) are the two errors a
 * real user is most likely to hit, and both have something actionable to say.
 * "Server error (429)" says none of it.
 */
async function describeFailure(res: Response, m: HomeText): Promise<Failure> {
  try {
    const body = await res.json();
    if (typeof body?.message === "string")
      return { code: body.code ?? null, message: body.message, retry: body.retry_after_minutes ?? null };
    if (res.status === 422 || res.status === 413) return { code: null, message: m.tooLong(MAX_DESCRIPTION_CHARS.toLocaleString("en-US")) };
  } catch {
    /* Body was not JSON; fall through to the status line. */
  }
  return { code: null, message: m.serverError(res.status) };
}

/** POST, then hand each server-sent event to `onEvent` as it arrives. */
async function streamEvents(
  path: string,
  body: object,
  m: HomeText,
  onEvent: (name: string, data: any) => void,
  signal?: AbortSignal,
) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) throw new ApiFailure(await describeFailure(res, m));
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";
    for (const raw of events) {
      const name = raw.match(/^event: (.+)$/m);
      const data = raw.match(/^data: (.+)$/m);
      if (name && data) onEvent(name[1], JSON.parse(data[1]));
    }
  }
}

const MAX_DESCRIPTION_CHARS = 12000;

const INSTALL_COMMANDS = `/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas`;

/**
 * A copyable command block.
 *
 * `navigator.clipboard.writeText` rejects more often than it looks: denied
 * permission, a non-secure context, an embedded browser, or merely an unfocused
 * document. Swallowing that rejection leaves a button that appears to do
 * nothing, so failure falls back to selecting the text — the user still gets
 * one keystroke away from copying, and the label says which state they are in.
 */
function CodeBlock({ text }: { text: string }) {
  const m = HOME[useLang()];
  const [state, setState] = useState<"idle" | "copied" | "select">("idle");
  const preRef = useRef<HTMLPreElement>(null);

  function selectText() {
    const node = preRef.current;
    if (!node) return;
    const range = document.createRange();
    range.selectNodeContents(node);
    const selection = window.getSelection();
    selection?.removeAllRanges();
    selection?.addRange(range);
  }

  function handleCopy() {
    const done = (next: "copied" | "select") => {
      setState(next);
      setTimeout(() => setState("idle"), 2400);
    };
    if (!navigator.clipboard?.writeText) {
      selectText();
      done("select");
      return;
    }
    navigator.clipboard.writeText(text).then(
      () => done("copied"),
      () => {
        selectText();
        done("select");
      }
    );
  }

  return (
    <div className="code-block">
      <pre ref={preRef} tabIndex={0}>
        {text}
      </pre>
      <button type="button" className="copy-button" onClick={handleCopy}>
        {/* Labels stay short: the button is absolutely positioned over the
            command block, and a wider one would sit on top of the text the
            reserved padding is there to keep clear. */}
        {state === "copied" ? m.copy.copied : state === "select" ? m.copy.select : m.copy.idle}
      </button>
      <span className="sr-only" role="status">
        {state === "copied" ? m.copy.copiedSr : state === "select" ? m.copy.selectSr : ""}
      </span>
    </div>
  );
}

/**
 * What this demo is, why it is capped, and what to do instead.
 *
 * Every part of this is a consequence of one fact — the demo runs on one
 * person's API key — so it is stated first and the rest follows from it rather
 * than reading as a series of asks. The About page carries who made it and the
 * lineage; this keeps only what a visitor needs while deciding whether to paste.
 */
function HomeNotes({ coverage }: { coverage: Coverage | null }) {
  const health = useHealth().data;
  const m = HOME[useLang()];
  return (
    <div className="home-sections">
      {m.sections({
        coverage,
        limits: health?.limits ?? null,
        install: <CodeBlock text={INSTALL_COMMANDS} />,
        evidenceVisual: <EvidenceVisual />,
        unknownVisual: <UnknownVisual coverage={coverage} />,
        humanEvidence: <HumanEvidence coverage={coverage} />,
      })}
    </div>
  );
}

const STAGE_ORDER: StageName[] = ["parsing", "screening", "synthesis"];
const IDLE: Record<StageName, StageStatus> = { parsing: "pending", screening: "pending", synthesis: "pending" };
const NO_RESULTS: SearchState = {
  start: "paper",
  paper: null,
  unstated: [],
  unstatedKeys: [],
  candidates: null,
  leftOutForLanguage: null,
  leftOut: [],
  calls: null,
  text: "",
  failure: null,
};
const MAX_FOLLOWUPS = 2;

export default function Home() {
  const coverage = useCoverage().data;
  const health = useHealth().data;
  const provider = providerLabel(health?.provider);
  const lang = useLang();
  const m = HOME[lang];
  const r = RESULTS[lang];
  const labels = m.stageLabels(coverage?.total ?? null);

  const [start, setStart] = useState<StartingPoint>("paper");
  const [paperText, setPaperText] = useState("");
  const [running, setRunning] = useState(false);
  const [stages, setStages] = useState(IDLE);
  const [search, setSearch] = useState<SearchState>(NO_RESULTS);
  // The calls search has its own results; null while the page shows a recommendation.
  const [calls, setCalls] = useState<CallsSearch | null>(null);
  const [followups, setFollowups] = useState<Followup[]>([]);
  const [followupBusy, setFollowupBusy] = useState(false);
  const [followupFailure, setFollowupFailure] = useState<Failure | null>(null);
  // What was searched: a follow-up or an update is about that, not about
  // whatever the box has been changed to since.
  const searched = useRef<{ text: string; start: StartingPoint; conditions: Conditions | null }>({
    text: "",
    start: "paper",
    conditions: null,
  });
  const abortRef = useRef<AbortController | null>(null);
  // The main button stays a solid, clickable call to action, as on the sibling
  // product pages; with nothing typed it puts the cursor in the box instead.
  const paperRef = useRef<HTMLTextAreaElement>(null);
  const resultsRef = useRef<HTMLDivElement>(null);

  // Fetch the results code once the page has settled, and cancel an in-flight
  // stream if the page unmounts, so a navigation does not leave the provider
  // generating text nobody will read.
  useEffect(() => {
    loadResults().catch(() => {});
    return () => abortRef.current?.abort();
  }, []);

  const patch = (next: Partial<SearchState>) => setSearch((s) => ({ ...s, ...next }));

  /** Progress, errors and results all appear below the form and, on a phone,
   * below the first screen: go there, and take the keyboard along. */
  function showResults() {
    const node = resultsRef.current;
    if (!node) return;
    node.focus({ preventScroll: true });
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    node.scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
  }

  /** A new search, or the last one again with the limits set above its results. */
  async function runRecommendation(conditions: Conditions | null = null) {
    const query = conditions ? { ...searched.current, conditions } : { text: paperText, start, conditions };
    if (!query.text.trim() || running) return;
    searched.current = query;
    setRunning(true);
    setSearch({ ...NO_RESULTS, start: query.start });
    setCalls(null);
    setFollowups([]);
    setFollowupFailure(null);
    setStages({ ...IDLE, parsing: "active" });
    showResults();

    const controller = new AbortController();
    abortRef.current = controller;
    // Set by any event that ends a search; a stream without one was cut off.
    let ended = false;
    let failed = false;
    const fail = (failure: Failure) => {
      failed = true;
      patch({ failure });
      // Between two stages none is active: the one that never began has failed.
      setStages((s) => {
        const at = STAGE_ORDER.find((k) => s[k] === "active") ?? STAGE_ORDER.find((k) => s[k] === "pending");
        return at ? { ...s, [at]: "failed" } : s;
      });
    };

    try {
      await streamEvents(
        "/api/recommend",
        { paper_description: query.text, start: query.start, conditions: query.conditions, skip_clarify: true, language: lang },
        m,
        (name, data) => {
          if (name === "stage") {
            const stage = data.stage as StageName;
            setStages((s) => ({ ...s, [stage]: data.status === "start" ? "active" : "done" }));
            if (data.status !== "done") return;
            if (stage === "parsing") patch({ paper: data.paper, unstated: data.unstated ?? [], unstatedKeys: data.unstated_keys ?? [] });
            if (stage === "screening")
              patch({ candidates: data.candidates, leftOutForLanguage: data.left_out_for_language ?? null, leftOut: data.left_out ?? [], calls: data.calls ?? null });
            if (stage === "synthesis") ended = true;
          } else if (name === "text") {
            setSearch((s) => ({ ...s, text: s.text + data.delta }));
          } else if (name === "error") {
            ended = true;
            fail({ code: data.code ?? null, message: data.message });
          } else if (name === "done") {
            ended = true;
          }
        },
        controller.signal,
      );
      if (!ended) fail({ code: "cut_off", message: null });
    } catch (e) {
      if ((e as Error).name !== "AbortError" && !failed) fail(failureOf(e));
    } finally {
      setRunning(false);
    }
  }

  /** Open calls for one sentence. The API reads it and names the calls; the
   * records are a file of this site. */
  async function findCalls() {
    if (!paperText.trim() || running) return;
    setRunning(true);
    setStages(IDLE);
    setSearch(NO_RESULTS);
    setFollowups([]);
    setCalls({ running: true, ids: null, read: null, failure: null });
    showResults();
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      const res = await fetch(`${API_BASE}/api/calls`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: paperText }),
        signal: controller.signal,
      });
      if (!res.ok) throw new ApiFailure(await describeFailure(res, m));
      const { ids, read } = await res.json();
      setCalls({ running: false, ids, read, failure: null });
    } catch (e) {
      if ((e as Error).name !== "AbortError") setCalls({ running: false, ids: null, read: null, failure: failureOf(e) });
    } finally {
      setRunning(false);
    }
  }

  async function askFollowup(question: string): Promise<boolean> {
    const asked = followups.length;
    if (followupBusy || asked >= MAX_FOLLOWUPS) return false;
    setFollowupBusy(true);
    setFollowupFailure(null);
    setFollowups((f) => [...f, { q: question, a: "" }]);
    let answer = "";
    try {
      await streamEvents(
        "/api/followup",
        {
          paper_description: searched.current.text,
          start: searched.current.start,
          conditions: searched.current.conditions,
          recommendation: search.text,
          question,
          language: lang,
          candidate_names: (search.candidates ?? []).map((c) => c.name),
          asked_so_far: asked,
        },
        m,
        (name, data) => {
          if (name === "text") {
            answer += data.delta;
            setFollowups((f) => f.map((x, i) => (i === asked ? { ...x, a: answer } : x)));
          } else if (name === "error") {
            throw new ApiFailure({ code: data.code ?? null, message: data.message });
          }
        },
      );
      if (!answer.trim()) throw new ApiFailure({ code: "empty", message: null });
      return true;
    } catch (e) {
      // A question that failed should not cost the visitor one of the two.
      setFollowupFailure(failureOf(e));
      setFollowups((f) => f.slice(0, asked));
      return false;
    } finally {
      setFollowupBusy(false);
    }
  }

  const activeStage = STAGE_ORDER.find((s) => stages[s] === "active");
  const started = !calls && (running || stages.parsing !== "pending");
  const status = activeStage ? `${labels[activeStage]}…` : stages.synthesis === "done" ? m.recommendationReady : "";

  return (
    <>
      <section className="hero" aria-labelledby="hero-title">
        <div className="hero-copy">
          <p className="hero-kicker">{m.kicker}</p>
          <h1 id="hero-title">{m.heroTitle}</h1>
          <p className="hero-sub">{m.heroSub}</p>

          <div className="try">
            <fieldset className="starts" disabled={running}>
              <legend className="sr-only">{m.startLegend}</legend>
              {STARTING_POINTS.map((s) => (
                <label key={s}>
                  <input
                    type="radio"
                    name="start"
                    value={s}
                    checked={start === s}
                    onChange={() => {
                      setStart(s);
                      if (s === "calls") loadCalls().catch(() => {});
                    }}
                  />
                  <span>{m.start[s].choice}</span>
                </label>
              ))}
            </fieldset>
            <label className="field-label" htmlFor="paper-text">
              {m.start[start].label}
            </label>
            <textarea
              ref={paperRef}
              id="paper-text"
              value={paperText}
              onChange={(e) => setPaperText(e.target.value)}
              placeholder={m.start[start].placeholder}
              rows={4}
              disabled={running}
              aria-describedby="paper-note"
            />
            <p className="field-note" id="paper-note">
              {m.paperNote(provider, m.start[start].advice)}
            </p>
            <div className="try-actions">
              <button
                onClick={() => {
                  if (!paperText.trim()) paperRef.current?.focus();
                  else if (start === "calls") findCalls();
                  else runRecommendation();
                }}
                disabled={running}
              >
                {running ? m.working : start === "calls" ? m.findCalls : m.findJournal}
              </button>
              <a className="button-link secondary" href="#install">
                {m.installCta}
              </a>
            </div>
            <p className="hero-paper">{m.paperLink}</p>
            <CoverageNotice data={coverage} />
          </div>
        </div>
        <HeroShot />
      </section>

      <div className="results" ref={resultsRef} tabIndex={-1} role={started || calls ? "region" : undefined} aria-label={started || calls ? r.region : undefined}>
        <noscript>
          <p className="error">{m.noscript}</p>
        </noscript>

        {calls && (
          <div className="calls-results">
            <ChunkBoundary fallback={<p className="error">{r.loadFailed}</p>}>
              <Suspense fallback={null}>
                <CallsResults search={calls} />
              </Suspense>
            </ChunkBoundary>
          </div>
        )}

        {started && (
          <>
            <p className="sr-only" role="status" aria-live="polite">
              {status}
            </p>
            <ol className="stages">
              {STAGE_ORDER.map((s) => (
                <li key={s} className={`stage stage-${stages[s]}`}>
                  <span className="stage-dot" aria-hidden="true" />
                  {labels[s]}
                  <span className="sr-only"> ({m.stageState[stages[s]]})</span>
                </li>
              ))}
            </ol>
            <ChunkBoundary fallback={<p className="error">{r.loadFailed}</p>}>
              <Suspense fallback={null}>
                <Results
                  search={search}
                  running={running}
                  onConditions={runRecommendation}
                  followups={followups}
                  followupsLeft={MAX_FOLLOWUPS - followups.length}
                  followupBusy={followupBusy}
                  followupFailure={followupFailure}
                  onAsk={askFollowup}
                />
              </Suspense>
            </ChunkBoundary>
          </>
        )}
      </div>

      <HomeNotes coverage={coverage} />
    </>
  );
}
