#!/usr/bin/env python3
"""Snow Globe Agent — a deterministic personal agent for Fly.io Hack-mas 2026.

No paid model API: every answer is computed locally from your deadline list,
so running it costs nothing beyond the Sprite itself. On a Sprite it can also
call the GitHub API through a Sprites connector (the gateway attaches the
credential; no token ever lives in this code or on the Sprite).

The agent does three jobs every morning:
1. Bands every deadline by urgency (overdue / today / urgent / this-week / later).
2. Picks ONE focus for the day and turns it into a concrete next action,
   sized to the energy you say you have (low / medium / high).
3. Deals one deterministic content idea, so "what should I post?" is never
   a decision you have to make before coffee.
"""
import argparse
import hashlib
import json
import os
import subprocess
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_FILE = Path(os.environ.get("DEADLINES_FILE", BASE / "data" / "deadlines.json"))

# (title, prompt, format, effort_minutes)
CONTENT_IDEAS = [
    ("60-second build log", "Film one tiny thing you shipped today, ugly sweater optional.", "video", 15),
    ("Deadline countdown post", "Share your nearest deadline and the one step you will take tonight.", "text", 5),
    ("Before / after screenshot", "Post yesterday's dashboard next to today's and name one change.", "image", 10),
    ("Teach one trick", "Explain one shortcut you used this week in three sentences.", "text", 10),
    ("Snow-globe tour", "Give a 30-second tour of your agent's dashboard and shake the globe.", "video", 15),
    ("Mistake of the week", "Share one bug, what caused it, and the one-line fix.", "text", 10),
    ("Ask the audience", "Poll followers: which project should get tomorrow's hour?", "poll", 5),
    ("Numbers post", "Publish three honest numbers: days left, tasks done, hours spent.", "text", 5),
    ("Ugly sweater audit", "Rate your own UI's tackiness 1-10 and defend the score in public.", "image", 10),
    ("One-line agent diary", "What did your agent tell you this morning? Quote it, react to it.", "text", 5),
    ("Connector explainer", "Explain in plain words how a credential can stay out of your code.", "text", 15),
    ("Tiny demo, big claim", "Record the smallest possible demo and make the boldest honest claim.", "video", 20),
    ("Gratitude garland", "Thank three tools or people that made this week's build cheaper.", "text", 5),
    ("What I'd cut", "Name one feature you would delete and why the project gets better.", "text", 10),
    ("Deadline weather report", "Forecast your week like weather: stormy Tuesday, clear Friday.", "image", 10),
    ("Invite a shake", "Ask followers to reply with their nearest deadline; answer with a focus tip.", "poll", 10),
]

# Per-kind playbooks: how to attack a deadline of this kind.
# (first_step, done_when)
PLAYBOOKS = {
    "hackathon": (
        "Open the submission checklist and tick off what already exists; "
        "the first unticked box is today's work.",
        "A submittable artifact exists end-to-end, even if it is ugly.",
    ),
    "content": (
        "Write the hook line first, in one sentence, before touching any tool.",
        "A draft exists that another human could react to.",
    ),
    "review": (
        "List what shipped since the last review, then pick exactly one next project.",
        "One decision is written down with a date next to it.",
    ),
    "task": (
        "Shrink it until the first step takes under ten minutes, then do that step.",
        "The task is either finished or visibly smaller than this morning.",
    ),
}

ENERGY_TIMEBOX = {"low": 25, "medium": 50, "high": 90}
URGENCY_WEIGHT = {"overdue": 5, "today": 4, "urgent": 3, "this-week": 1, "later": 0}


def _parse_due(value):
    due = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if due.tzinfo is None:
        due = due.replace(tzinfo=timezone.utc)
    return due


