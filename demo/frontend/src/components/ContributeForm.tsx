import { useEffect, useState, type FormEvent } from "react";
import { API_BASE } from "../api";
import { useLang } from "../i18n";
import { useKept } from "../kept";
import { CONTRIBUTE, type Kind } from "../locales/contribute";

/** The API's limits (demo/backend/contribute.py). */
const MAX = { venue: 200, message: 4000, evidence: 1000, contact: 200 } as const;
const KINDS: Kind[] = ["experience", "correction", "new_venue", "other"];
/** The trap field's name; the API keeps a filled one apart instead of dropping it. */
const TRAP = "leave_this_empty";

type Status =
  | { state: "idle" }
  | { state: "sending" }
  | { state: "sent"; id: string }
  | { state: "error"; message: string };

/**
 * The no-account contribution form. It sends to POST /api/contribute, which
 * queues the submission for review and publishes nothing. Nothing is stored in
 * the browser; the text lives in this component until the page is closed.
 */
export default function ContributeForm() {
  const lang = useLang();
  const t = CONTRIBUTE[lang];
  const [kind, setKind] = useKept<Kind>("form-kind", "experience");
  const [venue, setVenue] = useKept("form-venue", "");
  const [message, setMessage] = useKept("form-message", "");
  const [evidence, setEvidence] = useKept("form-evidence", "");
  const [contact, setContact] = useKept("form-contact", "");
  const [consent, setConsent] = useState(false);
  const [research, setResearch] = useState(false);
  // Opened from a list of calls: what to write is about a call, not a venue.
  const [aboutCall, setAboutCall] = useState(false);
  const [trap, setTrap] = useState("");
  const [status, setStatus] = useState<Status>({ state: "idle" });
  const [missing, setMissing] = useState<string | null>(null);

  // A link from an entry page ("Suggest a change") names the venue; a link
  // under a recommendation or a list says only what the message is about.
  // Nothing the visitor wrote is ever put into a link.
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const about = params.get("about");
    if (about === "recommendation" || about === "call") setKind("other");
    if (about === "venue") setKind("new_venue");
    setAboutCall(about === "call");
    const slug = params.get("venue");
    if (slug && /^[a-z0-9-]{1,200}$/.test(slug)) {
      setVenue(slug);
      setKind("correction");
    }
  }, [setKind, setVenue]);

  const id = (name: string) => `cf-${name}`;

  async function submit(e: FormEvent) {
    e.preventDefault();
    const problem =
      kind !== "other" && !venue.trim() ? t.needVenue : !message.trim() ? t.needMessage : !consent ? t.needConsent : null;
    setMissing(problem);
    if (problem) return;
    setStatus({ state: "sending" });
    try {
      const r = await fetch(`${API_BASE}/api/contribute`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          kind,
          venue: venue.trim() || null,
          message,
          evidence: evidence.trim() || null,
          contact: contact.trim() || null,
          consent,
          research_use: kind === "experience" && research,
          source: "site",
          [TRAP]: trap,
        }),
      });
      const data = (await r.json().catch(() => ({}))) as { id?: string; message?: string };
      if (r.status === 202 && data.id) setStatus({ state: "sent", id: data.id });
      else if (r.status === 429) setStatus({ state: "error", message: t.rateLimited });
      else if (r.status === 503 || r.status >= 500) setStatus({ state: "error", message: t.unavailable });
      else setStatus({ state: "error", message: t.rejected(data.message ?? String(r.status)) });
    } catch {
      setStatus({ state: "error", message: t.network });
    }
  }

  if (status.state === "sent") {
    return (
      <div className="contribute-sent" role="status">
        <p className="contribute-sent-title">{t.sentTitle}</p>
        <p>{t.sentBody(status.id)}</p>
        <button
          type="button"
          className="secondary"
          onClick={() => {
            setMessage("");
            setEvidence("");
            setConsent(false);
            setResearch(false);
            setStatus({ state: "idle" });
          }}
        >
          {t.sendAnother}
        </button>
      </div>
    );
  }

  const counter = (n: number, max: number, name: string) => (
    <span className={n > max ? "contribute-count over" : "contribute-count"} id={id(`${name}-count`)} aria-live="polite">
      {t.counter(n, max)}
    </span>
  );
  const optional = <span className="contribute-optional">({t.optional})</span>;
  const sending = status.state === "sending";

  return (
    <form className="contribute-form" onSubmit={submit} noValidate aria-describedby={id("intro")}>
      <p className="field-note" id={id("intro")}>
        {t.formIntro}
      </p>
      <fieldset className="contribute-kinds">
        <legend className="field-label">{t.kindLegend}</legend>
        {KINDS.map((k) => (
          <label key={k} className="contribute-radio">
            <input type="radio" name="kind" value={k} checked={kind === k} onChange={() => setKind(k)} />
            <span>{t.kinds[k]}</span>
          </label>
        ))}
      </fieldset>

      <label className="field-label" htmlFor={id("venue")}>
        {t.venue} {kind === "other" && optional}
      </label>
      <input
        id={id("venue")}
        className="contribute-input"
        type="text"
        name="venue"
        value={venue}
        maxLength={MAX.venue}
        onChange={(e) => setVenue(e.target.value)}
        aria-describedby={id("venue-hint")}
      />
      <p className="field-note" id={id("venue-hint")}>
        {t.venueHint}
      </p>

      <label className="field-label" htmlFor={id("message")}>
        {t.message}
      </label>
      <textarea
        id={id("message")}
        name="message"
        rows={8}
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        aria-describedby={`${id("message-hint")} ${id("message-count")}`}
      />
      <p className="field-note contribute-hint-row">
        <span id={id("message-hint")}>{kind === "other" && aboutCall ? t.callHint : t.messageHint[kind]}</span>
        {counter(message.length, MAX.message, "message")}
      </p>

      <label className="field-label" htmlFor={id("evidence")}>
        {t.evidence} {optional}
      </label>
      <textarea
        id={id("evidence")}
        name="evidence"
        rows={2}
        value={evidence}
        onChange={(e) => setEvidence(e.target.value)}
        aria-describedby={`${id("evidence-hint")} ${id("evidence-count")}`}
      />
      <p className="field-note contribute-hint-row">
        <span id={id("evidence-hint")}>{t.evidenceHint}</span>
        {counter(evidence.length, MAX.evidence, "evidence")}
      </p>

      <label className="field-label" htmlFor={id("contact")}>
        {t.contact} {optional}
      </label>
      <input
        id={id("contact")}
        className="contribute-input"
        type="text"
        name="contact"
        autoComplete="email"
        value={contact}
        maxLength={MAX.contact}
        onChange={(e) => setContact(e.target.value)}
        aria-describedby={id("contact-hint")}
      />
      <p className="field-note" id={id("contact-hint")}>
        {t.contactHint}
      </p>

      {/* Hidden from sighted readers and from the accessibility tree; its label
          tells anything reading the DOM, an AI agent included, to leave it empty. */}
      <div className="contribute-trap" aria-hidden="true">
        <label htmlFor={id("trap")}>{t.trap}</label>
        <input
          id={id("trap")}
          type="text"
          name={TRAP}
          tabIndex={-1}
          autoComplete="off"
          value={trap}
          onChange={(e) => setTrap(e.target.value)}
        />
      </div>

      <label className="contribute-consent">
        <input type="checkbox" name="consent" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
        <span>{t.consent}</span>
      </label>
      {kind === "experience" && (
        <label className="contribute-consent">
          <input type="checkbox" name="research_use" checked={research} onChange={(e) => setResearch(e.target.checked)} />
          <span>{t.researchConsent}</span>
        </label>
      )}

      {(missing || status.state === "error") && (
        <p className="error" role="alert">
          {missing ?? (status.state === "error" ? status.message : "")}
        </p>
      )}

      <button
        type="submit"
        disabled={sending || message.length > MAX.message || evidence.length > MAX.evidence}
      >
        {sending ? t.sending : t.submit}
      </button>
    </form>
  );
}
