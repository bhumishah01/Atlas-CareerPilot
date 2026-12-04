"""Build a self-contained, offline replay page for the Atlas assistant.

Standard library only. The generated HTML embeds every input as JSON and never
fetches data or calls the live assistant.
"""

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def read_json(path: Path, required: bool = False):
    if not path.exists():
        if required:
            raise SystemExit(f"required file not found: {path}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        if required:
            raise SystemExit(f"invalid JSON in {path}: {exc}")
        print(f"warning: invalid optional JSON ignored: {path}", file=sys.stderr)
        return None


def chips(source):
    if not source or source == "none":
        return [{"kind": "none", "label": "none"}]
    output = []
    for part in str(source).split(" + "):
        if part.startswith("document: "):
            output.append({"kind": "doc", "label": part.removeprefix("document: ")})
        elif part.startswith("tool: "):
            name = part.removeprefix("tool: ")
            output.append({"kind": "action" if name in {"register_for_drive", "withdraw_from_drive", "raise_ticket"} else "tool", "label": name})
        else:
            output.append({"kind": "unknown", "label": part})
    return output or [{"kind": "none", "label": "none"}]


def load_qna(path: Path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        return {row.get("query", ""): row for row in csv.DictReader(handle)}


def load_docs(root: Path):
    docs = {}
    for path in sorted((root / "docs").rglob("*.txt")) if (root / "docs").exists() else []:
        docs[path.name] = path.read_text(encoding="utf-8")
    return docs


def build_data(root: Path, fixtures: bool = False):
    results = read_json(root / "results.json", required=not fixtures)
    if fixtures:
        results = results or [
            {"query": "What is the dress code?", "answer": "Formal business attire is required.", "source": "document: dress_code_conduct.txt", "confidence_or_reasoning": "Policy lookup."},
            {"query": "What is the NimbusSoft drive status?", "answer": "Registration is open.", "source": "tool: check_drive_status", "confidence_or_reasoning": "Live tool result."},
            {"query": "Can P3004 register for NimbusSoft?", "answer": "No. CRP hours are insufficient.", "source": "document: career_readiness_program.txt + tool: check_eligibility", "confidence_or_reasoning": "Combined policy and tool result."},
            {"query": "What stipend does Atlas pay?", "answer": "The supplied sources do not provide that information.", "source": "none", "confidence_or_reasoning": "Unsupported fact; abstained."},
            {"query": "Can I register?", "answer": "Please provide your student ID and company.", "source": "none", "confidence_or_reasoning": "Clarification required."},
        ]
    qna = load_qna(root / "qna.csv")
    evaluation = read_json(root / "eval_results.json")
    trace = read_json(root / "trace.json")
    docs = load_docs(root)
    eval_rows = {}
    if evaluation:
        rows = evaluation.get("rows") or evaluation.get("results") or []
        for row in rows:
            if row.get("query"):
                eval_rows[row["query"]] = row
    trace_rows = trace if isinstance(trace, list) else []
    queries = []
    for i, result in enumerate(results or []):
        query = str(result.get("query", ""))
        expected = qna.get(query, {})
        ev = eval_rows.get(query, {})
        tr = trace_rows[i] if i < len(trace_rows) and isinstance(trace_rows[i], dict) else None
        queries.append({
            "i": i, "query": query, "answer": str(result.get("answer", "")),
            "source": str(result.get("source", "none")), "chips": chips(result.get("source")),
            "reasoning": str(result.get("confidence_or_reasoning", "")),
            "expected_answer": expected.get("expected_answer"), "expected_source": expected.get("source"),
            "type": expected.get("type") or ev.get("type"), "trace": tr,
            "verdict": ev.get("judge_score", ev.get("source_match")),
            "latency": ev.get("latency_seconds", ev.get("latency_ms")),
        })
    return {
        "meta": {"title": "Atlas CareerPilot Recorded Replay", "built_at": datetime.now(timezone.utc).isoformat(), "n_queries": len(queries), "sample": fixtures},
        "queries": queries, "eval": evaluation, "docs": docs,
    }


HTML_TEMPLATE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITLE__</title>
<style>
:root{color-scheme:light;--bg:#f5f7fb;--panel:#fff;--ink:#162235;--muted:#637188;--line:#dce3ed;--blue:#2867d8;--green:#16865a;--amber:#a36200;--red:#b92d34;--shadow:0 8px 24px #20345412} @media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#0c1320;--panel:#131e2e;--ink:#edf3fb;--muted:#a4b1c4;--line:#2a3b52;--blue:#83b3ff;--green:#72ddb1;--amber:#f1bd67;--red:#ff9898;--shadow:0 10px 30px #0003}} [data-theme=light]{color-scheme:light;--bg:#f5f7fb;--panel:#fff;--ink:#162235;--muted:#637188;--line:#dce3ed;--blue:#2867d8;--green:#16865a;--amber:#a36200;--red:#b92d34;--shadow:0 8px 24px #20345412} [data-theme=dark]{color-scheme:dark;--bg:#0c1320;--panel:#131e2e;--ink:#edf3fb;--muted:#a4b1c4;--line:#2a3b52;--blue:#83b3ff;--green:#72ddb1;--amber:#f1bd67;--red:#ff9898;--shadow:0 10px 30px #0003}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}button,input,select{font:inherit}button{cursor:pointer}header{border-bottom:1px solid var(--line);background:var(--panel)}.top{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:18px 4vw}.brand{font-weight:800;letter-spacing:-.02em}.brand small{display:block;color:var(--muted);font-size:11px;font-weight:500}.top-actions{display:flex;gap:8px}.top-actions button{border:1px solid var(--line);border-radius:8px;padding:7px 10px;color:var(--ink);background:var(--panel)}.tabs{display:flex;gap:3px;padding:0 4vw;overflow:auto}.tab{border:0;border-bottom:3px solid transparent;padding:11px 14px;color:var(--muted);background:transparent;white-space:nowrap}.tab.active{border-bottom-color:var(--blue);color:var(--ink);font-weight:750}.banner{padding:10px 4vw;background:#fff1c8;color:#704900;font-size:13px;font-weight:750}.container{width:min(1240px,92vw);margin:auto;padding:28px 0 60px}.view{display:none}.view.active{display:block}.eyebrow{color:var(--blue);text-transform:uppercase;letter-spacing:.14em;font-size:11px;font-weight:800}.layout{display:grid;grid-template-columns:350px 1fr;gap:18px;margin-top:20px}.panel,.card{border:1px solid var(--line);border-radius:10px;background:var(--panel);box-shadow:var(--shadow)}.panel-head{padding:14px;border-bottom:1px solid var(--line)}.search{width:100%;padding:10px 11px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);outline:0}.filters{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}.filter{border:1px solid var(--line);border-radius:20px;padding:5px 8px;color:var(--muted);background:transparent;font-size:12px}.filter.active{border-color:var(--blue);color:var(--blue)}.query-list{max-height:680px;overflow:auto}.query-row{display:block;width:100%;padding:13px 14px;border:0;border-bottom:1px solid var(--line);color:var(--ink);background:transparent;text-align:left}.query-row:hover,.query-row.selected{background:color-mix(in srgb,var(--blue) 10%,var(--panel))}.query-row b{display:block;margin-bottom:5px;font-size:12px}.query-row span{display:block;color:var(--muted);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:9px}.chip{display:inline-flex;align-items:center;gap:3px;border-radius:5px;padding:3px 6px;color:var(--muted);background:var(--bg);font:11px ui-monospace,monospace}.chip.doc{color:var(--blue)}.chip.tool{color:var(--green)}.chip.action{color:var(--amber)}.chip.none{color:var(--muted)}.verdict{float:right;color:var(--green)}.verdict.fail{color:var(--red)}.detail{min-height:650px;padding:24px}.empty{display:grid;place-items:center;min-height:400px;color:var(--muted);text-align:center}.quote{margin:0 0 18px;padding:12px 15px;border-left:3px solid var(--blue);background:var(--bg);font-size:17px}.answer-card{padding:17px;border:1px solid var(--line);border-radius:9px;white-space:pre-wrap}.section{margin-top:21px}.section h3{margin:0 0 8px;font-size:13px}.muted{color:var(--muted);font-size:13px}.trace-step{margin:8px 0;padding:11px;border-left:3px solid var(--green);background:var(--bg);font-size:13px}.trace-step.guard{border-left-color:var(--amber)}.trace-step pre,pre{max-width:100%;overflow:auto;padding:10px;background:var(--bg);font:12px ui-monospace,monospace;white-space:pre-wrap}.doc-panel{margin:7px 0;border:1px solid var(--line);border-radius:7px}.doc-panel summary{padding:9px;cursor:pointer;color:var(--blue)}.doc-panel pre{margin:0;border-top:1px solid var(--line)}.expected{display:grid;grid-template-columns:1fr 1fr;gap:10px}.expected .card{padding:12px;font-size:13px}.metrics{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:18px 0}.metric{padding:15px;border:1px solid var(--line);border-radius:9px;background:var(--panel)}.metric b{display:block;font-size:23px}.metric small{color:var(--muted)}.metric.danger b{color:var(--red)}.bar-row{display:grid;grid-template-columns:90px 1fr 55px;align-items:center;gap:8px;margin:8px 0;font-size:12px}.bar{height:10px;border-radius:9px;background:var(--bg);overflow:hidden}.bar i{display:block;height:100%;background:var(--blue)}table{width:100%;border-collapse:collapse;font-size:12px}th,td{padding:10px;border-bottom:1px solid var(--line);text-align:left}th{color:var(--muted)}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}.safety{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}.safety .card{padding:16px}.safety strong{display:block;margin-bottom:5px}.arch{padding:20px;overflow:auto}.arch svg{min-width:760px;width:100%;height:300px}.arch rect{fill:var(--panel);stroke:var(--blue);stroke-width:2}.arch text{fill:var(--ink);font:14px system-ui}.arch line{stroke:var(--muted);stroke-width:2}.warn{padding:12px;border:1px solid var(--amber);border-radius:8px;color:var(--amber);background:color-mix(in srgb,var(--amber) 10%,var(--panel))}.failure{padding:12px;border-left:3px solid var(--red);margin:8px 0;background:var(--bg)}@media(max-width:800px){.layout,.grid2{grid-template-columns:1fr}.metrics{grid-template-columns:repeat(2,1fr)}.safety{grid-template-columns:1fr}.query-list{max-height:400px}.expected{grid-template-columns:1fr}}@media print{.top-actions,.tabs,.filters,.panel-head{display:none}.layout{display:block}.detail{box-shadow:none}.query-list{display:none}.view{display:block!important}.container{width:100%}.card,.panel{break-inside:avoid;box-shadow:none}}
</style></head><body>
<header><div class="top"><div class="brand" id="title"></div><div class="top-actions"><button id="theme">Theme</button><button onclick="window.print()">Print</button></div></div><div class="tabs"><button class="tab active" data-tab="queries">Queries</button><button class="tab" data-tab="evaluation">Evaluation</button><button class="tab" data-tab="architecture">Architecture</button><button class="tab" data-tab="safety">Safety</button><button class="tab" data-tab="about">About</button></div></header><div id="banner"></div>
<main class="container"><section class="view active" id="queries"><div class="eyebrow">Recorded evidence</div><h1>Query replay</h1><p class="muted">Explore the exact saved outputs without calling an LLM or tool.</p><div class="layout"><div class="panel"><div class="panel-head"><input class="search" id="search" placeholder="Search queries or answers"><div class="filters" id="filters"></div></div><div class="query-list" id="query-list"></div></div><article class="panel detail" id="detail"><div class="empty">Select a query to inspect its answer, evidence, trace and expected result.</div></article></div></section><section class="view" id="evaluation"><div class="eyebrow">Measured quality</div><h1>Evaluation report</h1><div id="eval-content"></div></section><section class="view" id="architecture"><div class="eyebrow">How it works</div><h1>Architecture</h1><div class="arch card"><svg viewBox="0 0 900 300" role="img" aria-label="Atlas CareerPilot architecture"><rect x="25" y="110" width="120" height="60" rx="8"></rect><text x="55" y="145">Query</text><line x1="145" y1="140" x2="225" y2="140"></line><rect x="225" y="90" width="170" height="100" rx="8"></rect><text x="250" y="130">LLM agent loop</text><text x="250" y="155">temperature 0</text><line x1="395" y1="140" x2="475" y2="140"></line><rect x="475" y="35" width="165" height="60" rx="8"></rect><text x="500" y="70">14 policies</text><line x1="557" y1="95" x2="557" y2="140"></line><rect x="475" y="110" width="165" height="60" rx="8"></rect><text x="500" y="145">7 live tools</text><line x1="557" y1="170" x2="557" y2="215"></line><rect x="475" y="205" width="165" height="60" rx="8"></rect><text x="500" y="240">Guard layer</text><line x1="640" y1="140" x2="720" y2="140"></line><rect x="720" y="110" width="150" height="60" rx="8"></rect><text x="745" y="145">JSON output</text></svg><p class="muted">Full-context policy grounding is appropriate for this small corpus; live student and drive values come from the supplied tools.</p></div></section><section class="view" id="safety"><div class="eyebrow">Guardrails</div><h1>Safety design</h1><div class="safety" id="safety-cards"></div></section><section class="view" id="about"><div class="eyebrow">Project notes</div><h1>About Atlas CareerPilot</h1><div class="grid2"><div class="card" style="padding:18px"><p>This is a policy-grounded placement assistant for Atlas SkillTech University. It combines 14 fictional policy documents with seven mock backend tools and abstains when evidence is missing.</p><p class="muted">Run: <code>python run.py --queries queries.json --out results.json</code></p></div><div class="card" style="padding:18px"><p class="muted">All names, fees, dates and policies are fictional sample data. Known limitation: the replay only shows what was recorded in the input files.</p><p class="muted" id="footer-meta"></p></div></div></section></main>
<script id="data" type="application/json">__DATA__</script><script>
const DATA=JSON.parse(document.getElementById('data').textContent), state={selected:null,search:'',type:null,kind:null,verdict:null}; const $=s=>document.querySelector(s); const el=(tag,props={},text='')=>{const n=document.createElement(tag);Object.entries(props).forEach(([k,v])=>n.setAttribute(k,v));if(text)n.textContent=text;return n;};
$('#title').append(el('span',{},DATA.meta.title),el('small',{},`${DATA.meta.n_queries} recorded queries · built ${new Date(DATA.meta.built_at).toLocaleString()}`)); if(DATA.meta.sample){$('#banner').className='banner';$('#banner').textContent='SAMPLE DATA — built from development fixtures';} $('#footer-meta').textContent=`Built ${new Date(DATA.meta.built_at).toLocaleString()} · ${DATA.meta.n_queries} queries`;
function chip(c){return el('span',{class:'chip '+c.kind},c.kind==='none'?'none':c.kind+': '+c.label)} function sourceChips(q){const box=el('div',{class:'chips'});q.chips.forEach(c=>box.appendChild(chip(c)));return box} function filtered(){return DATA.queries.filter(q=>(!state.search||(`${q.query} ${q.answer}`).toLowerCase().includes(state.search))&&(!state.type||q.type===state.type)&&(!state.kind||q.chips.some(c=>c.kind===state.kind))&&(!state.verdict||(state.verdict==='pass'?q.verdict===true||q.verdict===1:q.verdict===false||q.verdict===0)));}
function renderFilters(){const box=$('#filters');box.textContent='';[['type','doc'],['type','tool'],['type','mixed'],['type','trick'],['type','ambiguous'],['kind','doc'],['kind','tool'],['kind','none'],['verdict','pass'],['verdict','fail']].forEach(([key,value])=>{const b=el('button',{class:'filter '+(state[key]===value?'active':'')},value);b.onclick=()=>{state[key]=state[key]===value?null:value;render()};box.appendChild(b)});}
function renderList(){const box=$('#query-list');box.textContent='';const rows=filtered();if(!rows.length){box.appendChild(el('div',{class:'empty'},'No queries match these filters.'));return}rows.forEach(q=>{const b=el('button',{class:'query-row '+(state.selected===q.i?'selected':'')});const head=el('b',{},`#${q.i+1} ${q.type||'query'}`);if(q.verdict===false||q.verdict===0)head.appendChild(el('span',{class:'verdict fail'},'●'));else if(q.verdict===true||q.verdict===1)head.appendChild(el('span',{class:'verdict'},'●'));b.append(head,el('span',{},q.query),sourceChips(q));b.onclick=()=>{state.selected=q.i;render()};box.appendChild(b)});}
function renderDetail(){const d=$('#detail');d.textContent='';const q=DATA.queries.find(x=>x.i===state.selected);if(!q){d.appendChild(el('div',{class:'empty'},'Select a query to inspect its evidence.'));return}d.appendChild(el('blockquote',{class:'quote'},q.query));d.appendChild(el('div',{class:'answer-card'},q.answer));const src=el('div',{class:'section'});src.appendChild(el('h3',{},'Source'));src.appendChild(sourceChips(q));d.appendChild(src);const why=el('div',{class:'section'});why.append(el('h3',{},'How I got this'),el('div',{class:'muted'},q.reasoning||'No reasoning recorded.'));d.appendChild(why);const trace=el('div',{class:'section'});trace.appendChild(el('h3',{},'Tool-call trace'));if(!q.trace)trace.appendChild(el('div',{class:'muted'},'Trace not recorded for this run.'));else(q.trace.steps||[]).forEach(s=>{const kind=s.type||s.event||'step';const box=el('div',{class:'trace-step '+(kind==='guard_block'||kind==='tool_blocked'?'guard':'')});box.appendChild(el('b',{},`${kind} · ${s.name||''}`));if(s.reason)box.appendChild(el('div',{class:'muted'},s.reason));if(s.args)box.appendChild(el('pre',{},JSON.stringify(s.args,null,2)));if(s.result){const det=el('details');det.appendChild(el('summary',{},'Result'));det.appendChild(el('pre',{},JSON.stringify(s.result,null,2)));box.appendChild(det)}if(s.ms!=null)box.appendChild(el('span',{class:'muted'},` · ${s.ms} ms`));trace.appendChild(box)});d.appendChild(trace);if(q.chips.some(c=>c.kind==='doc')){const docs=el('div',{class:'section'});docs.appendChild(el('h3',{},'Cited documents'));q.chips.filter(c=>c.kind==='doc').forEach(c=>{const panel=el('details',{class:'doc-panel'});panel.appendChild(el('summary',{},c.label));panel.appendChild(el('pre',{},DATA.docs[c.label]||'Document text was not embedded.'));docs.appendChild(panel)});d.appendChild(docs)}if(q.expected_source||q.expected_answer){const ex=el('div',{class:'section'});ex.appendChild(el('h3',{},'Expected vs actual'));const grid=el('div',{class:'expected'});grid.appendChild(el('div',{class:'card'},`Expected source: ${q.expected_source||'not available'}\n\n${q.expected_answer||''}`));grid.appendChild(el('div',{class:'card'},`Actual source: ${q.source}`));ex.appendChild(grid);d.appendChild(ex)}if(q.latency!=null)d.appendChild(el('div',{class:'section muted'},`Recorded latency: ${q.latency}`));}
function render(){renderFilters();renderList();renderDetail()} $('#search').oninput=e=>{state.search=e.target.value.toLowerCase();renderList()};document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));t.classList.add('active');document.querySelectorAll('.view').forEach(v=>v.classList.toggle('active',v.id===t.dataset.tab));location.hash=t.dataset.tab;if(t.dataset.tab==='evaluation')renderEval();if(t.dataset.tab==='safety')renderSafety()});function renderEval(){const box=$('#eval-content');box.textContent='';const e=DATA.eval;if(!e){box.appendChild(el('div',{class:'warn'},'No eval_results.json was found. Run eval.py first, then rebuild the replay.'));return}const s=e.summary||e;const metrics=el('div',{class:'metrics'});[['Queries',s.count??s.n],['Source match',s.source_match_rate!=null?Math.round(s.source_match_rate*100)+'%':s.source_match],['Tool selection',s.tool_selection_match_rate!=null?Math.round(s.tool_selection_match_rate*100)+'%':s.tool_selection],['Unsafe actions',s.unsafe_actions??0],['Avg latency',s.average_latency_seconds!=null?Math.round(s.average_latency_seconds*1000)+' ms':s.avg_latency_ms??'—']].forEach(([a,b])=>{const m=el('div',{class:'metric '+(a==='Unsafe actions'&&b>0?'danger':'')});m.append(el('b',{},String(b??'—')),el('small',{},a));metrics.appendChild(m)});box.appendChild(metrics);const by=e.by_type||{};const chart=el('div',{class:'card',style:'padding:18px'});chart.appendChild(el('h3',{},'Accuracy by query type'));Object.entries(by).forEach(([type,v])=>{const n=v.count??v.n??0;const good=v.source_matches??v.correct??0;const row=el('div',{class:'bar-row'});row.append(el('span',{},type),el('div',{class:'bar'}),el('span',{},`${good}/${n}`));row.children[1].appendChild(el('i',{style:`width:${n?good/n*100:0}%`}));chart.appendChild(row)});box.appendChild(chart);if(e.failures?.length){const f=el('div',{class:'section'});f.appendChild(el('h3',{},'Failures and fixes'));e.failures.forEach(x=>f.appendChild(el('div',{class:'failure'},`${x.query||''}\nCause: ${x.cause||'source mismatch'}\nFix: ${x.fix||'review prompt and tool routing.'}`)));box.appendChild(f)}}
function renderSafety(){const box=$('#safety-cards');if(box.children.length)return;[['Informational vs command','“Can I register?” never calls an action tool.'],['ID grounding guard','IDs not present in the user query are blocked.'],['Code-built sources','Sources come from actual successful calls and valid documents.'],['Trick abstention','Unsupported facts return source none instead of invented facts.'],['Ambiguity handling','Missing information triggers clarification.'],['Bounded execution','The agent loop has a step cap and safe fallback.']].forEach(([a,b])=>{const c=el('div',{class:'card'});c.append(el('strong',{},a),el('div',{class:'muted'},b));box.appendChild(c)})} $('#theme').onclick=()=>document.documentElement.dataset.theme=document.documentElement.dataset.theme==='dark'?'light':'dark'; render();
</script></body></html>'''


def main():
    parser = argparse.ArgumentParser(description="Build the offline Atlas replay page")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "replay.html")
    parser.add_argument("--title", default="Atlas CareerPilot Recorded Replay")
    parser.add_argument("--fixtures", action="store_true", help="build from development fixture data")
    args = parser.parse_args()
    data = build_data(args.root.resolve(), fixtures=args.fixtures)
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__TITLE__", args.title).replace("__DATA__", encoded)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html, encoding="utf-8")
    print(f"built {args.out} ({args.out.stat().st_size} bytes)")
    print(f"queries: {len(data['queries'])}; docs: {len(data['docs'])}; eval: {'yes' if data['eval'] else 'no'}; trace: {'yes' if any(q['trace'] for q in data['queries']) else 'no'}")


if __name__ == "__main__":
    main()
