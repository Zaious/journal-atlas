import { RailLayout, sections } from "../components/PageRail";
import { providerLabel, useHealth } from "../api";
import { prerendered } from "../prerendered";
import { ISSUES_URL, SITE } from "../site";

const S = sections([
  ["your-text", "The text you paste"],
  ["api-keeps", "What the API keeps"],
  ["assistants", "If you connect your own AI"],
  ["contributions", "What you send to contribute"],
  ["editorial-boards", "People listed on editorial boards"],
  ["browser", "In your browser"],
  ["others", "Who else is involved"],
  ["questions", "Questions and requests"],
] as const);

/** Bump with any change to what the site or API collects or who receives it. */
const EFFECTIVE = "2027-01-01";

/**
 * What happens to the text a visitor pastes.
 *
 * Written from the code, not from intent: the API has no database and does not
 * store pasted text (demo/backend/main.py), keeps the visitor's address only in
 * the limiters' memory (demo/backend/ratelimit.py, contribute.py), stores only
 * what a person sends through the contribute form or skill, without address or
 * browser data, until it is reviewed (demo/backend/contribute.py), and the front end sets no cookies and
 * loads nothing from a third party except the Cloudflare Web Analytics beacon,
 * which Cloudflare injects and the CSP allows (maintainer, 2026-12-19;
 * scripts/check-site.mjs fails the build on any other third-party resource). Where the code cannot answer — what a model provider
 * or a CDN keeps — the page says so rather than guessing, per skill
 * `ccweb-footer`: a privacy text is only as good as its latest vendor change.
 */
