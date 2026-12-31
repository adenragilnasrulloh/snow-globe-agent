import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agent  # noqa: E402
from agent import brief, brief_text, daily_idea, day_plan, focus_of_the_day, load_deadlines, urgency  # noqa: E402

NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)


def make(title, days, kind="task"):
    return {"title": title, "due": NOW + timedelta(days=days), "kind": kind, "note": ""}


def test_urgency_bands():
    assert urgency(-1) == "overdue"
    assert urgency(0) == "today"
    assert urgency(2) == "urgent"
    assert urgency(7) == "this-week"
    assert urgency(30) == "later"


def test_daily_idea_deterministic_and_rich():
    a, b = daily_idea(date(2026, 12, 26)), daily_idea(date(2026, 12, 26))
    assert a == b and a["title"] and a["format"] and a["effort_minutes"] > 0
    # A week of ideas should not be the same idea seven times.
    week = {daily_idea(date(2026, 12, 26) + timedelta(days=i))["title"] for i in range(7)}
    assert len(week) >= 4


def test_brief_shape_and_next():
    b = brief(now=NOW, include_connector=False)
    assert b["next_deadline"]["title"] == "Post build-in-public update"
    assert b["next_deadline"]["days_left"] == 2
    assert sum(b["counts"].values()) == len(b["deadlines"]) == 4
    assert b["content_idea"]["date"] == "2026-12-26"
    assert b["focus"]["title"] and b["plan"]["weather"]


def test_focus_prefers_overdue_then_urgent():
    rows = agent._rows([make("Later thing", 20), make("Urgent thing", 1),
                        make("Overdue thing", -3)], NOW)
    focus = focus_of_the_day(rows)
    assert focus["title"] == "Overdue thing" and focus["mode"] == "rescue"
    rows = agent._rows([make("Later thing", 20), make("Urgent thing", 1)], NOW)
    assert focus_of_the_day(rows)["title"] == "Urgent thing"


def test_focus_energy_sizing():
    rows = agent._rows([make("Ship it", 1, kind="hackathon")], NOW)
    low, high = focus_of_the_day(rows, "low"), focus_of_the_day(rows, "high")
    assert low["timebox_minutes"] == 25 and "Low-energy" in low["next_action"]
    assert high["timebox_minutes"] == 90
    assert focus_of_the_day(rows, "banana")["energy"] == "medium"


def test_focus_empty_garland():
    focus = focus_of_the_day([])
    assert focus["mode"] == "explore" and focus["deadline"] is None


def test_day_plan_load_and_blocks():
    calm = day_plan(agent._rows([make("Far away", 30)], NOW), "medium")
    stormy = day_plan(agent._rows([make("A", -1), make("B", 0), make("C", 1)], NOW), "low")
    assert calm["load_score"] == 0 and calm["weather"] == "glassy calm"
    assert stormy["load_score"] >= 8 and stormy["weather"] == "stormy"
    # Low energy drops the content block; medium keeps it.
    assert all(b["label"] != "Content idea" for b in stormy["blocks"])
    assert any(b["label"] == "Content idea" for b in calm["blocks"])


def test_load_deadlines_skips_malformed(tmp_path=None):
    import tempfile
    rows = [
        {"title": "Good", "due": "2027-01-02T07:59:00Z", "kind": "hackathon"},
        {"title": "No due date"},
        {"due": "2027-01-01T00:00:00Z"},
        {"title": "Bad date", "due": "next Tuesday-ish"},
        "not a dict",
        {"title": "Naive date ok", "due": "2027-01-03T00:00:00"},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "deadlines.json"
        path.write_text(json.dumps(rows), encoding="utf-8")
        items = load_deadlines(path)
        assert [i["title"] for i in items] == ["Good", "Naive date ok"]
        assert all(i["due"].tzinfo is not None for i in items)
        # Missing / broken file -> empty list, never an exception.
        assert load_deadlines(Path(tmp) / "missing.json") == []
        path.write_text("{broken json", encoding="utf-8")
        assert load_deadlines(path) == []


def test_connector_not_configured_is_graceful():
    old = os.environ.pop("GITHUB_CONNECTOR_GATEWAY_URL", None)
    try:
        status = agent.github_via_connector()
        assert status["status"] == "not-configured" and status["hint"]
        b = brief(now=NOW, include_connector=True)
        assert b["connector"]["status"] == "not-configured"
        assert "not configured" in brief_text(b)
    finally:
        if old is not None:
            os.environ["GITHUB_CONNECTOR_GATEWAY_URL"] = old


def test_connector_unreachable_is_graceful():
    old = os.environ.get("GITHUB_CONNECTOR_GATEWAY_URL")
    os.environ["GITHUB_CONNECTOR_GATEWAY_URL"] = "http://127.0.0.1:9/gateway"
    try:
        status = agent.github_via_connector()
        assert status["status"] == "error" and status["hint"]
    finally:
        if old is None:
            os.environ.pop("GITHUB_CONNECTOR_GATEWAY_URL", None)
        else:
            os.environ["GITHUB_CONNECTOR_GATEWAY_URL"] = old


def test_brief_text_mentions_focus_and_idea():
    b = brief(now=NOW, include_connector=False, energy="low")
    text = brief_text(b)
    assert "Focus of the day" in text and b["focus"]["title"] in text
    assert b["content_idea"]["title"] in text
    assert "Deadline weather" in text


def test_dashboard_renders_focus_and_connector():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import app
    page = app.render(brief(now=NOW, include_connector=False) | {"connector": agent.connector_status()})
    assert "Snow Globe Agent" in page
    assert "Focus of the day" in page and "Shake the globe" in page
    assert "GitHub connector" in page
    assert "{focus_title}" not in page and "{rows}" not in page
