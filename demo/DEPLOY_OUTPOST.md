# Work order — deploy the backend to Outpost

> **Status: deployed 2026-07-30.** `https://api.journal-atlas.chroniclecore.com`
> is live and verified from outside: `/healthz` 200, `provider_ready true`,
> 399 entries across 13 fields, SSE arriving progressively (+0.69s, +1.66s),
> CORS accepting only the apex, rate limiting refusing readably at the tenth
> request. What follows is the record of how, and what is still pending.
>
> **Currently DNS-only (grey cloud).** `api.journal-atlas.chroniclecore.com`
> resolves straight to `161.97.96.65` and responses carry no `cf-ray`, so
> Cloudflare is not in the request path yet. Two consequences worth being
> explicit about:
>
> - **The Cloudflare SSE-buffering risk is untested, not solved.** The
>   streaming check above proves Caddy is fine. It says nothing about the CDN
>   path, because there isn't one yet.
> - **`TRUST_PROXY` must change to `2` at the same moment**, along with adding
>   Cloudflare's ranges to Caddy's `trusted_proxies`. See
>   [the switch checklist](#switching-to-orange-cloud-later) at the end.

Written to be executed by a session that has the `outpost-deploy` skill and
access to the factory at `M:\ChronicleCore-Forge\infra\outpost\`. Everything
below was decided and verified in the repo session on 2026-07-30; nothing here
needs re-deriving.

Read [DEPLOY.md](DEPLOY.md) first for *why* the architecture is shaped this way.
This file is the *how*, specific to Outpost.

## What is being deployed

Only the **backend**. The frontend is static and goes to Cloudflare Pages — do
not put it on Outpost, it would spend VPS resources to serve files a CDN serves
for free.

| | |
|---|---|
| Service name | `journal-atlas-api` |
| Public URL | `https://api.journal-atlas.chroniclecore.com` |
| Port | leave `PORT=` blank — the factory assigns from 8080–8999 |
| Runtime | Python venv (FastAPI + uvicorn), **not** the stdlib skeleton |
| Data | none — no SQLite, nothing written at runtime |

**Constitution check (§2.2): this is clean.** The service serves a public
recommendation API over an open-source corpus that is already on GitHub. No
soul/, no bundle, no canon. Outward-facing consular data only, exactly what
Outpost is for.

## Before touching the factory

1. **DNS.** In Cloudflare, `A` record `api.journal-atlas` → `161.97.96.65`.
   DNS-only (grey cloud) is what is deployed and is sufficient; going proxied
   later is a coordinated change, not a toggle — see
   [Switching to orange cloud later](#switching-to-orange-cloud-later). The apex
   `journal-atlas.chroniclecore.com` points at Cloudflare Pages separately and
   is not Outpost's concern.
2. **Check the ledger** — `infra/outpost/SERVICES.md`. As of 2026-07-17: 8080
   relaweb, 8081 ats-cv, 8082 catalog-service, 8083 book-search-mcp. Leaving
   `PORT=` blank avoids guessing.
3. **RAM.** Outpost has 8 GB with four services already resident. This one is a
   single uvicorn worker holding FastAPI plus the `google-genai` SDK —
   roughly 200–300 MB. It reads corpus files per request rather than holding
   them in memory, so it does not grow with traffic. It will not squeeze
   tinyproxy.

## service.conf

Create `M:\ChronicleCore-Forge\infra\outpost\services\journal-atlas-api\service.conf`.
Do **not** run `scaffold.sh` — that generates a stdlib skeleton this would only
have to be deleted from.

```ini
PORT=
DOMAIN=api.journal-atlas.chroniclecore.com
DESC=Journal Atlas demo API — cited journal recommendations over a curated corpus

SOURCE=P:/MyOpenSource/JournalMatchEvaluator/journal-atlas
REQUIREMENTS=demo/backend/requirements.txt
RUNTIME=venv
ENTRY=demo/backend/run.py
```

Three things about this that will bite if changed:

- **`SOURCE` is the repo root, not `demo/backend`.** The backend resolves the
  corpus with `Path(__file__).parents[2] / "skills" / ...`. Push only the
  backend directory and it comes up fine, then returns zero candidates for
  every query — a failure that looks like a scoring bug, not a deploy bug.
- **`SOURCE` is a `P:` path**, not the `M:` Forge drive the factory usually
  sources from. If `deploy.sh` cannot tar from another drive, clone the repo
  onto `M:` and source from there instead — do not work around it by copying
  only part of the tree.
- **`ENTRY=demo/backend/run.py`** rather than a uvicorn command line. That file
  pins loopback binding and a single worker, and the single worker matters:
  the rate-limit counters are per-process, so two workers means the global
  daily spending cap is silently doubled.

Exclusions are automatic (`.git`, `__pycache__`, `venv`), but confirm
`demo/frontend/node_modules` does not get pushed — it is large and useless on
the VPS. If `deploy.sh` does not exclude it, add it to the exclusion list rather
than deleting it locally.

## Secrets

Never in the repo, never in plaintext in conversation. Write directly on the
VPS:

```sh
sudo tee /etc/outpost/journal-atlas-api.env >/dev/null <<'EOF'
LLM_PROVIDER=gemini
GEMINI_API_KEY=<paste on the box, not here>
CORS_ORIGINS=https://journal-atlas.chroniclecore.com
TRUST_PROXY=1
RATE_LIMIT_PER_HOUR=10
RATE_LIMIT_PER_DAY=30
GLOBAL_DAILY_LIMIT=250
USAGE_FILE=/srv/journal-atlas-api/data/usage.json
CONTRIB_DIR=/srv/journal-atlas-api/data/contributions
EOF
sudo chmod 600 /etc/outpost/journal-atlas-api.env
```

`USAGE_FILE` is where the anonymous daily totals behind `/api/usage` are
saved (see `backend/usage.py`). `/srv/<name>/data` is not touched by
redeploys, so the totals survive them; without the variable they live in
memory and reset on every deploy, which is what happened until 2026-12-19.
The `/api/usage` note says which mode is running.

`TRUST_PROXY` is a **hop count**, and `1` is correct for the deployed
topology (`client → Caddy`). It must become `2` if Cloudflare is ever put in
front. Leave it unset and every visitor is bucketed as Caddy's own address, so
the tenth search of the hour by anyone locks out everyone.

The limiter counts entries in from the *right* of `X-Forwarded-For` because
that header is appended to — anything a caller sends lands on the left and is
inert. Caddy also discards a client-supplied `X-Forwarded-For` by default, so
today there are two independent reasons forgery fails; after the orange-cloud
switch there is only one, and it is this one.

The corpus is public, so `GEMINI_API_KEY` is the only real secret. It is also
the only thing standing between this service and an unbounded bill, which is
what `GLOBAL_DAILY_LIMIT` exists to bound. **Set a spending cap in Google AI
Studio as well** — the app's limits are defence in depth, not a substitute.

## Deploy

```sh
cd M:/ChronicleCore-Forge/infra/outpost
./deploy.sh journal-atlas-api
```

The build step needs the venv to install `google-genai`, `anthropic`, `fastapi`
and `uvicorn` — the first deploy is slower than a stdlib service. Re-running
`deploy.sh` after a code change is idempotent.

### Two generated files, and why `PREDEPLOY` runs them for you

Neither runs on the VPS: both write JSON that ships with the source, because the
server gets a tarball rather than a git checkout. `service.conf` runs both in
the repo before the tar, so there is nothing to remember:

```
PREDEPLOY="python demo/backend/build_topic_vocabulary.py && python demo/backend/build_version.py"
```

`topic_vocabulary.json` is the list of topic names the extractor may match, and
is committed. Letting it go stale is silent and expensive: on 2026-09-03 the
live one was 42 names short of the corpus, so any query touching one of them
scored `topic_density` against nothing — a scoring failure that reads as a weak
corpus rather than an old deploy.

`version.json` says which corpus this deploy is serving, and is **not**
committed. A file cannot record the hash of the commit that contains it, so a
committed copy would always name its own parent; generating it at `PREDEPLOY`
means it describes the tree that actually ships. `build_version.py` refuses to
write a commit it cannot verify, and warns when the tree is dirty —
**commit before deploying**, or the recorded commit will not describe what went
out.

`paper_version.json` is the hand-edited half — venue, tag, DOI — and *is*
committed, so a fresh clone keeps it and no redeploy can drop it. Filling in the
tag and DOI after archiving a release is a one-line edit there and a redeploy;
no code change either side.

## Verify — in this order

```sh
# 1. Alive at all
curl -s https://api.journal-atlas.chroniclecore.com/healthz

# 2. Key loaded, limiter live, corpus found
curl -s https://api.journal-atlas.chroniclecore.com/api/health
#    want: provider_ready true, journals_root_exists true, a limits block

#    and contributions_pending: a number (null means CONTRIB_DIR is not set)

# 3. Corpus actually readable — 399 across 13 fields
curl -s https://api.journal-atlas.chroniclecore.com/api/coverage
```

Then the one that matters, and the only one that cannot be checked from
localhost:

```sh
curl -N -sS https://api.journal-atlas.chroniclecore.com/api/recommend \
  -H 'Content-Type: application/json' \
  -d '{"paper_description":"A qualitative autoethnographic study of embodied cognition, about 9000 words, no funding for publication fees."}'
```

Events must arrive **progressively over several seconds**. If they all land at
once at the end, something is buffering the stream. The app already sends
`X-Accel-Buffering: no` and `Cache-Control: no-cache, no-transform`, so look at
Caddy and Cloudflare:

- Cloudflare **Cache Rule** on `api.journal-atlas.chroniclecore.com/api/*` →
  **Bypass cache**
- Cloudflare **Auto Minify** and **Rocket Loader** off for this hostname
- Caddy `reverse_proxy` needs `flush_interval -1` for SSE. If the factory's
  template does not set it, add via `PROXY_EXTRA="flush_interval -1"`.

A buffered stream is indistinguishable from "the demo is slow" in a browser,
which is why this is a curl check and not an eyeball check.

Last, confirm the limiter refuses cleanly rather than erroring: eleven requests
in an hour, and the eleventh should be a readable 429 naming the limit.

## Rollback

```sh
./remove.sh journal-atlas-api          # keep the env file
./remove.sh journal-atlas-api --purge  # also delete /etc/outpost/journal-atlas-api.env
```

Nothing is persisted, so removal loses nothing. To take the demo down without
undeploying, set `GLOBAL_DAILY_LIMIT=1` and restart — callers then get the
refusal message pointing them at the locally-run skill, which is a better
experience than a dead hostname.

## Switching to orange cloud later

Enabling the Cloudflare proxy is not a DNS toggle on its own. Three things move
together, and doing the toggle alone breaks rate limiting in a way that looks
like a capacity problem:

1. **Caddy** — add Cloudflare's published ranges to `trusted_proxies`.
   Without it Caddy discards Cloudflare's `X-Forwarded-For` and every visitor
   is bucketed as the same edge address.
2. **`TRUST_PROXY=2`** in `/etc/outpost/journal-atlas-api.env`, then restart.
   The chain becomes `client → Cloudflare → Caddy`, so the caller is two
   entries in from the right instead of one. Leave it at `1` and the bucket
   key becomes Cloudflare's edge IP: the tenth search of the hour by *anyone*
   locks out *everyone*.
3. **Cloudflare** — Cache Rule on `/api/*` → Bypass cache; Auto Minify and
   Rocket Loader off for this hostname.

Then re-run the streaming check from [DEPLOY.md](DEPLOY.md#verifying-the-stream-actually-streams).
This is the first time it will actually exercise Cloudflare, so treat a pass
before the switch as meaning nothing about after it.

Restarting the service is required for **any** change to the env file —
`systemd`'s `EnvironmentFile` is read at start, so editing it and testing with
`curl` from the box will appear to work (your shell has the new value) while
the running process still holds the old one.

## Contributions queue (`/api/contribute`)

Submissions from the site's form and the contribute skill
(`backend/contribute.py`; decision 14 in `docs/status/SITE_SPEC.md`). They are
kept on this box for review; nothing is published automatically.

**Env line** (in `/etc/outpost/journal-atlas-api.env`, then restart):

```
CONTRIB_DIR=/srv/journal-atlas-api/data/contributions
```

Without it the directory defaults to `contributions/` beside `USAGE_FILE`
(the same path); with neither `CONTRIB_DIR`, `USAGE_FILE` nor `APP_DB` the
endpoint answers 503 "not configured". The service user must be able to create
the directory; it lives under `data/`, which redeploys do not touch. Optional
knobs, defaults shown: `CONTRIB_PER_HOUR=5`, `CONTRIB_PER_DAY=20` (per client,
in memory), `CONTRIB_GLOBAL_PER_DAY=300`, `CONTRIB_SUSPECT_PER_DAY=50`,
`CONTRIB_MAX_BYTES=52428800` (503 once the directory reaches it).

Layout: `YYYY-MM-DD.jsonl` (pending, one JSON object per line), `suspect/`
(the form's trap field was filled; may still be a real person whose AI agent
filled it, so read them too), `reviewed/` (verdicts). Records hold the fields
the sender typed, a random id and the arrival time; never an address, header or
user agent.

**Check the queue size** without reading anything:
`curl -s https://api.journal-atlas.chroniclecore.com/api/health` →
`contributions_pending`.

**Review** with `backend/review_contributions.py`. It imports `contribute.py`,
which needs FastAPI, so run it with the service's venv Python, as the service
user (checked on the box 2026-12-19: user `journal-atlas-api`, app at
`/srv/journal-atlas-api`).

```sh
cd /srv/journal-atlas-api/demo/backend
sudo -u journal-atlas-api /srv/journal-atlas-api/venv/bin/python review_contributions.py --dir /srv/journal-atlas-api/data/contributions list
sudo -u journal-atlas-api /srv/journal-atlas-api/venv/bin/python review_contributions.py --dir ... list --suspect
sudo -u journal-atlas-api /srv/journal-atlas-api/venv/bin/python review_contributions.py --dir ... show c-0123456789ab
sudo -u journal-atlas-api /srv/journal-atlas-api/venv/bin/python review_contributions.py --dir ... verdict c-0123456789ab accept --note "checked against the journal's guidelines page"
sudo -u journal-atlas-api /srv/journal-atlas-api/venv/bin/python review_contributions.py --dir ... written c-0123456789ab   # after the repo commit
sudo -u journal-atlas-api /srv/journal-atlas-api/venv/bin/python review_contributions.py --dir ... purge
```

Or pull a copy to read it locally (`scp -r outpost:/srv/journal-atlas-api/data/contributions ./contrib-copy`
then `python demo/backend/review_contributions.py --dir ./contrib-copy list`);
verdicts must be recorded on the box, since the server's pending count reads
the box's files.

**Retention, and run `purge` at least monthly:** rejected submissions are
deleted within 90 days of the verdict (`purge`); accepted ones are kept until
written into the repository, then deleted with `written` (the public commit is
the record). The privacy page promises this. Suspect submissions follow the
same rule once given a verdict. `purge` runs monthly from
`/etc/cron.d/journal-atlas-contrib-purge` (03:17 on the 1st, as the service
user, venv Python; output appended to `data/contrib-purge.log`).

## Still pending

- [ ] Frontend to Cloudflare Pages at the apex (repo session — settings in
      [DEPLOY.md](DEPLOY.md#frontend)). The backend already accepts exactly
      that origin, verified by preflight.
- [ ] `gh repo edit --homepage https://journal-atlas.chroniclecore.com` once
      the apex serves.
- [ ] Spending cap on the Gemini key in Google AI Studio. `GLOBAL_DAILY_LIMIT`
      bounds this app; it does not bound the key.
