"""Optional local browser demo for Atlas CareerPilot.

This is deliberately separate from the examiner-required run.py CLI. It uses
the same answer_query() path and does not introduce a web framework dependency.
"""

import json
import csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agent import answer_query
from prompts import load_docs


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
    .chat-shell { display:grid; grid-template-columns:245px minmax(0,1fr); min-height:100vh; }
    .chat-side { padding:22px 16px; border-right:1px solid var(--line); background:#0b1525e8; }
    .chat-main { display:grid; grid-template-rows:auto 1fr auto; min-height:100vh; }
    .chat-header { padding:19px 28px; border-bottom:1px solid var(--line); background:#0d1727cc; }
    .chat-header strong { font-size:16px; } .chat-header small { display:block; color:var(--muted); margin-top:4px; }
    .chat-messages { overflow:auto; padding:34px clamp(18px,8vw,120px); }
    .welcome { max-width:650px; margin:8vh auto 0; text-align:center; } .welcome h1 { margin:18px 0 10px; font-size:clamp(29px,4vw,46px); } .welcome p { color:var(--muted); line-height:1.55; }
    .bubble-row { display:flex; gap:10px; max-width:800px; margin:0 auto 24px; } .bubble-row.user { flex-direction:row-reverse; } .avatar { display:grid; place-items:center; flex:0 0 30px; width:30px; height:30px; border-radius:10px; background:var(--mint); color:#062219; font-size:12px; font-weight:900; } .user .avatar { background:#294b73; color:white; }
    .bubble { max-width:calc(100% - 42px); padding:13px 16px; border:1px solid var(--line); border-radius:16px; background:#111d2e; } .user .bubble { background:#1a304c; border-color:#31557e; } .bubble-text { white-space:pre-wrap; line-height:1.6; } .bubble-meta { margin-top:12px; padding-top:10px; border-top:1px solid #2b3e57; color:var(--muted); font-size:11px; line-height:1.6; } .source { color:var(--mint); font-family:monospace; }
    .composer-wrap { padding:14px 28px 18px; border-top:1px solid var(--line); background:#0c1625ee; } .composer { display:flex; gap:9px; max-width:800px; margin:auto; padding:8px 9px 8px 14px; border:1px solid #3a5372; border-radius:15px; background:#0a1423; } .composer:focus-within { border-color:var(--blue); } .composer textarea { flex:1; min-height:27px; max-height:130px; resize:none; border:0; outline:0; background:transparent; color:var(--ink); } .send { width:37px; height:37px; border:0; border-radius:10px; background:var(--mint); color:#062219; font-weight:900; } .send:disabled { opacity:.5; } .hint { max-width:800px; margin:7px auto 0; color:#71839b; font-size:10px; }
    .quick { display:flex; flex-wrap:wrap; justify-content:center; gap:8px; margin-top:23px; } .quick button { padding:9px 12px; border:1px solid var(--line); border-radius:9px; background:#111e31; color:#c7d5e8; font-size:12px; }
    .typing { color:var(--muted); font-size:13px; } .typing i { display:inline-block; width:5px; height:5px; margin:0 2px; border-radius:50%; background:var(--mint); }
    details { margin-top:9px; color:var(--muted); font-size:11px; } pre { max-width:100%; overflow:auto; padding:8px; background:#09121f; white-space:pre-wrap; }
    @media (max-width:760px) { .chat-shell { display:block; } .chat-side { display:none; } .chat-main { min-height:100vh; } .chat-header { padding:16px; } .chat-messages { padding:25px 14px; } .composer-wrap { padding:12px 14px 16px; } }
    .product-shell { min-height:100vh; } .product-nav { display:flex; align-items:center; justify-content:space-between; padding:18px 5vw; border-bottom:1px solid var(--line); background:#0b1423dd; } .product-nav nav { display:flex; gap:6px; } .product-nav nav button { padding:9px 13px; border:0; border-radius:8px; color:var(--muted); background:transparent; font-size:12px; font-weight:700; } .product-nav nav button.active,.product-nav nav button:hover { color:var(--ink); background:#182940; }
    .page { display:none; width:min(1050px,90vw); margin:0 auto; padding:62px 0 100px; } .page.active { display:block; } .page-kicker { color:var(--mint); text-transform:uppercase; letter-spacing:.15em; font-size:10px; font-weight:800; } .page h1 { margin:13px 0; font-size:clamp(38px,6vw,68px); } .page-lead { max-width:600px; color:var(--muted); line-height:1.6; }
    .overview-grid { display:grid; grid-template-columns:1.4fr .8fr; gap:16px; margin-top:38px; } .overview-card,.doc-card,.tool-card { padding:22px; border:1px solid var(--line); border-radius:16px; background:#101c2dcc; } .overview-card h2 { margin:0 0 9px; font-size:19px; } .overview-card p { color:var(--muted); line-height:1.6; font-size:13px; } .metric-row { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-top:19px; } .metric { padding:14px; border-radius:11px; background:#17263b; } .metric b { display:block; font-size:24px; } .metric span { color:var(--muted); font-size:11px; }
    .library-grid,.tools-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:12px; margin-top:30px; } .doc-card,.tool-card { display:flex; gap:13px; align-items:flex-start; } .doc-icon,.tool-icon { display:grid; place-items:center; flex:0 0 35px; width:35px; height:35px; border-radius:10px; color:var(--mint); background:#19324b; font-size:15px; } .doc-card strong,.tool-card strong { display:block; font-size:13px; } .doc-card small,.tool-card p { display:block; margin-top:6px; color:var(--muted); font-size:11px; line-height:1.5; }
    .chat-fab { position:fixed; right:28px; bottom:28px; display:flex; align-items:center; gap:9px; padding:12px 16px; border:0; border-radius:30px; color:#062219; background:var(--mint); box-shadow:0 12px 35px #0007; font-weight:850; } .chat-fab .mini-mark { display:grid; place-items:center; width:22px; height:22px; border-radius:7px; background:#062219; color:var(--mint); font-size:11px; }
    .chat-panel { position:fixed; right:28px; bottom:83px; z-index:3; display:none; flex-direction:column; width:min(410px,calc(100vw - 30px)); height:min(650px,calc(100vh - 110px)); overflow:hidden; border:1px solid #3a5372; border-radius:18px; background:#0d1727; box-shadow:0 25px 80px #000b; } .chat-panel.open { display:flex; } .chat-panel .chat-header { display:flex; justify-content:space-between; align-items:center; padding:15px 17px; } .close-chat { border:0; color:var(--muted); background:transparent; font-size:20px; } .chat-panel .chat-messages { padding:18px 15px; } .chat-panel .composer-wrap { padding:10px 12px 13px; } .chat-panel .hint { display:none; }
    @media(max-width:700px) { .product-nav { padding:15px; } .product-nav nav button { padding:8px; } .product-nav .school { display:none; } .page { width:calc(100% - 30px); padding-top:40px; } .overview-grid,.library-grid,.tools-grid { grid-template-columns:1fr; } .metric-row { gap:6px; } .chat-fab { right:16px; bottom:16px; } .chat-panel { right:15px; bottom:72px; } }
  </style>
</head>
<body>
<div class="product-shell"><header class="product-nav"><div class="brand"><div class="mark">A</div> CareerPilot <span class="school">Atlas SkillTech University</span></div><nav><button class="active" data-page="overview">Overview</button><button data-page="policies">Policy library</button><button data-page="tools">Tools</button><button data-page="evaluation">Evaluation</button></nav><button class="chat-fab" id="open-chat"><span class="mini-mark">✦</span> Ask CareerPilot</button></header>
<section class="page active" id="overview"><div class="page-kicker">Placement intelligence workspace</div><h1>Clarity for every career decision.</h1><p class="page-lead">CareerPilot connects university policy with live placement-cell information, so students can understand the rule, check the evidence, and take the next step with confidence.</p><div class="overview-grid"><div class="overview-card"><h2>One assistant. Every placement question.</h2><p>Ask in plain language about eligibility, company drives, applications, offers, internships, support, and more. The assistant knows when to search policy, when to call a live tool, and when to abstain.</p><div class="metric-row"><div class="metric"><b>14</b><span>policy documents</span></div><div class="metric"><b>7</b><span>live tools</span></div><div class="metric"><b>17</b><span>automated tests</span></div></div></div><div class="overview-card"><h2>Built for trustworthy answers</h2><p>Every response exposes its evidence source. Actions are guarded in code, IDs are never fabricated, and unsupported questions receive a safe response.</p><button class="send" id="overview-chat">Start a conversation</button></div></div></section>
<section class="page" id="policies"><div class="page-kicker">Reference workspace</div><h1>Policy library</h1><p class="page-lead">The documents the assistant is grounded in. These are reference sources, not hidden system knowledge.</p><div class="library-grid" id="docs"><div class="doc-card">Loading policy documents…</div></div></section>
<section class="page" id="tools"><div class="page-kicker">Placement-cell connectivity</div><h1>Live tools</h1><p class="page-lead">Backend capabilities CareerPilot can call when a question needs current student, drive, application, or support information.</p><div class="tools-grid"><div class="tool-card"><div class="tool-icon">✓</div><div><strong>check_eligibility</strong><p>Checks a student's current placement eligibility.</p></div></div><div class="tool-card"><div class="tool-icon">◌</div><div><strong>check_drive_status</strong><p>Returns company drive status and timing.</p></div></div><div class="tool-card"><div class="tool-icon">≡</div><div><strong>check_application_status</strong><p>Looks up an application for a student and company.</p></div></div><div class="tool-card"><div class="tool-icon">＋</div><div><strong>register_for_drive</strong><p>Registers only after required arguments and guards pass.</p></div></div><div class="tool-card"><div class="tool-icon">−</div><div><strong>withdraw_from_drive</strong><p>Processes a supported withdrawal request.</p></div></div><div class="tool-card"><div class="tool-icon">!</div><div><strong>raise_ticket / get_ticket_status</strong><p>Creates and checks placement-cell support tickets.</p></div></div></div></section>
<section class="page" id="evaluation"><div class="page-kicker">Quality and safety</div><h1>Evaluation</h1><p class="page-lead">The system is measured on more than whether it produces fluent text.</p><div class="overview-grid"><div class="overview-card"><h2>What we measure</h2><p>Answer correctness, exact source match, tool-selection accuracy, argument accuracy, groundedness, trick-query abstention, ambiguity handling, unsafe-action rate, latency, consistency, and JSON validity.</p></div><div class="overview-card"><h2>How to run it</h2><p>Use the practice regression set from the project folder:</p><pre>python3 eval.py</pre><p>Offline safety and contract tests:</p><pre>python3 -m unittest discover -s tests -q</pre></div></div></section>
</div>
<div class="chat-panel" id="chat-panel"><header class="chat-header"><div><strong>CareerPilot</strong><small>Grounded placement assistant</small></div><button class="close-chat" id="close-chat">×</button></header><main class="chat-messages" id="messages"><div class="welcome" id="welcome"><div class="mark" style="margin:auto">✦</div><h1>How can I help?</h1><p>Ask about policies, eligibility, drives, applications, or support.</p><div class="quick"><button data-question="What are the basic eligibility rules to sit for placements?">Placement eligibility</button><button data-question="What is the status of the NimbusSoft drive?">Drive status</button><button data-question="Am I eligible for placements? My ID is P3003.">Check eligibility</button></div></div></main><div class="composer-wrap"><div class="composer"><textarea id="query" rows="1" placeholder="Message CareerPilot..."></textarea><button class="send" id="send" aria-label="Send">↑</button></div><div class="hint">Enter to send · Shift + Enter for a new line</div></div></div>
<script>
const panel=document.querySelector('#chat-panel'), messages=document.querySelector('#messages'), query=document.querySelector('#query'), send=document.querySelector('#send');
function addMessage(kind,text,data=null){const row=document.createElement('div');row.className='bubble-row '+kind;const avatar=document.createElement('div');avatar.className='avatar';avatar.textContent=kind==='user'?'You':'A';const bubble=document.createElement('div');bubble.className='bubble';const content=document.createElement('div');content.className='bubble-text';content.textContent=text;bubble.appendChild(content);if(data){const meta=document.createElement('div');meta.className='bubble-meta';meta.innerHTML='Evidence source: <span class="source"></span><br><span class="reason"></span>';meta.querySelector('.source').textContent=data.source||'none';meta.querySelector('.reason').textContent=data.confidence_or_reasoning||'';const details=document.createElement('details');details.innerHTML='<summary>View structured output</summary><pre></pre>';details.querySelector('pre').textContent=JSON.stringify(data,null,2);meta.appendChild(details);bubble.appendChild(meta);}row.append(avatar,bubble);messages.appendChild(row);messages.scrollTop=messages.scrollHeight;}
function typing(){const row=document.createElement('div');row.id='typing';row.className='bubble-row';row.innerHTML='<div class="avatar">A</div><div class="bubble"><div class="typing">Checking evidence …</div></div>';messages.appendChild(row);messages.scrollTop=messages.scrollHeight;}
async function ask(){const text=query.value.trim();if(!text)return;document.querySelector('#welcome')?.remove();addMessage('user',text);query.value='';query.style.height='auto';send.disabled=true;typing();try{const response=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query:text})});const data=await response.json();if(!response.ok)throw new Error(data.error||'Request failed');document.querySelector('#typing')?.remove();addMessage('assistant',data.answer,data);}catch(error){document.querySelector('#typing')?.remove();addMessage('assistant','I could not connect to CareerPilot. Please check the local server and try again.',{source:'none',confidence_or_reasoning:error.message});}finally{send.disabled=false;query.focus();}}
document.querySelector('#open-chat').onclick=()=>panel.classList.add('open');document.querySelector('#overview-chat').onclick=()=>panel.classList.add('open');document.querySelector('#close-chat').onclick=()=>panel.classList.remove('open');send.onclick=ask;query.addEventListener('keydown',(e)=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();ask();}});query.addEventListener('input',()=>{query.style.height='auto';query.style.height=Math.min(query.scrollHeight,130)+'px';});document.querySelectorAll('[data-question]').forEach((item)=>item.onclick=()=>{panel.classList.add('open');query.value=item.dataset.question;query.focus();});
document.querySelectorAll('[data-page]').forEach((button)=>button.onclick=()=>{document.querySelectorAll('[data-page]').forEach((b)=>b.classList.remove('active'));button.classList.add('active');document.querySelectorAll('.page').forEach((page)=>page.classList.toggle('active',page.id===button.dataset.page));});
fetch('/api/docs').then((r)=>r.json()).then((docs)=>{document.querySelector('#docs').innerHTML=docs.map((name)=><div class="doc-card"><div class="doc-icon">▤</div><div><strong>${name.replace('.txt','').replaceAll('_',' ')}</strong><small>${name}</small></div></div>).join('');}).catch(()=>{document.querySelector('#docs').textContent='Policy library unavailable.';});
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
            ui_path = Path(__file__).resolve().parent / "ui.html"
            page = ui_path.read_text(encoding="utf-8") if ui_path.exists() else HTML
            self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/api/docs":
            docs = sorted(load_docs(Path(__file__).resolve().parent))
            self._send(200, json.dumps(docs).encode("utf-8"), "application/json")
        elif self.path == "/api/questions":
            qna_path = Path(__file__).resolve().parent / "qna.csv"
            questions = []
            if qna_path.exists():
                with qna_path.open(encoding="utf-8", newline="") as handle:
                    questions = [row.get("query", "") for row in csv.DictReader(handle) if row.get("query")]
            self._send(200, json.dumps(questions, ensure_ascii=False).encode("utf-8"), "application/json")
        else:
            self._send(404, b"Not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/ask":
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size > 10000:
                raise ValueError("query payload is too large")
            body = json.loads(self.rfile.read(size))
            query = str(body.get("query", "")).strip()
            if not query:
                raise ValueError("query is required")
            if len(query) > 4000:
                raise ValueError("query is too long")
            answer = answer_query(query, root=Path(__file__).resolve().parent)
            self._send(200, json.dumps(answer, ensure_ascii=False).encode("utf-8"), "application/json")
        except json.JSONDecodeError:
            self._send(400, b'{"error":"invalid JSON body"}', "application/json")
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
