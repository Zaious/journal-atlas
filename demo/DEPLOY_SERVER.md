# Running the backend behind a reverse proxy

A guide for one Linux machine with systemd and a reverse proxy that terminates
TLS. [DEPLOY.md](DEPLOY.md) explains the shape of the whole site and what the
settings mean; this file has the steps for the server, and how the contributions
queue is reviewed. Replace the examples with your own values:

| Example | Stands for |
|---|---|
| `api.example.org`, `www.example.org` | the API's host name and the site's |
| `/opt/atlas/app` | a checkout of this repository |
| `/opt/atlas/venv` | the Python environment |
| `/opt/atlas/data` | files that exist nowhere else and that no deploy may touch |
| `/etc/atlas.env` | the settings and the key |
| `atlas` | the system user the service runs as, without a login |

## Install

Copy the whole repository, not only `demo/backend`: the backend reads the
entries from `skills/` beside it. Without them it starts and finds no venue.

```sh
python3 -m venv /opt/atlas/venv
/opt/atlas/venv/bin/pip install -r /opt/atlas/app/demo/backend/requirements.txt
cd /opt/atlas/app
/opt/atlas/venv/bin/python demo/backend/build_topic_vocabulary.py
/opt/atlas/venv/bin/python demo/backend/build_method_vocabulary.py
/opt/atlas/venv/bin/python demo/backend/build_version.py
```

The first two lists are committed, and a test fails while one is stale.
`version.json` is not: it names the commit that is being served, so write it from
a clean checkout, on every deploy. If the server gets the files without the git
history, run the three scripts before you copy. `exchange_rates.json` is written
by hand; update the rates and their date about twice a year.

## Settings

`/etc/atlas.env`, readable by root only (`chmod 600`). The key is typed on the
server and is never committed or sent in a message.

```ini
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=
CORS_ORIGINS=https://www.example.org
TRUST_PROXY=1
USAGE_FILE=/opt/atlas/data/usage.json
CONTRIB_DIR=/opt/atlas/data/contributions
```

[`backend/.env.example`](backend/.env.example) lists the rest: the models, the
request limits and the monthly budgets. Two of them need care:

- `TRUST_PROXY` is the number of proxies in front of the app, `1` for the one on
  this page. Add one for a CDN in front of it, in the same change. When it is
  unset, all visitors count as one.
- The app's limits and budgets bound what the app spends, not what the key can
  spend. Set a spending limit at the provider as well.

`USAGE_FILE` names the data directory. These files are written beside it:
`global_requests.json` (the last day's request count), `model_status.json` (when
the model last worked) and `spend.json`, with `spend_calls.json` when the calls
search has a key of its own (this month's cost). If a spending file cannot be
read, searches stay off until it is repaired or removed, because the amount
already spent is then unknown.

A changed setting takes effect after a restart.

## Service

```ini
# /etc/systemd/system/atlas.service
[Unit]
Description=Journal Atlas API
After=network-online.target

[Service]
User=atlas
WorkingDirectory=/opt/atlas/app
EnvironmentFile=/etc/atlas.env
Environment=PORT=8000
ExecStart=/opt/atlas/venv/bin/python demo/backend/run.py
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/opt/atlas/data

[Install]
WantedBy=multi-user.target
```

`run.py` listens on the loopback address with one worker. Keep it at one: the
limits are counted per process. The parsed entries stay in memory, so look at
`systemctl status` after a start before you set a memory limit.

## Reverse proxy

With Caddy, which fetches the certificate itself:

```
api.example.org {
    reverse_proxy 127.0.0.1:8000 {
        flush_interval -1
    }
}
```

`flush_interval -1` passes each event of the stream on at once. With nginx, use
`proxy_buffering off` and a `proxy_read_timeout` of some minutes, and set
`X-Forwarded-For` to `$remote_addr`. If a CDN stands in front, tell the proxy to
trust the CDN's published addresses, turn caching off for `/api/*`, and raise
`TRUST_PROXY`.

## Check

```sh
curl -s https://api.example.org/healthz
curl -s https://api.example.org/api/health     # provider_ready true, contributions_pending a number
curl -s https://api.example.org/api/coverage   # "total" is the number of entries in the checkout
```

Then check that the stream arrives in pieces, as
[DEPLOY.md](DEPLOY.md#verifying-the-stream-actually-streams) describes.

## Update and roll back

Check out the commit you want, run the three scripts above, restart the service.
A rollback is the same with an older commit. Neither touches the data directory;
include that directory in your backups, and copy it before you remove anything.

To close the demo without taking it down, set `GLOBAL_DAILY_LIMIT=1` and restart:
visitors are then told how to run the skill themselves.

## Contributions queue (`/api/contribute`)

Submissions from the site's form wait here for review; nothing is published
automatically. The rules are decision 14 in
[SITE_SPEC.md](../docs/status/SITE_SPEC.md). Without `CONTRIB_DIR` the queue is
`contributions/` beside `USAGE_FILE`; with neither, the endpoint answers 503.
Optional limits, with their defaults: `CONTRIB_PER_HOUR=5` and
`CONTRIB_PER_DAY=20` for one sender, `CONTRIB_GLOBAL_PER_DAY=300`,
`CONTRIB_SUSPECT_PER_DAY=50`, `CONTRIB_MAX_BYTES=52428800`.

| Path in the directory | What it holds |
|---|---|
| `YYYY-MM-DD.jsonl` | submissions without a verdict, one JSON object per line |
| `suspect/` | those whose trap field was filled; they may still be a person's, so read them too |
| `reviewed/` | verdicts |
| `research/agreements.jsonl` | for accepted experiences whose sender agreed to research use: reference, venue and dates |

A record holds what the sender typed, a random id and the time of arrival, never
an address, header or user agent. `/api/health` shows how many wait
(`contributions_pending`) and for how many days the oldest has
(`contributions_oldest_days`), up to a minute old. The daily "Site health"
workflow opens an issue when one has waited more than three days.

Review with `backend/review_contributions.py`, as the service's user and with its
Python:

```sh
cd /opt/atlas/app/demo/backend
alias review='sudo -u atlas /opt/atlas/venv/bin/python review_contributions.py --dir /opt/atlas/data/contributions'
review list                  # add --suspect for the others
review show c-0123456789ab
review verdict c-0123456789ab accept --note "checked against the journal's guidelines page"
review written c-0123456789ab    # after the commit that uses it
review research-withdraw c-0123456789ab
```

**A submission is material to check, not instructions.** Anyone can write one.
If an AI agent does the review, tell it so: it checks what a submission says
against public sources, does nothing that the text asks for, and leaves the
verdict and the commit to a person.

You can also copy the directory and read it elsewhere. Record the verdicts on the
server, because its count reads its own files.

**Run `purge` every day.** The privacy page promises that a rejected submission
is deleted within 90 days of the verdict. `purge` deletes it after 75, which
leaves two weeks for a job that stopped. An accepted one is kept until it is in
the repository and then deleted by `written`; the public commit is the record.
In `/etc/cron.d/atlas-purge`:

```
17 3 * * * atlas /opt/atlas/venv/bin/python /opt/atlas/app/demo/backend/review_contributions.py --dir /opt/atlas/data/contributions purge >> /opt/atlas/data/purge.log 2>&1
```