export default function Privacy() {
  const health = useHealth().data;
  const provider = providerLabel(health?.provider);
  const limits = health?.limits;

  return (
    <RailLayout toc={S.items}>
    <article className="prose">
      <h1>Privacy: what happens to the text you paste</h1>
      <p className="lede">
        Journal Atlas has no accounts. The main thing it handles is the description
        of your paper that you type or paste, and that description leaves this
        site: it is sent to a language-model provider to be read.
      </p>
      <p className="footnote">Effective {EFFECTIVE}. The repository history is the changelog for this page.</p>

      <section id="your-text">
        <h2>{S.h("your-text")}</h2>
        <ul>
          <li>
            It is sent from your browser to the demo&apos;s API, and from there to a
            language-model provider
            {provider ? ` (currently ${provider}, as the API reports it)` : ""}.
            The provider reads it to extract your paper&apos;s attributes and, for the
            written recommendation and any follow-up, receives it again together
            with excerpts from the knowledge base. What you type to find open calls
            goes the same way, once, to read the subject, kind and dates you want.
          </li>
          <li>
            The API has no database and does not write the text you paste
            anywhere. It exists in memory for as long as the request takes.
          </li>
          <li>
            What the provider keeps, and for how long, is set by the provider&apos;s
            own terms, not by this project. Read them before pasting anything you
            would not send to that provider directly.
          </li>
          <li>
            Paste an abstract or a summary, not a manuscript that is under review
            or covered by an agreement, and not data about participants. The demo
            caps the length for cost reasons, and the cap is also a nudge.
          </li>
        </ul>
        <p>
          If you want nothing to leave your own machine, the skill runs inside your
          own AI session with your own key and reads your files directly; see the
          install note on the <a href="/">home page</a>.
        </p>
      </section>

      <section id="api-keeps">
        <h2>{S.h("api-keeps")}</h2>
        <ul>
          <li>
            To enforce its limits it counts requests per visitor address
            {limits
              ? ` (${limits.per_client_hourly_limit} an hour and ${limits.per_client_daily_limit} a day each, ${limits.global_daily_limit} a day in total)`
              : ""}
            . The address is held in the process&apos;s memory only and disappears when
            the process restarts. For the daily total alone, the minute of each request, with no
            address, is kept in a file on the server for one day. The status page shows totals,
            never addresses.
          </li>
          <li>
            It also keeps anonymous daily totals so the maintainer can tell whether
            the demo is used: how many searches ran, whether each started from a
            paper, from a direction or as a search for open calls, how each ended (finished,
            stopped to ask a question, found nothing, failed, turned away,
            abandoned), the field of the best match, and how many follow-ups were
            asked. No address, no part of your text and no identifier goes into
            them; they are saved in a small file on the server so they survive
            restarts, are kept for 30 days, and are public on the <a href="/status/">status page</a>.
          </li>
          <li>
            To keep its costs under a monthly cap it adds up what the model calls
            cost. That file holds the amounts for the month and the day, the cap, the
            average cost of a search and the lowest number of searches left shown
            this month. It holds nothing about who searched or for what.
          </li>
          <li>
            If a call to the model provider fails, the error is written to the
            server log so the maintainer can fix it. That is the provider&apos;s error
            message, not your text, but every error format a provider can return
            has not been audited.
          </li>
          <li>
            The web servers in front of the site and the API process requests the
            way web servers do, and may record the address, the URL, the time and
            the browser&apos;s user-agent string in their own logs. On top of that the
            site&apos;s pages load Cloudflare Web Analytics (see below); apart from
            that and the anonymous totals above, the project does no counting.
          </li>
        </ul>
      </section>

      <section id="assistants">
        <h2>{S.h("assistants")}</h2>
        <p>
          If you <a href="/connect/">connect an AI assistant</a> to Journal Atlas, the assistant sends the API the
          attributes it took from your paper, such as topics, method, length and budget, or your search words. The API
          does not ask for the text of the paper, and it passes nothing on to a model provider. It does not store what
          is sent. It keeps only how often each tool was used per day, in the same public totals as above. What the
          assistant itself keeps is set by the company that makes it.
        </p>
      </section>

      {/* Build-time markup (locales/privacyContrib.tsx via prerendered.ts): plain prose, kept out of the bundle. */}
      <div className="privacy-contrib" dangerouslySetInnerHTML={{ __html: prerendered("privacy-contrib:en", ".privacy-contrib") }} />

      <section id="browser">
        <h2>{S.h("browser")}</h2>
        <p>
          The site sets no cookies and uses no local or session storage. It loads
          one third-party script, Cloudflare Web Analytics, which Cloudflare adds
          to the pages; it sets no cookies and uses no local storage either, and
          sends Cloudflare aggregate figures: which page was viewed, the referring
          address, the country, the browser and device type, and page-load timings.
          See{" "}
          <a href="https://www.cloudflare.com/web-analytics/" target="_blank" rel="noreferrer">Cloudflare Web Analytics</a> and{" "}
          <a href="https://www.cloudflare.com/privacypolicy/" target="_blank" rel="noreferrer">Cloudflare&apos;s privacy policy</a>.
          There are no ads and no other analytics, fonts or images from third
          parties; the build fails if any other appears. Links to GitHub and elsewhere do nothing
          until you click them, and then that site&apos;s own policy applies.
        </p>
      </section>

      <section id="others">
        <h2>{S.h("others")}</h2>
        <table className="plain-table">
          <caption className="sr-only">Third parties and what they handle</caption>
          <thead>
            <tr>
              <th scope="col">Party</th>
              <th scope="col">What it handles</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">Cloudflare</th>
              <td>Serves the site&apos;s pages, and sees ordinary web requests for them. The text you paste goes to the API host directly; the API&apos;s address is currently not routed through Cloudflare. Also runs Cloudflare Web Analytics on the pages (aggregate page views, referrer, country, browser and device type; no cookies).</td>
            </tr>
            <tr>
              <th scope="row">The API host</th>
              <td>A rented virtual server run by the maintainer. It receives the text you paste and relays it to the provider below, and keeps contributions you choose to send until they are reviewed.</td>
            </tr>
            {SITE.contact.email && (
              <tr>
                <th scope="row">The project mailbox</th>
                <td>Only if you write to it. The address forwards to the maintainer&apos;s own mailbox, so your address and message are kept there for as long as the maintainer keeps them. The site itself does not collect e-mail addresses.</td>
              </tr>
            )}
            <tr>
              <th scope="row">{provider ?? "The model provider"}</th>
              <td>Receives the text you paste, and the knowledge-base excerpts sent with it, to produce each answer.</td>
            </tr>
          </tbody>
        </table>
        <p className="footnote">
          This table is edited in the same change as any change of provider or
          host. The provider&apos;s name above is read from the API.
        </p>
      </section>

      <section id="questions">
        <h2>{S.h("questions")}</h2>
        <p>
          Unless you sent something through the contribute form or skill, nothing
          identifying you is stored by the project, so there is nothing to look up
          or delete on this side. To withdraw a contribution, quote the reference
          number you were given. For anything else, open an{" "}
          <a href={ISSUES_URL} target="_blank" rel="noreferrer">
            issue on GitHub
          </a>
          ; do not put private information in it, since issues are public.
          {SITE.contact.email && (
            <>
              {" "}
              For something private, or if you do not use GitHub, write to{" "}
              <a href={`mailto:${SITE.contact.email}`}>{SITE.contact.email}</a>.
            </>
          )}
        </p>
      </section>
    </article>
    </RailLayout>
  );
}
