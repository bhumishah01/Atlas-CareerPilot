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
  <title>Atlas CareerPilot</title>
  <style>
    :root { color-scheme: dark; --bg:#0b1220; --panel:#111c2e; --muted:#9fb0c7; --accent:#63d6b2; }
    * { box-sizing:border-box; }
    body { margin:0; min-height:100vh; font-family:Inter,system-ui,sans-serif; background:linear-gradient(135deg,#0b1220,#16253c); color:#edf5ff; }
    main { width:min(900px,92vw); margin:0 auto; padding:56px 0; }
    .eyebrow { color:var(--accent); letter-spacing:.12em; text-transform:uppercase; font-size:12px; font-weight:700; }
    h1 { font-size:clamp(32px,6vw,58px); line-height:1; margin:14px 0; }
    .subtitle { color:var(--muted); font-size:17px; margin-bottom:30px; }
    .card { background:rgba(17,28,46,.9); border:1px solid #28405d; border-radius:20px; padding:24px; box-shadow:0 20px 60px #0004; }
    textarea { width:100%; min-height:120px; resize:vertical; border:1px solid #38516d; border-radius:12px; background:#0c1728; color:#fff; padding:16px; font:inherit; }
    button { margin-top:14px; border:0; border-radius:10px; padding:12px 20px; background:var(--accent); color:#06221a; font-weight:800; cursor:pointer; }
    button:disabled { opacity:.5; cursor:wait; }
    #status { color:var(--muted); margin:18px 0 0; min-height:22px; }
    #result { margin-top:18px; display:none; }
    .answer { white-space:pre-wrap; line-height:1.6; font-size:17px; }
    .meta { margin-top:18px; padding-top:14px; border-top:1px solid #28405d; color:var(--muted); font-size:14px; }
    code { color:var(--accent); }
  </style>
</head>
<body>
<main>
  <div class="eyebrow">Atlas CareerPilot</div>
  <h1>Placement Cell Assistant</h1>
  <p class="subtitle">Policy-grounded answers with guarded backend actions.</p>
  <section class="card">
    <textarea id="query" placeholder="Ask about placement policies, drive status, eligibility, applications, or support..."></textarea>
    <button id="ask">Ask CareerPilot</button>
    <div id="status"></div>
    <div id="result" class="card">
      <div id="answer" class="answer"></div>
      <div class="meta">Source: <code id="source"></code><br><span id="reasoning"></span></div>
    </div>
  </section>
</main>
<script>
const button = document.querySelector('#ask');
const query = document.querySelector('#query');
const status = document.querySelector('#status');
const result = document.querySelector('#result');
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
