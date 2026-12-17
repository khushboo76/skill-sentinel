"""LeetCode sync via the public GraphQL endpoint."""
import json
from datetime import date, datetime, timezone

import httpx

from .github import SyncError

URL = "https://leetcode.com/graphql"
HEADERS = {"Content-Type": "application/json", "Referer": "https://leetcode.com", "User-Agent": "skill-sentinel"}
MAX_PROBLEMS = 40  # distinct recent problems looked up for their topic tags

# Each query is separate so that one field changing or failing can't take the others down.
Q_PROFILE = """
query($u: String!) {
  matchedUser(username: $u) {
    submitStatsGlobal { acSubmissionNum { difficulty count } }
    userCalendar { submissionCalendar }
    tagProblemCounts {
      advanced { tagName problemsSolved }
      intermediate { tagName problemsSolved }
      fundamental { tagName problemsSolved }
    }
  }
}"""
Q_RECENT_AC = "query($u: String!, $n: Int!) { recentAcSubmissionList(username: $u, limit: $n) { titleSlug timestamp } }"
Q_QUESTION = "query($s: String!) { question(titleSlug: $s) { difficulty topicTags { name } } }"
Q_LANGS = "query($u: String!) { recentSubmissionList(username: $u, limit: 50) { timestamp statusDisplay lang } }"
LANGUAGES = {
    "python": "Python", "python3": "Python", "cpp": "C++", "c": "C", "java": "Java", "javascript": "JavaScript",
    "typescript": "TypeScript", "golang": "Go", "rust": "Rust", "kotlin": "Kotlin", "swift": "Swift",
    "csharp": "C#", "ruby": "Ruby", "php": "PHP", "scala": "Scala",
}


def _post(client: httpx.Client, query: str, variables: dict) -> dict:
    try:
        r = client.post(URL, json={"query": query, "variables": variables})
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError:
        raise SyncError("Could not reach LeetCode. Try again in a few minutes.")


def _when(ts) -> datetime:
    return datetime.fromtimestamp(int(ts), timezone.utc).replace(tzinfo=None)


def parse_calendar(raw) -> list[tuple[date, int]]:
    """submissionCalendar is a JSON string: {"<unix day>": <submissions>}."""
    try:
        data = json.loads(raw) if isinstance(raw, str) else (raw or {})
        days: dict[date, int] = {}
        for ts, n in data.items():
            d = _when(ts).date()
            days[d] = days.get(d, 0) + int(n)
        return sorted(days.items())
    except (ValueError, TypeError, AttributeError):
        return []


def fetch_about_me(username: str) -> str:
    """The profile summary text, used to check a verification code."""
    with httpx.Client(headers=HEADERS, timeout=15) as client:
        data = (_post(client, "query($u: String!) { matchedUser(username: $u) { profile { aboutMe } } }",
                      {"u": username}).get("data") or {})
    user = data.get("matchedUser")
    if not user:
        raise SyncError("LeetCode user not found. Check the username.")
    return (user.get("profile") or {}).get("aboutMe") or ""


def _recent_ac(client: httpx.Client, username: str) -> list[dict]:
    for n in (50, 20):  # some deployments cap the list, so fall back to a smaller ask
        try:
            subs = (_post(client, Q_RECENT_AC, {"u": username, "n": n}).get("data") or {}).get("recentAcSubmissionList")
        except SyncError:
            subs = None
        if subs:
            return subs
    return []


def fetch_activity(username: str) -> dict:
    """Returns activities, stats, calendar, topics ({tag: solved all-time}) and an optional note."""
    notes = []
    with httpx.Client(headers=HEADERS, timeout=15) as client:
        user = ((_post(client, Q_PROFILE, {"u": username}).get("data") or {}).get("matchedUser"))
        if not user:
            raise SyncError("LeetCode user not found. Check the username in Settings.")

        counts = {c["difficulty"].lower(): c["count"] for c in user["submitStatsGlobal"]["acSubmissionNum"]}
        stats = {k: counts.get(k, 0) for k in ("all", "easy", "medium", "hard")}
        calendar = parse_calendar((user.get("userCalendar") or {}).get("submissionCalendar"))

        # All-time solved count per topic. No dates, but it means every topic you've worked on shows up.
        topics: dict[str, int] = {}
        for level in (user.get("tagProblemCounts") or {}).values():
            for t in level or []:
                if t.get("problemsSolved"):
                    topics[t["tagName"]] = topics.get(t["tagName"], 0) + t["problemsSolved"]

        # Dated topic activity: the tags of your recent accepted problems.
        out = []
        questions: dict[str, dict] = {}
        lookups_ok = True
        for sub in _recent_ac(client, username):
            slug = sub["titleSlug"]
            if slug not in questions and lookups_ok and len(questions) < MAX_PROBLEMS:
                try:
                    q = (_post(client, Q_QUESTION, {"s": slug}).get("data") or {}).get("question")
                except SyncError:
                    lookups_ok = False  # probably rate limited: keep what we have
                    notes.append("LeetCode stopped answering part-way, so only some recent problems have dated topics.")
                    continue
                questions[slug] = q or {}
            for tag in questions.get(slug, {}).get("topicTags", []):
                out.append({"skill_name": tag["name"], "activity_type": "solve", "timestamp": _when(sub["timestamp"]),
                            "difficulty": questions[slug].get("difficulty")})

        # Every submission is code in some language, so attempts count towards that language too.
        try:
            subs = (_post(client, Q_LANGS, {"u": username}).get("data") or {}).get("recentSubmissionList") or []
        except SyncError:
            subs = []
        langs = 0
        for sub in subs:
            lang = LANGUAGES.get(str(sub.get("lang", "")).lower())
            if lang:
                langs += 1
                out.append({"skill_name": lang, "activity_type": "code", "timestamp": _when(sub["timestamp"]), "difficulty": None})
        if not langs:
            notes.append("LeetCode didn't return the languages of your recent submissions, so language skills (like Python) weren't updated from LeetCode.")
    return {"activities": out, "stats": stats, "calendar": calendar, "topics": topics, "note": " ".join(notes) or None}