def load_deadlines(path=DATA_FILE):
    """Load and sort deadlines. Malformed rows are skipped, never fatal:
    one typo in your JSON should not take the whole agent down."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(raw, list):
        return []
    items = []
    for row in raw:
        if not isinstance(row, dict) or not row.get("title") or not row.get("due"):
            continue
        try:
            due = _parse_due(row["due"])
        except (ValueError, TypeError):
            continue
        items.append({
            "title": str(row["title"]),
            "due": due,
            "kind": str(row.get("kind", "task")),
            "note": str(row.get("note", "")),
        })
    return sorted(items, key=lambda x: x["due"])


def urgency(days_left):
    if days_left < 0:
        return "overdue"
    if days_left == 0:
        return "today"
    if days_left <= 2:
        return "urgent"
    if days_left <= 7:
        return "this-week"
    return "later"


def daily_idea(today=None):
    """One content idea per day, deterministic: same date -> same idea."""
    today = today or date.today()
    seed = int(hashlib.sha256(today.isoformat().encode()).hexdigest(), 16)
    title, prompt, fmt, effort = CONTENT_IDEAS[seed % len(CONTENT_IDEAS)]
    return {"date": today.isoformat(), "title": title, "prompt": prompt,
            "format": fmt, "effort_minutes": effort}


def _rows(deadlines, now):
    rows = []
    for d in deadlines:
        days = (d["due"].date() - now.date()).days
        rows.append({
            "title": d["title"], "kind": d["kind"], "note": d["note"],
            "due": d["due"].isoformat(), "days_left": days,
            "urgency": urgency(days),
        })
    return rows


def focus_of_the_day(rows, energy="medium"):
    """Pick the single most valuable thing to do today.

    Priority: overdue first (oldest pain first), then today, urgent,
    this-week, later. The recommendation is sized to your energy so a
    low-energy day still gets a finishable win instead of guilt.
    """
    energy = energy if energy in ENERGY_TIMEBOX else "medium"
    timebox = ENERGY_TIMEBOX[energy]
    if not rows:
        return {
            "title": "No deadlines on the garland",
            "mode": "explore", "energy": energy, "timebox_minutes": timebox,
            "why": "Nothing is due, so today is for building the next thing.",
            "next_action": "Add one deadline to data/deadlines.json, or prototype the smallest idea you have.",
            "done_when": "One new deadline or one tiny prototype exists.",
            "deadline": None,
        }
    target = min(rows, key=lambda r: (-URGENCY_WEIGHT[r["urgency"]], r["days_left"]))
    first_step, done_when = PLAYBOOKS.get(target["kind"], PLAYBOOKS["task"])
    mode = {"overdue": "rescue", "today": "sprint", "urgent": "sprint",
            "this-week": "steady", "later": "build"}[target["urgency"]]
    if target["urgency"] == "overdue":
        why = f"It is {-target['days_left']} day(s) overdue — clearing it removes the loudest noise first."
    elif target["days_left"] == 0:
        why = "It is due today; everything else can wait until this moves."
    elif target["days_left"] <= 2:
        why = f"Only {target['days_left']} day(s) left — starting today keeps tomorrow calm."
    elif target["days_left"] <= 7:
        why = f"{target['days_left']} day(s) left: close enough to matter, far enough to do it well."
    else:
        why = f"{target['days_left']} day(s) of runway — small progress now compounds."
    if energy == "low":
        action = f"Low-energy mode: just the first step, {timebox} minutes, then stop guilt-free. {first_step}"
    elif energy == "high":
        action = f"High-energy mode: one {timebox}-minute deep block. {first_step}"
    else:
        action = f"One {timebox}-minute focused block. {first_step}"
    return {
        "title": target["title"], "mode": mode, "energy": energy,
        "timebox_minutes": timebox, "why": why, "next_action": action,
        "done_when": done_when, "deadline": target,
    }


def day_plan(rows, energy="medium"):
    """Energy-aware shape of the day: load score + suggested blocks."""
    energy = energy if energy in ENERGY_TIMEBOX else "medium"
    load = sum(URGENCY_WEIGHT[r["urgency"]] for r in rows)
    if load >= 8:
        label = "stormy"
        advice = "Heavy garland. Protect the focus block, defer everything deferrable."
    elif load >= 4:
        label = "breezy"
        advice = "A real but manageable day. Focus first, content idea second."
    elif load >= 1:
        label = "clear"
        advice = "Light load. Bank progress on the nearest deadline, then build for fun."
    else:
        label = "glassy calm"
        advice = "Nothing pressing. Perfect day to prototype or rest without guilt."
    blocks = [{"label": "Focus block", "minutes": ENERGY_TIMEBOX[energy]}]
    if energy != "low":
        blocks.append({"label": "Content idea", "minutes": 15})
    blocks.append({"label": "Shake the globe & log one line", "minutes": 5})
    return {"load_score": load, "weather": label, "advice": advice,
            "energy": energy, "blocks": blocks}


_GATEWAY_CACHE = None


def _find_gateway(node):
    """Recursively find a github gateway_base_url in sprite-env JSON output."""
    if isinstance(node, dict):
        url = node.get("gateway_base_url") or node.get("gateway_url") or ""
        label = " ".join(str(node.get(k, "")) for k in
                         ("provider", "type", "service", "name", "slug")).lower()
        if url and ("github" in label or "/gateway/github/" in url):
            return url
        for value in node.values():
            found = _find_gateway(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _find_gateway(item)
            if found:
                return found
    return ""


def discover_gateway():
    """Gateway base URL: env override, else auto-discover on the Sprite.

    On a Sprite, `sprite-env connectors list` reports the connectors granted
    to this Sprite, including each gateway_base_url — so nothing has to be
    hardcoded or pasted by hand. Off-Sprite this quietly returns "".
    """
    global _GATEWAY_CACHE
    env = os.environ.get("GITHUB_CONNECTOR_GATEWAY_URL", "").strip().rstrip("/")
    if env:
        return env
    if _GATEWAY_CACHE is not None:
        return _GATEWAY_CACHE
    found = ""
    for cmd in (["sprite-env", "connectors", "list"],
                ["sprite-env", "connectors", "find", "github"]):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if out.returncode == 0 and out.stdout.strip():
                found = _find_gateway(json.loads(out.stdout))
                if found:
                    break
        except Exception:
            continue
    if found:  # never cache "not granted yet" — a later grant must be seen
        _GATEWAY_CACHE = found.rstrip("/")
    return _GATEWAY_CACHE or ""


def connector_status():
    """Describe connector configuration without calling it (cheap, offline)."""
    if not discover_gateway():
        return {"status": "not-configured", "source": "not-configured",
                "hint": "Connect GitHub in the Fly dashboard and grant it to this Sprite."}
    return {"status": "configured", "source": "github-connector",
            "repo": os.environ.get("GITHUB_REPO", "") or None}


def github_via_connector():
    """Call GitHub through the Sprites connector gateway, if configured.

    Set GITHUB_CONNECTOR_GATEWAY_URL to the gateway base URL shown on the
    connector page, e.g. http://sprite.internal/v1/gateway/github/<connection_id>
    (Sprites 2) — no Authorization header: the gateway attaches the credential.
    Returns a status dict in every case; errors are reported, never raised,
    so the agent still works offline.
    """
    base = discover_gateway()
    if not base:
        return connector_status()
    repo = os.environ.get("GITHUB_REPO", "")
    path = f"/repos/{repo}/issues?state=open&per_page=5" if repo else "/user/repos?per_page=5&sort=updated"
    try:
        req = urllib.request.Request(base + path, headers={"Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not isinstance(data, list):
            return {"status": "error", "source": "github-connector",
                    "error": "unexpected-response",
                    "hint": "Gateway answered, but not with a list. Check the connector grant."}
        if repo:
            return {"status": "ok", "source": "github-connector", "repo": repo,
                    "open_issues_sample": [i.get("title", "") for i in data
                                           if isinstance(i, dict) and "pull_request" not in i]}
        return {"status": "ok", "source": "github-connector",
                "recent_repos": [r.get("full_name", "") for r in data if isinstance(r, dict)]}
    except urllib.error.HTTPError as exc:
        hint = ("403 usually means the connector has not been granted to this Sprite yet."
                if exc.code == 403 else "Check the gateway URL and connector grant.")
        return {"status": "error", "source": "github-connector",
                "error": f"HTTP {exc.code}", "hint": hint}
    except Exception as exc:  # offline / not on a Sprite / policy deny
        return {"status": "error", "source": "github-connector",
                "error": type(exc).__name__,
                "hint": "Connector unreachable; the agent keeps working offline."}


def brief(now=None, deadlines=None, include_connector=True, energy=None):
    now = now or datetime.now(timezone.utc)
    energy = energy or os.environ.get("SNOW_GLOBE_ENERGY", "medium")
    deadlines = load_deadlines() if deadlines is None else deadlines
    rows = _rows(deadlines, now)
    upcoming = [r for r in rows if r["days_left"] >= 0]
    result = {
        "agent": "Snow Globe Agent",
        "generated_at": now.isoformat(),
        "next_deadline": upcoming[0] if upcoming else None,
        "deadlines": rows,
        "counts": {u: sum(1 for r in rows if r["urgency"] == u)
                   for u in ("overdue", "today", "urgent", "this-week", "later")},
        "focus": focus_of_the_day(rows, energy),
        "plan": day_plan(rows, energy),
        "content_idea": daily_idea(now.date()),
    }
    if include_connector:
        result["connector"] = github_via_connector()
    return result


def brief_text(b=None):
    b = b or brief()
    lines = ["❄️ Snow Globe Agent — daily brief", ""]
    focus = b.get("focus") or {}
    if focus:
        lines += [f"🎯 Focus of the day ({focus['mode']}, {focus['timebox_minutes']} min): {focus['title']}",
                  f"   Why: {focus['why']}",
                  f"   Next action: {focus['next_action']}",
                  f"   Done when: {focus['done_when']}", ""]
    plan = b.get("plan") or {}
    if plan:
        lines.append(f"🌦️ Deadline weather: {plan['weather']} (load {plan['load_score']}) — {plan['advice']}")
    nxt = b["next_deadline"]
    lines.append(f"Next deadline: {nxt['title']} in {nxt['days_left']} day(s) ({nxt['due']})"
                 if nxt else "Next deadline: none upcoming 🎉")
    for r in b["deadlines"]:
        lines.append(f"  [{r['urgency']:>9}] {r['title']} — {r['days_left']}d left")
    idea = b["content_idea"]
    lines += ["", f"Today's content idea ({idea.get('format', 'post')}, "
                  f"~{idea.get('effort_minutes', '?')} min): {idea['title']} — {idea['prompt']}"]
    conn = b.get("connector", {})
    status = conn.get("status", "unknown")
    if conn.get("recent_repos"):
        lines.append("GitHub (via Sprites connector): " + ", ".join(conn["recent_repos"]))
    elif conn.get("open_issues_sample") is not None:
        lines.append(f"GitHub (via Sprites connector) open issues in {conn['repo']}: "
                     + ("; ".join(conn["open_issues_sample"]) or "none"))
    elif status == "not-configured":
        lines.append("GitHub connector: not configured yet (offline mode). "
                     + conn.get("hint", ""))
    elif status == "error":
        lines.append(f"GitHub connector: {conn.get('error', 'error')} — {conn.get('hint', '')}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Snow Globe Agent daily brief")
    parser.add_argument("--json", action="store_true", help="print the brief as JSON")
    parser.add_argument("--energy", choices=["low", "medium", "high"], default=None,
                        help="size today's focus block to your energy")
    args = parser.parse_args(argv)
    b = brief(energy=args.energy)
    print(json.dumps(b, indent=2) if args.json else brief_text(b))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
