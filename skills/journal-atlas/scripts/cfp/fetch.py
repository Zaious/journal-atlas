"""The reader every parser uses.

It asks robots.txt first, waits between requests (longer when the site's
robots.txt sets a Crawl-delay), keeps what it read in a cache outside the
repository, and stops when a site refuses automated reading.
A refusal (HTTP 401, 403, 429, a challenge page, a captcha) is final for that
site in this run: there is no retry with another client, no headless browser
and no archived copy. The site is recorded as not readable and the run goes on
to the next one.

Standard library only. The User-Agent names the scripts and nothing else: no
e-mail address and no person's name.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path
from typing import Callable

USER_AGENT = "journal-atlas-scripts"
DEFAULT_DELAY = 5.0  # seconds between two requests
MIN_DELAY = 3.0      # --delay cannot go below this
DEFAULT_CACHE = Path.home() / ".cache" / "journal-atlas" / "calls"

REFUSAL_STATUS = {401, 403, 407, 429, 451}
# A challenge page says so in its title, or carries the challenge script.
CHALLENGE_TITLES = ("just a moment", "client challenge", "attention required", "access denied", "captcha", "robot check",
                    "are you a robot", "pardon our interruption", "security check", "verify you are human")
CHALLENGE_SCRIPTS = ("cf-chl-", "/cdn-cgi/challenge-platform/", "captcha-delivery.com", "_incapsula_resource")

# Sites that set a cookie by way of a redirect before they show a page. They are
# read with curl, which keeps the cookie for that one request, under the same name
# as everything else here and from the first request on.
COOKIE_HOSTS = {"link.springer.com"}


class Refused(Exception):
    """The site does not let this reader in. Never worked around."""

    def __init__(self, url: str, reason: str, status: int | None = None):
        super().__init__(f"{url}: {reason}")
        self.url, self.reason, self.status = url, reason, status


class FetchError(Exception):
    """The page could not be read for another reason (not found, server error, network)."""


def curl_get(url: str) -> tuple[int, str]:
    """(status, text), with the cookies that the redirects of this one request set."""
    done = subprocess.run(["curl", "--silent", "--show-error", "--location", "--max-time", "60", "--cookie", "", "--user-agent", USER_AGENT,
                           "--write-out", "\n%{http_code}", url], capture_output=True)
    if done.returncode:
        raise FetchError(f"{url}: {done.stderr.decode('utf-8', 'replace').strip()[:200]}")
    text, _, status = done.stdout.decode("utf-8", "replace").rpartition("\n")
    return int(status), text


def http_get(url: str, context: ssl.SSLContext | None = None) -> tuple[int, str]:
    """(status, text). Sends nothing but the User-Agent and Accept headers.
    Certificates are always verified: against `context`, or against the system's list."""
    if urllib.parse.urlsplit(url).netloc in COOKIE_HOSTS:
        return curl_get(url)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.5"})
    try:
        with urllib.request.urlopen(request, timeout=60, context=context) as r:
            return r.status, r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except OSError as exc:  # URLError, timeouts
        raise FetchError(f"{url}: {exc}") from None


def http_get_with(ca_file: Path) -> Callable[[str], tuple[int, str]]:
    """http_get that verifies against the root certificates in `ca_file` alone, for a machine whose own list is out of date."""
    context = ssl.create_default_context(cafile=str(ca_file))
    return lambda url: http_get(url, context)


def looks_like_challenge(text: str) -> bool:
    """A page that is a challenge and not the page asked for."""
    head = text[:20000].lower()
    title = re.search(r"<title[^>]*>(.*?)</title>", head, re.S)
    if title and any(mark in title.group(1) for mark in CHALLENGE_TITLES):
        return True
    return any(mark in head for mark in CHALLENGE_SCRIPTS)


