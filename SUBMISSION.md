# Fly.io Hack-mas — Submission Pack (English, ready to paste)

Fill the bracketed links on the day. Share on Reddit **or** LinkedIn
(not X), tag @flydotio. Submit deadline: before 2 Jan 2027 15:00 WIB
(target 1 Jan evening WIB). One entry per person.

## Submission description (1–2 sentences)

Snow Globe Agent: a deterministic personal agent on a Fly.io Sprite that
shakes your deadlines into a daily brief — one energy-sized focus for the
day, deadline weather, and a content idea — reading GitHub through a
Sprites connector, with no paid model API, no token in the Sprite, and
maximum ugly-sweater energy. 🧶

Links to submit: code https://github.com/adenragilnasrulloh/snow-globe-agent · demo/post https://snow-globe-agent-cattc.sprites.app

## Reddit post

Title: I built a snow-globe agent on a Fly.io Sprite that shakes my deadlines into one focus for the day

Body:
For Hack-mas I built **Snow Globe Agent**: a personal agent that lives
on a Fly.io Sprite and turns my deadline list into a daily brief. Every
morning it bands my deadlines (overdue / today / urgent / this-week),
picks **one focus for the day** sized to the energy I say I have
(25 guilt-free minutes on a low day, a 90-minute deep block on a good
one), gives me a "deadline weather" forecast, and deals one content
idea — all inside a gloriously tacky snow-globe dashboard you click to
shake. The shake reveals today's focus. 🫨 (Ugliest Sweater Award,
I'm coming for you.)

Two design choices I'm proud of:
• **No paid model API** — every answer is computed deterministically
  from my own data, so it costs nothing beyond the Sprite and the same
  day always gives the same brief.
• **GitHub via a Sprites connector** — the gateway attaches the
  credential, so no GitHub token ever enters the Sprite or the code.
  The dashboard shows connector status honestly (connected / error /
  offline) instead of crashing.

Demo: https://snow-globe-agent-cattc.sprites.app
Code: https://github.com/adenragilnasrulloh/snow-globe-agent

Built during Hack-mas on @flydotio Sprites. Shake responsibly. ❄️

## LinkedIn post

I built a snow-globe agent on a Fly.io Sprite for Hack-mas ❄️

Snow Globe Agent shakes my project deadlines into a daily brief: it
bands everything overdue / today / urgent / this-week, picks one focus
for the day sized to my energy, forecasts my "deadline weather", and
deals me one content idea — inside a dashboard with falling snow,
blinking lights, and clashing sweater stripes. You shake the globe to
reveal today's focus. 🫨

Two design choices I'm proud of:
• No paid model API — answers are computed deterministically from my
  own data, so running it costs nothing beyond the Sprite.
• GitHub access goes through a Sprites connector gateway, so no
  GitHub token ever enters the Sprite or the code.

Demo: https://snow-globe-agent-cattc.sprites.app
Code: https://github.com/adenragilnasrulloh/snow-globe-agent

Thanks @flydotio for the Hack-mas excuse to build something silly
and useful at the same time. 🧶

#HackMas #Flyio #BuildInPublic #AIagents

## Day-of checklist (30–31 Dec → 1 Jan)

- [x] Account created by Eaglee herself; card step skipped (no-card path).
- [x] One Sprite created; GitHub connector added (OAuth by Eaglee) and
      granted to the Sprite; `GITHUB_CONNECTOR_GATEWAY_URL` exported.
- [x] Code on the Sprite, `./run-on-sprite.sh` running; dashboard loads,
      globe shakes, `/api/brief` shows GitHub data, `/healthz` is 200.
- [x] Public repo pushed; demo video uploaded (unlisted is fine).
- [ ] Post shared on Reddit or LinkedIn with @flydotio tagged.
- [ ] Submitted before 2 Jan 2027 15:00 WIB; proof saved.
- [ ] After winners are announced (4–7 Jan): destroy the Sprite, check
      billing is $0.
