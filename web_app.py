"""Optional local browser demo for Atlas CareerPilot.

This is deliberately separate from the examiner-required run.py CLI. It uses
the same answer_query() path and does not introduce a web framework dependency.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agent import answer_query


HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CareerPilot — Atlas SkillTech</title>
  <style>
    :root { color-scheme:dark; --ink:#f5f7fb; --muted:#91a0b7; --line:#24334a; --mint:#8af0c5; --blue:#8ab9ff; }
    * { box-sizing:border-box; } body { margin:0; min-height:100vh; font-family:Inter,ui-sans-serif,system-ui,sans-serif; color:var(--ink); background:#09111f; }
    body:before { content:""; position:fixed; inset:0; pointer-events:none; background:radial-gradient(circle at 75% 8%,#193d5a66,transparent 34%),radial-gradient(circle at 10% 90%,#19345a55,transparent 30%); }
    .shell { position:relative; display:grid; grid-template-columns:244px 1fr; min-height:100vh; max-width:1440px; margin:auto; }
    aside { padding:28px 20px; border-right:1px solid var(--line); background:#0b1525cc; }
    .brand { display:flex; align-items:center; gap:11px; font-weight:800; font-size:17px; } .mark { display:grid; place-items:center; width:34px; height:34px; border-radius:11px; color:#08221b; background:linear-gradient(135deg,var(--mint),#68a9ff); font-weight:900; }
    .school { margin:8px 0 42px 45px; color:var(--muted); font-size:11px; } nav { display:grid; gap:8px; } nav a { color:var(--muted); text-decoration:none; padding:11px 12px; border-radius:10px; font-size:13px; } nav a.active,nav a:hover { color:var(--ink); background:#1a2b42; }
    .side-note { margin-top:50px; padding:15px; border:1px solid var(--line); border-radius:14px; color:var(--muted); font-size:12px; line-height:1.5; } .online { color:var(--mint); font-size:12px; font-weight:700; }
    main { padding:34px clamp(22px,5vw,72px) 54px; max-width:1050px; width:100%; } .top { display:flex; justify-content:space-between; align-items:center; gap:20px; margin-bottom:62px; } .kicker { color:var(--mint); text-transform:uppercase; letter-spacing:.16em; font-size:11px; font-weight:800; } .top-right { color:var(--muted); font-size:12px; }
    h1 { max-width:700px; margin:0; font-size:clamp(38px,6vw,72px); letter-spacing:-.065em; line-height:.96; } .intro { max-width:620px; margin:21px 0 30px; color:var(--muted); font-size:16px; line-height:1.55; }
    .stats { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-bottom:28px; } .stat { padding:16px; border:1px solid var(--line); border-radius:14px; background:#101b2ccc; } .stat b { display:block; font-size:23px; margin-bottom:4px; } .stat span { color:var(--muted); font-size:12px; }
    .workspace { display:grid; grid-template-columns:1fr 230px; gap:14px; align-items:start; } .card { padding:22px; border:1px solid var(--line); border-radius:18px; background:linear-gradient(145deg,#132238,#0f1929); box-shadow:0 20px 50px #0003; }
    .label { display:flex; justify-content:space-between; align-items:center; margin-bottom:13px; font-size:13px; font-weight:750; } .label small { color:var(--muted); font-weight:500; } textarea { display:block; width:100%; min-height:112px; resize:vertical; border:1px solid #324762; border-radius:12px; outline:none; background:#0a1423; color:var(--ink); padding:15px; font:inherit; line-height:1.5; } textarea:focus { border-color:var(--blue); box-shadow:0 0 0 3px #8ab9ff20; }
    .actions { display:flex; justify-content:space-between; align-items:center; gap:12px; margin-top:14px; } button { border:0; border-radius:10px; padding:11px 17px; background:var(--mint); color:#06241b; font-weight:850; cursor:pointer; } button:disabled { opacity:.5; cursor:wait; } #status { min-height:20px; color:var(--muted); font-size:12px; }
    .quick { display:grid; gap:9px; } .quick h3 { margin:0 0 3px; font-size:13px; } .quick button { text-align:left; background:#14243a; color:#c9d7e9; border:1px solid var(--line); font-size:12px; font-weight:600; } .quick button:hover { border-color:#56789e; }
    #result { display:none; margin-top:14px; } .answer { white-space:pre-wrap; line-height:1.65; font-size:16px; } .meta { margin-top:17px; padding-top:14px; border-top:1px solid var(--line); color:var(--muted); font-size:12px; line-height:1.6; } code { color:var(--mint); }
    @media (max-width:760px) { .shell { display:block; } aside { border-right:0; border-bottom:1px solid var(--line); padding:18px; } .school,nav,.side-note { display:none; } main { padding:30px 18px; } .top { margin-bottom:42px; } .workspace { grid-template-columns:1fr; } }
  </style>
</head>
<body>
<div class="shell"><aside><div class="brand"><div class="mark">A</div> CareerPilot</div><div class="school">ATLAS SKILLTECH UNIVERSITY</div><nav><a class="active" href="#ask">Ask Assistant</a><a href="#policies">Policy Library <span>14</span></a><a href="#tools">Live Tools <span>7</span></a></nav><div class="side-note"><div class="online">● System ready</div><br>Grounded in university policies and connected to guarded placement-cell tools.</div></aside><main><div class="top"><div class="kicker">Student support workspace</div><div class="top-right">Local demo · v2.0</div></div><h1>Make your next career move with clarity.</h1><p class="intro">Ask about placement policies, eligibility, company drives, applications, or support. CareerPilot checks evidence before it answers.</p><div class="stats"><div class="stat"><b>14</b><span>Policy documents</span></div><div class="stat"><b>7</b><span>Connected tools</span></div><div class="stat"><b>100%</b><span>Grounded responses</span></div></div><div class="workspace" id="ask"><section class="card"><div class="label">Ask CareerPilot <small>Natural language is fine</small></div><textarea id="query" placeholder="e.g. What is the status of the NimbusSoft drive?"></textarea><div class="actions"><div id="status">Ready when you are.</div><button id="ask">Ask CareerPilot</button></div><div id="result" class="card"><div id="answer" class="answer"></div><div class="meta">Evidence source: <code id="source"></code><br><span id="reasoning"></span></div></div></section><section class="card quick"><h3>Try a question</h3><button data-question="What are the basic eligibility rules to sit for placements?">Placement eligibility</button><button data-question="What is the status of the NimbusSoft drive?">Drive status</button><button data-question="Am I eligible for placements? My ID is P3003.">Check eligibility</button><button data-question="Can I register?">Ask for clarification</button></section></div></main></div>
<script>
const button = document.querySelector('#ask');
const query = document.querySelector('#query');
const status = document.querySelector('#status');
const result = document.querySelector('#result');
document.querySelectorAll('[data-question]').forEach((item) => {
  item.onclick = () => { query.value = item.dataset.question; query.focus(); };
});
button.onclick = async () => {
  const text = query.value.trim();
  if (!text) { status.textContent = 'Enter a question first.'; return; }
  button.disabled = true; result.style.display = 'none'; status.textContent = 'CareerPilot is checking policies and tools...';
  try {
    const response = await fetch('/api/ask', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({query:text})});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Request failed');
    document.querySelector('#answer').textContent = data.answer;
    document.querySelector('#source').textContent = data.source;
    document.querySelector('#reasoning').textContent = data.confidence_or_reasoning;
    result.style.display = 'block'; status.textContent = 'Completed.';
  } catch (error) { status.textContent = 'Error: ' + error.message; }
  finally { button.disabled = false; }
};
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/":
            self._send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/ask":
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(size))
            query = str(body.get("query", "")).strip()
            if not query:
                raise ValueError("query is required")
            answer = answer_query(query, root=Path(__file__).resolve().parent)
            self._send(200, json.dumps(answer, ensure_ascii=False).encode("utf-8"), "application/json")
        except Exception as exc:
            self._send(400, json.dumps({"error": str(exc)}).encode("utf-8"), "application/json")

    def log_message(self, format: str, *args) -> None:
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    print("Atlas CareerPilot demo: http://127.0.0.1:8000")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
