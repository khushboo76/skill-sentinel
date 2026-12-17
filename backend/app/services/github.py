"""GitHub sync: per-repo languages and commits through the REST API, plus the contribution calendar."""
import re
from datetime import date, datetime, timedelta, timezone

import httpx

from ..config import settings

MAX_REPOS = 20  # repos that get detailed lookups (2 API calls each) without a token
MAX_REPOS_WITH_TOKEN = 50  # a connected account has 5,000 calls an hour, so look at more
MAX_EVENT_REPOS = 8  # extra repos found only through recent push events (forks, org repos), 1 call each
MIN_SHARE = 0.05  # a language needs at least 5% of a repo's bytes to count as used there
# Notebooks are how a lot of Python gets written; GitHub reports them as their own language.
ALIASES = {"Jupyter Notebook": "Python"}


class SyncError(Exception):
    """Raised with a message that is safe to show to the user."""


class RateLimitError(SyncError):
    pass


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None)


def _get(client: httpx.Client, path: str, params: dict | None = None):
    try:
        r = client.get(path, params=params)
    except httpx.HTTPError:
        raise SyncError("Could not reach GitHub. Check your connection and try again.")
    if r.status_code == 401:
        raise SyncError("Your GitHub connection has expired or was revoked. Reconnect GitHub in Settings.")
    if r.status_code == 404:
        raise SyncError("GitHub user not found. Reconnect GitHub in Settings.")
    if r.status_code in (403, 429):
        raise RateLimitError("GitHub rate limit reached. Try again in an hour.")
    if r.status_code == 409:  # empty repository
        return []
    if r.status_code >= 400:
        raise SyncError(f"GitHub returned an error ({r.status_code}). Try again later.")
    return r.json()


def parse_calendar(html: str) -> list[tuple[date, int]]:
    """Read (day, contributions) pairs from github.com/users/<name>/contributions."""
    day_by_id = {}
    for tag in re.findall(r"<td\b[^>]*>", html):
        d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        i = re.search(r'\bid="([^"]+)"', tag)
        if d and i:
            day_by_id[i.group(1)] = d.group(1)
    out = []
    for m in re.finditer(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>\s*([^<]*?)\s*</tool-tip>', html):
        day, n = day_by_id.get(m.group(1)), re.match(r"(\d+) contribution", m.group(2))
        if day and n and int(n.group(1)) > 0:
            out.append((date.fromisoformat(day), int(n.group(1))))
    return out


def parse_graphql_calendar(data: dict) -> list[tuple[date, int]]:
    try:
        weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        return [(date.fromisoformat(d["date"]), d["contributionCount"])
                for w in weeks for d in w["contributionDays"] if d["contributionCount"] > 0]
    except (KeyError, TypeError, ValueError):
        return []


_CAL_QUERY = ("query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{"
              "weeks{contributionDays{date contributionCount}}}}}}")


def fetch_calendar(username: str, token: str | None = None) -> list[tuple[date, int]]:
    """Every commit, PR, issue and review of the last year. Official API when connected, page otherwise."""
    if token:
        try:
            r = httpx.post("https://api.github.com/graphql", json={"query": _CAL_QUERY, "variables": {"l": username}},
                           headers={"Authorization": f"Bearer {token}", "User-Agent": "skill-sentinel"}, timeout=15)
            days = parse_graphql_calendar(r.json()) if r.status_code == 200 else []
            if days:
                return days
        except (httpx.HTTPError, ValueError):
            pass
    try:
        r = httpx.get(f"https://github.com/users/{username}/contributions", timeout=15,
                      headers={"User-Agent": "skill-sentinel"}, follow_redirects=True)
        return parse_calendar(r.text) if r.status_code == 200 else []
    except httpx.HTTPError:
        return []


def _languages(by_bytes: dict, primary: str | None) -> list[str]:
    total = sum(by_bytes.values())
    if not total:
        return [ALIASES.get(primary, primary)] if primary else []
    ranked = sorted(by_bytes, key=by_bytes.get, reverse=True)
    picked = [lang for i, lang in enumerate(ranked) if i == 0 or by_bytes[lang] / total >= MIN_SHARE]
    return list(dict.fromkeys(ALIASES.get(lang, lang) for lang in picked))


def _from_events(client: httpx.Client, username: str, skip: set[str]) -> list[dict]:
    events = _get(client, f"/users/{username}/events/public", {"per_page": 100})
    pushes: dict[str, list[tuple[datetime, int]]] = {}
    for e in events if isinstance(events, list) else []:
        full = e.get("repo", {}).get("name", "")
        if e.get("type") == "PushEvent" and full.lower() not in skip:
            size = len(e.get("payload", {}).get("commits") or []) or 1
            pushes.setdefault(full, []).append((_parse(e["created_at"]), min(size, 20)))
    out = []
    for full in list(pushes)[:MAX_EVENT_REPOS]:
        langs = _languages(_get(client, f"/repos/{full}/languages") or {}, None)
        out += [{"skill_name": lang, "activity_type": "commit", "timestamp": ts, "difficulty": None}
                for ts, n in pushes[full] for _ in range(n) for lang in langs]
    return out


def fetch_activity(username: str, token: str | None = None) -> tuple[list[dict], list[tuple[date, int]], str | None]:
    """Returns (activities, calendar, note). The note says when the result is less detailed than usual."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "skill-sentinel"}
    token = token or settings.github_token or None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    max_repos = MAX_REPOS_WITH_TOKEN if token else MAX_REPOS
    since = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")

    out: list[dict] = []
    note = None
    with httpx.Client(base_url="https://api.github.com", headers=headers, timeout=15) as client:
        repos = [r for r in _get(client, f"/users/{username}/repos", {"per_page": 100, "sort": "pushed"}) if not r.get("fork")]

        detailed = set()
        for r in repos[:max_repos]:
            try:
                langs = _languages(_get(client, f"/repos/{username}/{r['name']}/languages") or {}, r.get("language"))
                commits = _get(client, f"/repos/{username}/{r['name']}/commits",
                               {"author": username, "since": since, "per_page": 100})
            except RateLimitError:
                note = "GitHub's rate limit stopped the sync part-way, so some repos have less detail. Try again in an hour for a full sync."
                break
            except SyncError:
                continue  # one unreadable repo shouldn't fail the whole sync
            detailed.add(r["name"])
            stamps = [(_parse(c["commit"]["author"]["date"]), "commit") for c in commits if isinstance(c, dict)]
            if not stamps and r.get("pushed_at"):
                stamps = [(_parse(r["pushed_at"]), "repo_push")]
            out += [{"skill_name": lang, "activity_type": kind, "timestamp": ts, "difficulty": None}
                    for ts, kind in stamps for lang in langs]

        # Everything else: the repo's main language, dated by its last push.
        for r in repos:
            if r["name"] not in detailed and r.get("language") and r.get("pushed_at"):
                out.append({"skill_name": ALIASES.get(r["language"], r["language"]), "activity_type": "repo_push",
                            "timestamp": _parse(r["pushed_at"]), "difficulty": None})

        # Recent pushes to repos the list above misses: forks, organisation repos, repos beyond the first 20.
        if not note:
            try:
                out += _from_events(client, username, {f"{username}/{n}".lower() for n in detailed})
            except RateLimitError:
                note = "GitHub's rate limit stopped the sync part-way, so some repos have less detail. Try again in an hour for a full sync."
            except SyncError:
                pass

    return out, fetch_calendar(username, token), note
