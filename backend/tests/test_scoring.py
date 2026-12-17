from datetime import date, datetime, timedelta

import pytest

from app.routers.analytics import streaks
from app.services.scoring import compute_skill, days_until_inactive, forecast

NOW = datetime(2026, 1, 1, 12)


def ago(days, n=1):
    return [NOW - timedelta(days=days, hours=i) for i in range(n)]


def test_no_activity_is_inactive():
    r = compute_skill([], "language", NOW)
    assert r["score"] == 0 and r["decay_probability"] == 1 and r["risk_category"] == "Inactive"


def test_recency_halves_at_half_life():
    r = compute_skill(ago(45), "language", NOW)  # half-life 45, one activity
    assert r["score"] == pytest.approx(0.5 * 0.5 + 0.2 * (1 / 8), abs=1e-3)
    # recency 0.5 -> decay 0.5, plus 0.15 because last 30 days < previous 30
    assert r["decay_probability"] == pytest.approx(0.65, abs=1e-3)
    assert r["risk_category"] == "Decaying"


def test_half_life_by_category():
    assert compute_skill(ago(1), "dsa", NOW)["half_life_days"] == 60
    assert compute_skill(ago(1), "language", NOW)["half_life_days"] == 45
    assert compute_skill(ago(1), "other", NOW)["half_life_days"] == 30


def test_busy_recent_skill_is_improving():
    r = compute_skill([NOW - timedelta(days=i) for i in range(10)], "language", NOW)
    assert r["score"] == pytest.approx(0.5 + 0.3 + 0.2 * 2 / 8, abs=1e-3)
    assert r["risk_category"] == "Improving"


def test_steady_activity_is_consistent():
    r = compute_skill([NOW - timedelta(days=3 * i) for i in range(20)], "language", NOW)
    assert r["decay_probability"] == pytest.approx(0, abs=1e-3)
    assert r["risk_category"] == "Consistent"


def test_at_risk_and_inactive():
    assert compute_skill(ago(30), "dsa", NOW)["risk_category"] == "At Risk"
    assert compute_skill(ago(61), "dsa", NOW)["risk_category"] == "Inactive"


def test_forecast_and_days_until_inactive():
    assert forecast(0.8, 45, 45) == pytest.approx(0.4)
    assert days_until_inactive(0.6, 30) == 61  # 30 * log2(4) = 60, first day strictly below is 61
    assert days_until_inactive(0.1, 30) == 0
    s = 0.6
    assert forecast(s, 30, 61) < 0.15 <= forecast(s, 30, 60)


def test_streaks():
    today = date(2026, 1, 10)
    days = {date(2026, 1, d) for d in (1, 2, 3, 7, 8, 9)}
    assert streaks(days, today) == (3, 3)  # today empty, yesterday counts
    assert streaks(set(), today) == (0, 0)