def robots_allow(text: str, url: str, agent: str = USER_AGENT) -> bool:
    """Whether a robots.txt lets `agent` read an address, by RFC 9309: "*" and "$"
    are wildcards, the longest rule that fits decides, and Allow wins a tie. The
    parser of the standard library takes the first rule and knows no wildcard."""
    token = agent.split("/")[0].strip().lower()
    groups: dict[str, list[tuple[bool, str]]] = {}
    names: list[str] = []
    in_rules = False
    for line in text.splitlines():
        key, colon, value = line.split("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent" and colon:
            if in_rules:
                names, in_rules = [], False
            names.append(value.lower())
            groups.setdefault(value.lower(), [])
        elif key in ("allow", "disallow") and colon:
            in_rules = True
            if value:
                for name in names:
                    groups[name].append((key == "allow", value))
    parts = urllib.parse.urlsplit(url)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    fitting = []
    for allow, rule in groups.get(token, groups.get("*", [])):
        pattern = ".*".join(re.escape(piece) for piece in rule.removesuffix("$").split("*"))
        if re.match(pattern + ("$" if rule.endswith("$") else ""), path):
            fitting.append((len(rule), allow))
    return max(fitting)[1] if fitting else True


class Fetcher:
    def __init__(self, cache_dir: Path | None = DEFAULT_CACHE, delay: float = DEFAULT_DELAY, offline: bool = False,
                 transport: Callable[[str], tuple[int, str]] = http_get,
                 sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
                 now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.timezone.utc)):
        self.cache_dir = cache_dir
        self.delay = max(delay, MIN_DELAY)
        self.offline = offline
        self.transport, self.sleep, self.clock, self.now = transport, sleep, clock, now
        self.requests = 0      # network requests made
        self.from_cache = 0    # pages served from the cache
        self.list_read: dt.date | None = None  # the day the first page given out was read: a site's list. collect_calls.py resets it for each site
        self._last: float | None = None
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._crawl_delay: dict[str, float] = {}
        self._rules: dict[str, str] = {}

    # ---------- cache ----------

    def _cache_file(self, url: str) -> Path | None:
        if self.cache_dir is None:
            return None
        return self.cache_dir / (hashlib.sha256(url.encode()).hexdigest()[:32] + ".json")

    def _cached(self, url: str, max_age_days: float | None) -> str | None:
        path = self._cache_file(url)
        if path is None or not path.is_file():
            return None
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            age = self.now() - dt.datetime.fromisoformat(saved["fetched"])
        except (ValueError, KeyError):
            return None
        if self.offline or max_age_days is None or age <= dt.timedelta(days=max_age_days):
            self._note(dt.datetime.fromisoformat(saved["fetched"]))
            return saved["text"]
        return None

    def _note(self, moment: dt.datetime) -> None:
        self.list_read = self.list_read or moment.astimezone().date()

    def read_on(self, url: str) -> dt.date | None:
        """The day a page in the cache was read."""
        path = self._cache_file(url)
        if path is None or not path.is_file():
            return None
        return dt.datetime.fromisoformat(json.loads(path.read_text(encoding="utf-8"))["fetched"]).astimezone().date()

    def _store(self, url: str, text: str) -> None:
        path = self._cache_file(url)
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"url": url, "fetched": self.now().isoformat(), "text": text}), encoding="utf-8")

    # ---------- public repositories ----------

    def checkout(self, repository: str) -> tuple[Path, str]:
        """A shallow copy of a public git repository in the cache, and its commit.
        One request for the whole list, instead of one for each of its files."""
        root = (self.cache_dir or DEFAULT_CACHE) / "repositories" / re.sub(r"[^a-z0-9]+", "-", repository.split("//")[-1].lower())
        if not self.offline:
            root.parent.mkdir(parents=True, exist_ok=True)
            steps = ([["git", "-C", str(root), "fetch", "--quiet", "--depth", "1", "origin", "HEAD"],
                      ["git", "-C", str(root), "reset", "--quiet", "--hard", "FETCH_HEAD"]] if (root / ".git").is_dir()
                     else [["git", "clone", "--quiet", "--depth", "1", repository, str(root)]])
            for step in steps:
                done = subprocess.run(step, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if done.returncode:
                    raise FetchError(f"{repository}: {(done.stderr.strip().splitlines() or ['git failed'])[-1][:200]}")
            self.requests += 1
        if not (root / ".git").is_dir():
            raise FetchError(f"{repository}: not in the cache")
        stamp = root / ".git" / "shallow"
        if self.offline and stamp.is_file():
            self._note(dt.datetime.fromtimestamp(stamp.stat().st_mtime, dt.timezone.utc))
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
        return root, head.stdout.strip()

    # ---------- network ----------

    def _request(self, url: str) -> tuple[int, str]:
        if self.offline:
            raise FetchError(f"{url}: not in the cache, and --offline was given")
        if self._last is not None:
            # A site's own Crawl-delay is kept when it asks for more than the reader's pause.
            asked = self._crawl_delay.get(urllib.parse.urlsplit(url).netloc, 0.0)
            wait = max(self.delay, asked) - (self.clock() - self._last)
            if wait > 0:
                self.sleep(wait)
        try:
            return self.transport(url)
        finally:
            self._last = self.clock()
            self.requests += 1

    def _allowed(self, url: str) -> bool:
        parts = urllib.parse.urlsplit(url)
        host = f"{parts.scheme}://{parts.netloc}"
        if host not in self._robots:
            robots_url = host + "/robots.txt"
            rules = urllib.robotparser.RobotFileParser()
            text = self._cached(robots_url, 1.0)
            if text is None:
                status, body = self._request(robots_url)
                if status in REFUSAL_STATUS or (status == 200 and looks_like_challenge(body)):
                    raise Refused(robots_url, f"robots.txt answered HTTP {status}", status)
                if status >= 500:
                    raise FetchError(f"{robots_url}: HTTP {status}")
                text = body if status == 200 else ""  # no robots.txt: nothing is disallowed
                self._store(robots_url, text)
            rules.parse(text.splitlines())
            self._rules[host] = text
            self._robots[host] = rules
            try:
                self._crawl_delay[parts.netloc] = float(rules.crawl_delay(USER_AGENT) or 0.0)
            except (TypeError, ValueError):
                pass
        return robots_allow(self._rules[host], url)

    def get(self, url: str, max_age_days: float | None = 1.0) -> str:
        """The page's text. `max_age_days` is how old a cached copy may be;
        None takes any cached copy, 0 always asks the site."""
        text = self._cached(url, max_age_days)
        if text is not None:
            self.from_cache += 1
            return text
        if not self._allowed(url):
            raise Refused(url, "disallowed by robots.txt")
        status, body = self._request(url)
        if status in REFUSAL_STATUS:
            raise Refused(url, f"HTTP {status}", status)
        if looks_like_challenge(body):
            raise Refused(url, f"challenge page (HTTP {status})", status)
        if status != 200:
            raise FetchError(f"{url}: HTTP {status}")
        self._store(url, body)
        return body
