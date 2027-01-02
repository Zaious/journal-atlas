# Journal Atlas — web demo

A throwaway-simple web front end for the [Journal Atlas skill](../skills/journal-atlas/SKILL.md):
paste a paper description, get a cited journal recommendation. No account,
no database — every request is stateless. The only state the process keeps
between requests is the parsed corpus, the rate-limit counters (per-client ones
in memory only; the global daily count is also saved, as minutes without an
address, so that a restart is not a new budget), when the language model last
worked and last failed, and anonymous daily totals (`GET /api/usage`: searches per
UTC day, how each ended, field of the best match, uses of each MCP tool; no address, no text; see
[`backend/usage.py`](backend/usage.py)), which are saved to one small JSON file
in the service's data directory (`USAGE_FILE`, or `usage.json` beside
`APP_DB`) so a redeploy does not wipe them. With neither variable set they stay
in memory. The one other thing kept is what people choose to send through
`POST /api/contribute` (the site's contribute form, and copies of the contribute skill older than 2026-12-23):
one JSON line per submission in `CONTRIB_DIR`, held for review and never
published automatically; no address or user agent is stored with it (see
[`backend/contribute.py`](backend/contribute.py) and
[`DEPLOY_SERVER.md`](DEPLOY_SERVER.md#contributions-queue-apicontribute)).

## Architecture

Three stages per request, streamed to the browser over SSE (see
[`backend/main.py`](backend/main.py) for the full pipeline docstring), with up to
two follow-ups after them:

**Two starting points, no question first.** The visitor says whether they have a
paper or only a direction (`start` in the request). A direction is read without a
guessed method or length, and its list holds journals and, where the topics match,
conferences. The page shows results straight away; publication-fee budget,
length and ethics approval can be set above them (`conditions`), which searches
again and applies them as numbers, without the model. The topics can be corrected
in the same place: remove one that was misread, add one that was missed
(`conditions.topics`; `GET /api/topics` gives the names to suggest). The page sends
them, and the method, with every such update, so the list does not change because
the text was read differently the second time. A limit nobody stated is
never applied, and the page says so. A client of the API that sends neither
`skip_clarify` nor `conditions` is still asked once about what is missing,
deterministically and without an LLM call. Guessing is what
produced the worst bug this pipeline has had: an unstated IRB read as "no
IRB" eliminated 33 journals for a theoretical paper, invisibly.

**A third one finds open calls for papers.** `POST /api/calls` sends one sentence
to the small model, which returns subject labels, title words, kinds and dates;
[`backend/calls.py`](backend/calls.py) matches them against
[`data/calls-for-papers/`](../data/calls-for-papers/README.md) and answers with
ids. Before them it puts the special issues and conference deadlines that the
entries record from the venues' own pages, found by the skill's
`query_calls.py`. Calls with nothing found that shows who is behind them are
not shown. The records are in the site's own `/calls/data.json`, and `/calls/` lists
them with filters that need no model, which is also what the page offers when the
model is unavailable. A recommendation shows a few related calls below its
candidates: the small model reads the titles of all open calls, names those that
could suit the paper, and judges each of them. They arrive in an event of their
own (`calls`) and replace those that the `screening` event lists by subject label,
which stay when nothing was chosen ([how it was tested](../docs/status/CALLS_2026-12-31.md)).
Calls never enter the ranking of venues. `CALLS_ANTHROPIC_API_KEY`
and `CALLS_MODEL` give this search a key and model of its own.

**An assistant can ask as well.** `POST /mcp` gives other people's AI assistants
six read-only tools over the same corpus, screening and calls. The assistant reads
the paper itself and sends attributes, so no model is called here
([`backend/mcp_server.py`](backend/mcp_server.py), [docs/MCP.md](../docs/MCP.md)).

1. **Extract** (cheap model, schema-constrained) — freeform text → the same `Paper`
   dataclass `fit_score.py` scores against. Topic phrasing is guided by
   [`topic_vocabulary.json`](backend/topic_vocabulary.json) (built by
   `build_topic_vocabulary.py`) so it aligns with the real OpenAlex topic
   names `fit_score.py`'s topic-density scoring matches against, and method
   names by [`method_vocabulary.json`](backend/method_vocabulary.json) in the
   same way. Every field of the answer passes one normaliser
   ([`backend/paper_input.py`](backend/paper_input.py)); a budget keeps its
   currency and is converted with the dated table in
   [`exchange_rates.json`](backend/exchange_rates.json).
2. **Screen** (`fit_score.py`, no LLM) — deterministic pre-ranking across every
   curated entry, reused unmodified from the skill itself. Each
   candidate's tier (Sourced / Estimated / AI-Researched / Skeleton) and top
   cited topic counts ride along in this stage's SSE event, so the frontend
   can render an expandable evidence card per candidate instead of a bare
   score — real, checkable receipts, not just a number.
3. **Synthesize** (streamed) — inlines
   [`CONSUMPTION_CONTRACT.md`](../skills/journal-atlas/CONSUMPTION_CONTRACT.md)
   (the same tier/evidence rules `SKILL.md` points real skill sessions to)
   plus a trimmed excerpt (policy digest + Subject Density + Soft Metadata +
   Strategic Notes, not the full file) of
   the top 10 candidates and writes a reasoned recommendation.
4. **Follow up** (up to two questions) — answered against the same curated
   entries, under the same consumption contract. The prior turn's context is
   sent back by the browser rather than held server-side, so the no-database
   property survives and the conversation stays somewhere the user can see and
   discard. The cap is enforced server-side too: the client is not trusted to
   limit its own use of a key the server pays for.

## Prerequisites

- Python 3.11+
- Node 18+
- An API key for one LLM provider. The backend runs on either, selected by
  `LLM_PROVIDER` in `.env`:
  - **Gemini** (default) — [Google AI Studio](https://aistudio.google.com/apikey)
  - **Anthropic** — a **Console** key (`platform.claude.com`), **not** a
    personal Claude.ai Pro/Max login. Anthropic's terms prohibit routing
    other users' requests through a personal subscription; a Console key
    billed under Commercial Terms is the supported way to serve multiple end
    users from one backend.

  Adding a provider means implementing two methods in
  [`backend/providers.py`](backend/providers.py) — `extract()` and
  `stream()` — plus a smoke test asserting its calls reach the API rather
  than failing locally on a bad argument.

## Setup

### Backend

```sh
cd demo/backend
python -m venv .venv
source .venv/Scripts/activate   # Git Bash on Windows; macOS/Linux: source .venv/bin/activate
                                # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env        # then fill in the key for your chosen provider
python build_topic_vocabulary.py   # generates topic_vocabulary.json — re-run whenever
                                     # references/journals/**/*.md changes
python build_method_vocabulary.py  # the same for method_vocabulary.json
```

### Frontend

```sh
cd demo/frontend
npm install
cp .env.example .env         # VITE_API_BASE, only needed if the backend isn't on :8000
```

## Running it

```sh
# terminal 1 (macOS/Linux: .venv/bin/python)
cd demo/backend && .venv/Scripts/python.exe -m uvicorn main:app --reload --port 8000

# terminal 2
cd demo/frontend && npm run dev
```

Vite prints the URL it bound to. If its usual port is taken it moves to the
next free one, so read the address from the terminal. The backend's
`CORS_ORIGINS` default covers 5173, 5174 and 5175; if you land on a different
port, add it to `CORS_ORIGINS` in `.env`, or the browser will block the
requests with no other symptom.

## Verifying it works

```sh
curl http://localhost:8000/api/health
# {"status":"ok","journals_root_exists":true,"provider":"gemini",...,"provider_ready":true}
```

If `provider_ready` is `false`, `provider_error` says exactly why — usually
the key isn't set, or `.env` isn't being picked up. Confirm the file is at
`demo/backend/.env` (**not** `.env.local`, which is the Vite convention and
applies to the frontend only; `load_dotenv()` reads `.env`) and that uvicorn
was started from `demo/backend` or with `--app-dir` pointing there.

Then open the frontend URL and submit a paper description. The three stage
dots should light up in sequence (parsing → screening → synthesis) and the
recommendation should stream in as markdown.

## Deploying it

Local setup is above. Putting it on a public hostname behind Cloudflare has its
own set of traps — chiefly that Cloudflare buffers `text/event-stream`, which
makes a correctly-streaming backend look like it hangs. See
[DEPLOY.md](DEPLOY.md).

## Abuse and cost controls

Every `/api/recommend` is two LLM calls carrying text the caller chose, paid
for by whoever's key is in `.env`. Unprotected, that is a free LLM proxy with
an unbounded bill. Four layers, in
[`backend/ratelimit.py`](backend/ratelimit.py) and
[`backend/spend.py`](backend/spend.py), each failing differently:

| Control | What it bounds | Default | Env var |
|---|---|---|---|
| Input size caps | The cost of **one** request | 12,000 chars description / 2,000 answer / 20,000 follow-up context | — (constants in `main.py`) |
| Per-client rate limit | Casual repeated use | 10/hour, 30/day | `RATE_LIMIT_PER_HOUR`, `RATE_LIMIT_PER_DAY` |
| Global daily cap | A day's requests | 250 requests/day | `GLOBAL_DAILY_LIMIT` |
| Monthly spending cap (Anthropic only) | **The bill** | US$100 a month, and US$10 for the calls search when it has its own key | `MONTHLY_BUDGET_USD`, `CALLS_MONTHLY_BUDGET_USD` |

The spending cap adds up the token counts the API returns, at the list prices
in `spend.py`, and keeps the total in `spend.json` beside `USAGE_FILE` (without
that setting it is lost on a restart). A search starts only if the most it can
cost still fits. One day may use at most three times an even share of what is
left of the month. The page shows about how many searches are left, from the
same ledger. It counts this app's calls only, and a call the SDK retries after
a timeout is counted once.

The input of a recommendation is held to a budget. The prompt that writes the
answer has at most 117,000 characters besides what the visitor wrote
(`PROMPT_CHARS` in [`backend/trim.py`](backend/trim.py)), and so does a
follow-up; the one that reads the description has about 59,500 (2026-12-31), most of it
the list of topic names.
`trim.py` says what is left out first and what never is, and
`tests/test_prompt_size.py` holds the budget for the 20 largest entries.
Measured on six example papers on 2026-12-22 (built the prompts and counted
characters): 179,400 characters per recommendation before, 142,500 now, or about
44,900 and 35,600 tokens at four characters to a token. With Anthropic, the
constant part of the first call is also cached for five minutes.

An earlier count of 31,600 input and 1,500 output tokens gave about **$0.013
per recommendation** with gemini-3.5-flash-lite; entries have grown since, so
check the provider's bill before relying on it. At that price the cap converts
directly into a worst-case bill: 250/day is ~$3.30/day, 500/day is ~$6.60/day, and those are only reached
on days the cap is actually exhausted.

**The provider enforces its own daily ceiling, independently of this one.** If
it is lower than `GLOBAL_DAILY_LIMIT`, the provider runs out first and this
app's cap never fires — and note that with Gemini each recommendation is **two**
provider calls (extract + synthesize), so a provider quota of N requests/day allows N/2
recommendations. With Claude it is four: a paper is read three times at once and the
topics that two reads share are kept
([why and how it was tested](../docs/status/READING_2027-01-01.md)). The choice of open
calls for papers comes on top. Check the real number before raising the cap here; raising it
past what the provider allows only converts a readable refusal into an error.

The size caps come first deliberately: rate limits are useless if a single
request can carry 500 KB into a prompt. The two global caps come last and matter
most: they hold regardless of how requests are spread across clients, so they
are what turns an unbounded bill into a bounded one. When either trips the demo stops calling the provider and says so, pointing
at the skill, which runs locally with no such limit.

`/api/coverage` and `/api/health` are not counted: they cost nothing, and
blocking them would hide the message explaining the block.

**What these do not do**, stated plainly:

- **Per-IP limiting is friction, not a wall.** IPs are shared behind NAT and
  cheap behind a VPN. It stops casual abuse and nothing more; the global cap
  is what stops the rest.
- **Counters are per-process.** The per-client ones reset on restart; the
  global one is saved beside `USAGE_FILE` when that is set. Each worker holds
  its own — so the true ceiling is `GLOBAL_DAILY_LIMIT × workers`.
  Run one worker, or move the counter to Redis. This is the price of the
  demo's no-database property, taken deliberately.
- **`X-Forwarded-For` is trusted only when `TRUST_PROXY=1`**, because any
  client can send that header. Behind a proxy you must set it, or every caller
  shares the proxy's IP and therefore one bucket. That failure is in the safe
  direction — stricter than intended, not looser.

**No login, deliberately.** Requiring Google sign-in would cost the demo its
one distinguishing property — no account, no install, paste and go — and buy
little: a determined abuser makes accounts. It would also mean handling PII, a
privacy policy, and OAuth infrastructure for a stateless demo that stores
nothing. If the demo is ever hammered past what the caps absorb, the escalation
path is to set `GLOBAL_DAILY_LIMIT=1` and let the refusal message point people
at the skill — not to build an auth system.

**Set a spending cap on the API key regardless.** These controls are
defence in depth, not a substitute for the provider's own limit.

## What this isn't

- No database, and nothing a visitor pastes is stored. What is kept on disk is
  listed at the top of this page: daily totals, a request count, the model's
  last success and failure, and what people send through the contribute form.
- No auth — the API key lives only in the backend's process env, never sent
  to the browser.
