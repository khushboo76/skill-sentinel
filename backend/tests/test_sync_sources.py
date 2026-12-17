import json
from datetime import date, datetime, timedelta, timezone

from app.database import SessionLocal
from app.models import ActivityLog, DailyActivity, SolvedTopic, utcnow
from app.services import github, leetcode

GH_HTML = """
<td tabindex="0" data-ix="0" style="width: 10px" data-date="2026-03-01" id="contribution-day-component-0-0" data-level="2" class="ContributionCalendar-day"></td>
<td tabindex="0" data-ix="1" style="width: 10px" data-date="2026-03-02" id="contribution-day-component-0-1" data-level="0" class="ContributionCalendar-day"></td>
<tool-tip id="t1" for="contribution-day-component-0-0" popover="manual" class="sr-only">8 contributions on March 1st.</tool-tip>
<tool-tip id="t2" for="contribution-day-component-0-1" popover="manual" class="sr-only">No contributions on March 2nd.</tool-tip>
"""


def test_github_calendar_parse():
    assert github.parse_calendar(GH_HTML) == [(date(2026, 3, 1), 8)]


def test_github_languages_keep_every_meaningful_one():
    assert github._languages({"Python": 700, "JavaScript": 250, "HTML": 40, "CSS": 10}, "Python") == ["Python", "JavaScript"]
    assert github._languages({}, "Go") == ["Go"]


def test_notebooks_count_as_python():
    assert github._languages({"Jupyter Notebook": 900, "Python": 100}, None) == ["Python"]
    assert github._languages({}, "Jupyter Notebook") == ["Python"]


def test_events_attribute_forks_and_org_repos(monkeypatch):
    events = [{"type": "PushEvent", "repo": {"name": "someorg/api"}, "created_at": "2026-12-15T10:00:00Z",
               "payload": {"commits": [{}, {}]}},
              {"type": "PushEvent", "repo": {"name": "me/known"}, "created_at": "2026-12-15T10:00:00Z", "payload": {}},
              {"type": "WatchEvent", "repo": {"name": "x/y"}, "created_at": "2026-12-15T10:00:00Z"}]
    calls = []

    def fake_get(client, path, params=None):
        calls.append(path)
        return events if path.endswith("/events/public") else {"Python": 100}

    monkeypatch.setattr(github, "_get", fake_get)
    out = github._from_events(None, "me", {"me/known"})
    assert [a["skill_name"] for a in out] == ["Python", "Python"]  # two commits in someorg/api only
    assert out[0]["timestamp"] == datetime(2026, 12, 15, 10)
    assert "/repos/someorg/api/languages" in calls


def test_leetcode_calendar_parse():
    raw = json.dumps({"1767225600": 3, "1767312000": 1})  # 2026-01-01, 2026-01-02
    assert leetcode.parse_calendar(raw) == [(date(2026, 1, 1), 3), (date(2026, 1, 2), 1)]
    assert leetcode.parse_calendar("not json") == []


def test_heatmap_prefers_source_calendar(signup):
    alice = signup()
    uid = alice.get("/api/auth/me").json()["id"]
    day = utcnow().date() - timedelta(days=2)
    with SessionLocal() as db:
        # Three per-skill logs for one real day of GitHub work, plus a calendar saying 5 contributions.
        db.add_all(ActivityLog(user_id=uid, source="github", activity_type="commit", skill_name=n,
                               timestamp=datetime.combine(day, datetime.min.time())) for n in ("Python", "JS", "CSS"))
        db.add(DailyActivity(user_id=uid, source="github", day=day, count=5))
        db.commit()
    heat = alice.get("/api/analytics/heatmap").json()
    assert heat == [{"date": day.isoformat(), "count": 5}]


def _fake_leetcode(now, recent_ok=True):
    def fake_post(client, query, variables):
        if "matchedUser" in query:
            return {"data": {"matchedUser": {
                "submitStatsGlobal": {"acSubmissionNum": [{"difficulty": "All", "count": 4}]},
                "userCalendar": {"submissionCalendar": json.dumps({str(now): 2})},
                "tagProblemCounts": {"advanced": [{"tagName": "Graph", "problemsSolved": 3}],
                                     "intermediate": [{"tagName": "Array", "problemsSolved": 7}],
                                     "fundamental": [{"tagName": "Tree", "problemsSolved": 0}]}}}}
        if "recentAcSubmissionList" in query:
            return {"data": {"recentAcSubmissionList": [{"titleSlug": "two-sum", "timestamp": str(now)}] if recent_ok else None}}
        if "question(" in query:
            return {"data": {"question": {"difficulty": "Easy", "topicTags": [{"name": "Array"}]}}}
        return {"data": {"recentSubmissionList": [
            {"timestamp": str(now), "statusDisplay": "Wrong Answer", "lang": "python3"},
            {"timestamp": str(now - 86400), "statusDisplay": "Accepted", "lang": "cpp"}]}}
    return fake_post


def _utc(dt):
    return int(dt.replace(tzinfo=timezone.utc).timestamp())


def test_leetcode_topics_languages_and_totals(monkeypatch):
    monkeypatch.setattr(leetcode, "_post", _fake_leetcode(_utc(datetime(2026, 12, 15, 12))))
    res = leetcode.fetch_activity("me")
    assert res["note"] is None and res["stats"]["all"] == 4 and res["calendar"]
    assert res["topics"] == {"Graph": 3, "Array": 7}  # zero-solved tags are left out
    assert {(a["skill_name"], a["activity_type"]) for a in res["activities"]} == {
        ("Array", "solve"), ("Python", "code"), ("C++", "code")}


def test_topics_still_sync_when_recent_list_is_empty(monkeypatch):
    monkeypatch.setattr(leetcode, "_post", _fake_leetcode(_utc(datetime(2026, 12, 15, 12)), recent_ok=False))
    res = leetcode.fetch_activity("me")
    assert res["topics"] == {"Graph": 3, "Array": 7}


def test_solved_topics_become_dsa_skills(signup):
    alice = signup()
    uid = alice.get("/api/auth/me").json()["id"]
    with SessionLocal() as db:
        db.add_all([SolvedTopic(user_id=uid, skill_name="Graph", solved=12), SolvedTopic(user_id=uid, skill_name="Array", solved=30)])
        db.commit()
    skills = {s["skill_name"]: s for s in alice.post("/api/skills/recompute").json()}
    assert skills["Graph"]["category"] == "dsa" and skills["Graph"]["activity_count"] == 12
    assert skills["Array"]["last_activity_at"] is None
    # deleting a skill must not let the totals bring it back
    alice.delete(f"/api/skills/{skills['Graph']['id']}")
    assert "Graph" not in [s["skill_name"] for s in alice.get("/api/skills").json()]


def test_github_graphql_calendar_parse():
    data = {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": [
        {"contributionDays": [{"date": "2026-03-01", "contributionCount": 4}, {"date": "2026-03-02", "contributionCount": 0}]}]}}}}}
    assert github.parse_graphql_calendar(data) == [(date(2026, 3, 1), 4)]
    assert github.parse_graphql_calendar({"errors": []}) == []
