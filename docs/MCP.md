# Connecting an assistant (MCP)

> 🌐 **Languages**: English | [繁體中文](zh-Hant/MCP.md)

Other people's AI assistants can read Journal Atlas directly, over the
[Model Context Protocol](https://modelcontextprotocol.io/). How to add it to
Claude, Claude Code or ChatGPT is on the
[website](https://journal-atlas.chroniclecore.com/connect/).

| | |
|---|---|
| Address | `https://api.journal-atlas.chroniclecore.com/mcp` |
| Transport | Streamable HTTP, without sessions; protocol `2026-07-28` and the earlier versions that begin with `initialize` |
| Sign-in | None |
| What it can do | Read. No tool changes anything |
| Model calls | None. The assistant reads the paper; the server filters and scores with the code the website uses |
| Limits | 120 calls a minute and two matches at a time, for all users together. The answer says how long to wait |
| Code | [`demo/backend/mcp_server.py`](../demo/backend/mcp_server.py) |

## The tools

| Tool | Takes | Gives |
|---|---|---|
| `find_topic_names` | 1 to 6 short English phrases | The topic names that entries use, with the number of venues under each. Where nothing matches, the nearest names, marked as no match |
| `match_venues` | Topics, method, length, budget, use of AI, ethics approval, venue type and more; what the author has not said is given as not stated | Up to 10 venues with score, ties, warnings and blanks; which limits were applied and which were not, with a question for each; how many venues were left out and why; for named venues, why they are not on the list |
| `filter_venues` | Criteria such as field, publisher, cost, length or language | Every venue that meets them, in name order, and how many could not be judged because the entry is blank |
| `find_calls` | Words, kind, deadline, venue, cost | Calls for papers that are open today, with source and the date each was read. Calls from a venue's own page are kept apart from those on listing sites |
| `search` | A name, abbreviation, ISSN or subject | Up to 10 venues and calls with their ids |
| `fetch` | An id | The record of one venue or call, with its sources, up to 24,000 characters |

`search` and `fetch` have the names and the form that ChatGPT's research
features ask for.

## Reading the answers

- **A score is not a chance of acceptance.** It compares what an entry records
  with the attributes that were sent, and it has not been tested against the
  outcomes of submissions. Venues that are tied are equal, and their order means
  nothing.
- **A tier says how an entry was written.** None of them means that a person
  verified it. Each venue comes with its tier, the date it was last verified and
  the fields that are blank.
- **Blank means unknown.** It does not mean that there is no fee, rule or limit.
- **A limit that was not stated is not applied**, and is listed under
  `not_stated`.
- Everything else a client has to respect is in the
  [consumption contract](../skills/journal-atlas/CONSUMPTION_CONTRACT.md).

## What is kept

The server stores nothing that is sent to it. It counts, per day, how often each
tool answered and how often it did not; the totals are public at
[`/api/usage`](https://api.journal-atlas.chroniclecore.com/api/usage). When
something fails unexpectedly, the log gets the kind of error and the line of
code, not the message, which could hold what was sent. See
[Privacy](https://journal-atlas.chroniclecore.com/privacy/#assistants).

## Running it yourself

The address is part of the website's back end, so it runs wherever that does
([demo/README.md](../demo/README.md)), at `/mcp`, and needs no model key. It
answers only to the host names in `MCP_ALLOWED_HOSTS`, separated by commas; set
it to your own. A request that a web page sends is refused.
