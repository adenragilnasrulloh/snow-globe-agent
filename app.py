#!/usr/bin/env python3
"""Snow Globe Agent dashboard — stdlib-only HTTP server.

Deliberately gloriously tacky (Ugliest Sweater energy): clashing sweater
stripes, blinking lights, falling snow, and a snow globe you can shake.
Shaking reveals today's focus + content idea. Endpoints: / (dashboard),
/api/brief (JSON), /healthz.
"""
import html
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from agent import brief, brief_text

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>❄️ Snow Globe Agent 🎄</title>
<style>
 *{box-sizing:border-box}
 body{margin:0;font-family:Comic Sans MS,'Comic Sans',cursive,sans-serif;color:#123;
  background:repeating-linear-gradient(45deg,#b3001b 0 40px,#0a6c03 40px 80px,#f6c453 80px 120px)}
 .wrap{max-width:780px;margin:18px auto;padding:20px;background:rgba(255,255,255,.94);
  border:8px dashed #b3001b;border-radius:28px;box-shadow:0 0 40px #0008}
 h1{text-align:center;color:#b3001b;text-shadow:2px 2px #f6c453;margin:.2em 0}
 .tagline{text-align:center;margin:.2em 0 1em}
 .globe{width:min(250px,72vw);aspect-ratio:1;margin:10px auto;border-radius:50%;position:relative;overflow:hidden;
  background:radial-gradient(circle at 35% 30%,#fff,#bfe6ff 55%,#5aa7d6);border:6px solid #8b5a2b;
  cursor:pointer}
 .globe:focus-visible{outline:4px solid #f6c453;outline-offset:3px}
 .globe.shaken{animation:shake .6s}
 @keyframes shake{0%,100%{transform:rotate(0)}20%{transform:rotate(7deg)}45%{transform:rotate(-6deg)}70%{transform:rotate(4deg)}}
 .scene{position:absolute;bottom:12%;width:100%;text-align:center;font-size:clamp(34px,9vw,48px)}
 .base{width:min(210px,60vw);margin:-14px auto 6px;background:#8b5a2b;color:#ffe9a8;text-align:center;
  padding:8px;border-radius:0 0 18px 18px;font-weight:bold}
 .flake{position:absolute;color:#fff;animation:fall linear infinite;pointer-events:none}
 .globe.burst .flake{animation-duration:.9s !important}
 @keyframes fall{to{transform:translateY(280px)}}
 .lights{text-align:center;font-size:22px;letter-spacing:6px}
 .lights span{animation:blink 1s infinite alternate}
 .lights span:nth-child(2n){animation-delay:.5s}
 @keyframes blink{from{opacity:.25}to{opacity:1}}
 .chips{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:12px 0}
 .chip{border:2px solid #0a6c03;border-radius:999px;padding:3px 12px;background:#eaffea;font-weight:bold}
 .chip.hot{border-color:#b3001b;background:#ffe3e3}
 .card{background:#fff7d6;border:3px dotted #b3001b;border-radius:16px;padding:14px;margin:14px 0}
 .card h2{margin:.1em 0 .4em}
 .reveal{filter:blur(7px);opacity:.55;transition:filter .5s,opacity .5s;user-select:none}
 .reveal.shown{filter:none;opacity:1;user-select:auto}
 .shake-btn{display:block;margin:10px auto;background:#b3001b;color:#ffe9a8;border:3px dashed #f6c453;
  border-radius:999px;padding:10px 26px;font:inherit;font-weight:bold;cursor:pointer}
 .shake-btn:hover{background:#0a6c03}
 .tablewrap{overflow-x:auto}
 table{width:100%;border-collapse:collapse;min-width:420px}
 td,th{padding:7px;border-bottom:2px dotted #0a6c03;text-align:left}
 .overdue{color:#b3001b;font-weight:bold}.today,.urgent{color:#d35400;font-weight:bold}
 .badge{display:inline-block;border-radius:999px;padding:2px 12px;font-weight:bold;color:#fff}
 .badge.ok{background:#0a6c03}.badge.err{background:#b3001b}.badge.off{background:#666}
 pre{white-space:pre-wrap;word-break:break-word;background:#123;color:#bfe6ff;padding:12px;border-radius:12px}
 .foot{text-align:center}
 @media (max-width:560px){.wrap{margin:8px;padding:14px;border-width:5px}h1{font-size:1.5em}}
</style></head><body><div class="wrap">
<div class="lights"><span>🔴</span><span>🟢</span><span>🟡</span><span>🔵</span><span>🔴</span><span>🟢</span><span>🟡</span><span>🔵</span></div>
<h1>❄️ Snow Globe Agent 🎄</h1>
<p class="tagline">Your deadlines, shaken daily. No paid model API — pure deterministic cheer.<br>
<i>Shake the globe to reveal today's focus.</i></p>
<div class="globe" id="globe" title="Shake me!" role="button" tabindex="0"
 aria-label="Shake the snow globe to reveal today's focus">{flakes}
<div class="scene">🏠🎄⛄</div></div>
<div class="base">EST. HACK-MAS 2026</div>
<button class="shake-btn" id="shakeBtn" type="button">🫨 Shake the globe</button>
<div class="chips">{chips}</div>
<div class="card"><h2>🎯 Focus of the day</h2>
<div class="reveal" id="reveal">
<p><b>{focus_title}</b> — {focus_mode} mode, {focus_minutes} minutes ({focus_energy} energy)</p>
<p><i>Why:</i> {focus_why}</p>
<p><i>Next action:</i> {focus_action}</p>
<p><i>Done when:</i> {focus_done}</p>
<h2>🎁 Today's content idea</h2>
<p><b>{idea_title}</b> ({idea_format}, ~{idea_effort} min) — {idea_prompt}</p>
</div></div>
<div class="card"><h2>🔌 GitHub connector</h2>
<p><span class="badge {conn_class}">{conn_status}</span> {conn_detail}</p></div>
<h2>📅 Deadline garland</h2>
<div class="tablewrap"><table><tr><th>Deadline</th><th>Due</th><th>Days left</th><th>Urgency</th></tr>{rows}</table></div>
<h2>🧶 Daily brief</h2><pre>{brief}</pre>
<p class="foot">Runs on a Fly.io Sprite · GitHub via Sprites connector · <a href="/api/brief">/api/brief</a></p>
</div>
<script>
const reveal=document.getElementById('reveal'),globe=document.getElementById('globe');
function shake(){globe.classList.remove('shaken','burst');void globe.offsetWidth;
 globe.classList.add('shaken','burst');reveal.classList.add('shown');
 setTimeout(()=>globe.classList.remove('burst'),1000);}
globe.addEventListener('click',shake);
document.getElementById('shakeBtn').addEventListener('click',shake);
globe.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();shake();}});
</script></body></html>"""


def _connector_view(conn):
    status = conn.get("status", "unknown")
    if status == "ok":
        detail = ""
        if conn.get("recent_repos"):
            detail = "Recent repos: " + ", ".join(conn["recent_repos"])
        elif conn.get("open_issues_sample") is not None:
            detail = f"Open issues in {conn.get('repo', '')}: " + (
                "; ".join(conn["open_issues_sample"]) or "none")
        return "connected ✓", "ok", detail or "Gateway answered."
    if status == "error":
        return "error", "err", f"{conn.get('error', '')} — {conn.get('hint', '')}"
    return "not configured (offline mode)", "off", conn.get("hint", "")


def render(b=None):
    b = b or brief()
    flakes = "".join(
        f'<span class="flake" style="left:{(i * 37) % 92}%;top:-20px;'
        f'animation-duration:{3 + (i % 5)}s;animation-delay:{(i % 7) * 0.4}s">❄</span>'
        for i in range(34))
    chips = "".join(
        f'<span class="chip{" hot" if name in ("overdue", "today", "urgent") and count else ""}">'
        f'{name}: {count}</span>'
        for name, count in b["counts"].items())
    rows = "".join(
        f'<tr><td>{html.escape(r["title"])}</td><td>{html.escape(r["due"][:10])}</td>'
        f'<td>{r["days_left"]}</td><td class="{r["urgency"]}">{r["urgency"]}</td></tr>'
        for r in b["deadlines"]) or '<tr><td colspan="4">No deadlines — go build something 🎉</td></tr>'
    focus, idea = b["focus"], b["content_idea"]
    conn_status, conn_class, conn_detail = _connector_view(b.get("connector", {}))
    page = PAGE
    for key, value in {
        "{flakes}": flakes, "{chips}": chips, "{rows}": rows,
        "{focus_title}": html.escape(focus["title"]),
        "{focus_mode}": html.escape(focus["mode"]),
        "{focus_minutes}": str(focus["timebox_minutes"]),
        "{focus_energy}": html.escape(focus["energy"]),
        "{focus_why}": html.escape(focus["why"]),
        "{focus_action}": html.escape(focus["next_action"]),
        "{focus_done}": html.escape(focus["done_when"]),
        "{idea_title}": html.escape(idea["title"]),
        "{idea_format}": html.escape(idea.get("format", "post")),
        "{idea_effort}": str(idea.get("effort_minutes", "?")),
        "{idea_prompt}": html.escape(idea["prompt"]),
        "{conn_status}": html.escape(conn_status),
        "{conn_class}": conn_class,
        "{conn_detail}": html.escape(conn_detail),
        "{brief}": html.escape(brief_text(b)),
    }.items():
        page = page.replace(key, value)
    return page


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/healthz":
            body, ctype = b"ok", "text/plain"
        elif path == "/api/brief":
            body, ctype = json.dumps(brief(), indent=2).encode(), "application/json"
        elif path in ("/", "/index.html"):
            body, ctype = render().encode(), "text/html; charset=utf-8"
        else:
            body = json.dumps({"error": "not found", "paths": ["/", "/api/brief", "/healthz"]}).encode()
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Snow Globe Agent listening on :{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
