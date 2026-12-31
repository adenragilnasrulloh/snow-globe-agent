# ❄️ Snow Globe Agent 🎄

A personal agent that lives on a **Fly.io Sprite**, built for **Hack-mas 2026**.
It shakes your project deadlines into a daily brief, picks **one focus for
the day** sized to your energy, and deals you one content idea per day —
inside a gloriously tacky snow-globe dashboard (Ugliest Sweater Award,
we're coming for you 🧶).

**No paid model API.** Every answer is computed deterministically from your own
deadline list, so the agent costs nothing to run beyond the Sprite itself.
Same day in, same brief out — no tokens were harmed.

## What it does

- **🎯 Focus of the day** — the agent picks the single most valuable thing to
  do today (overdue pain first, then today / urgent / this-week), explains
  *why*, and turns it into a concrete next action with a "done when" line.
  Tell it your energy (`--energy low|medium|high`, or `SNOW_GLOBE_ENERGY`)
  and the focus block shrinks to 25 guilt-free minutes or stretches to a
  90-minute deep block.
- **🌦️ Deadline weather** — a load score over the whole garland
  (stormy / breezy / clear / glassy calm) with advice and a suggested
  shape for the day: focus block, content idea, shake-and-log.
- **📅 Deadline garland** — reads `data/deadlines.json`, sorts by due date,
  and bands each item `overdue / today / urgent / this-week / later`.
  Malformed rows are skipped, never fatal: one typo won't kill your agent.
- **🎁 One content idea a day** — 16 ideas with format + effort estimate,
  picked deterministically from the date, so "what should I post?" is
  never a decision you make before coffee.
- **🔌 GitHub via a Sprites connector** — when `GITHUB_CONNECTOR_GATEWAY_URL`
  is set on the Sprite, the agent lists your recent repos (or open issues for
  `GITHUB_REPO=owner/name`) by calling the connector gateway. The gateway
  attaches the credential; **no GitHub token ever enters the Sprite or this
  code**. The dashboard and brief always surface connector status
  (connected / error with a hint / not configured), and offline it degrades
  gracefully instead of crashing.
- **🫨 Snow-globe dashboard** — falling snow, blinking lights, clashing
  sweater stripes, urgency chips, and a globe you click (or keyboard-shake)
  to reveal today's focus and content idea with a snow burst. Mobile-friendly.
  `GET /`, `GET /api/brief`, `GET /healthz`.

## Run it locally

```bash
python3 agent.py                 # print today's brief
python3 agent.py --energy low    # 25-minute guilt-free focus block
python3 agent.py --json          # machine-readable brief
python3 app.py                   # dashboard on http://localhost:8080
python3 -m pytest tests/         # 12 tests; pytest optional, see below
```

No pytest? The tests are plain functions:

```bash
python3 -c "import tests.test_agent as t; [f() for k,f in vars(t).items() if k.startswith('test_')]; print('ok')"
```

Python 3.10+ standard library only — zero dependencies to install.

## Run it on a Sprite

1. Create a Sprite and copy/clone this repo onto it.
2. In the Fly.io dashboard, add the **GitHub connector** (OAuth) and grant
   this Sprite access (new connectors deny every Sprite by default).
3. Inside the Sprite, discover the connector and grab its gateway URL:

   ```bash
   sprite-env connectors find github   # -> connector.gateway_base_url
   export GITHUB_CONNECTOR_GATEWAY_URL="http://sprite.internal/v1/gateway/github/<connection_id>"
   ./run-on-sprite.sh
   ```

   (Sprites 1 uses `https://api.sprites.dev/v1/gateway/...` instead; the rest
   of the path is identical. Don't add an `Authorization` header.)
4. Open the Sprite service URL, shake the globe, screenshot it for the demo.

A `Dockerfile` + `fly.toml` are included as a fallback if you ever want the
same dashboard on a Fly Machine (smallest size, auto-stop when idle).

## Customize

Edit `data/deadlines.json` — each entry is
`{"title": "...", "due": "2027-01-02T07:59:00Z", "kind": "hackathon", "note": "..."}`.
`kind` picks a playbook (`hackathon`, `content`, `review`, `task`) that shapes
the focus recommendation. That's the whole config. The agent does the rest,
deterministically, forever, for free. 🎁

## Demo

`demo/snow-globe-agent-demo.mp4` — a 36-second vertical tour (dashboard,
shake reveal, brief, connector). Storyboard + render brief in `demo/`.
