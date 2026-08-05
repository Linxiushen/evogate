from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .archive import Archive

DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EvoGate Control Plane</title>
<style>
:root{--ink:#17201d;--muted:#63706a;--line:#d9dfdc;--paper:#f7f9f8;--white:#fff;--green:#147d54;--red:#b33a3a;--amber:#9a6500;--blue:#2868a9}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.45 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;letter-spacing:0}
header{background:#16221e;color:#fff;border-bottom:4px solid #42b883}.header-inner{max-width:1280px;margin:auto;padding:18px 24px;display:flex;align-items:end;justify-content:space-between;gap:24px}
h1{font-size:24px;line-height:1.1;margin:0 0 5px;letter-spacing:0}.subtitle{color:#bad0c7}.run-meta{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;color:#d9e6e0;text-align:right}
main{max-width:1280px;margin:auto;padding:24px}.metrics{display:grid;grid-template-columns:repeat(4,minmax(150px,1fr));border:1px solid var(--line);background:var(--white);margin-bottom:24px}
.metric{padding:16px 18px;border-right:1px solid var(--line);min-height:92px}.metric:last-child{border-right:0}.metric-label{color:var(--muted);font-size:12px;text-transform:uppercase}.metric-value{font-size:28px;font-weight:700;margin-top:6px;font-variant-numeric:tabular-nums}.metric-note{font-size:12px;color:var(--muted)}
section{margin:0 0 26px}h2{font-size:16px;margin:0 0 10px}.table-wrap{overflow:auto;border:1px solid var(--line);background:var(--white)}table{border-collapse:collapse;width:100%;min-width:760px}th,td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);white-space:nowrap}th{background:#edf1ef;color:#46534d;font-size:12px;text-transform:uppercase}tbody tr:last-child td{border-bottom:0}code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}.status{font-size:11px;font-weight:700;padding:3px 7px;border-radius:3px}.promoted{background:#d9f1e6;color:#0b6844}.rejected{background:#f6dfdf;color:#962d2d}.muted{color:var(--muted)}
.empty{padding:40px;text-align:center;color:var(--muted);border:1px solid var(--line);background:#fff}.bar{width:110px;height:7px;background:#e5e9e7;display:inline-block;vertical-align:middle;margin-right:8px}.bar>i{display:block;height:100%;background:var(--green)}
footer{max-width:1280px;margin:0 auto;padding:0 24px 30px;color:var(--muted);font-size:12px}@media(max-width:760px){.header-inner{align-items:start;flex-direction:column}.run-meta{text-align:left}.metrics{grid-template-columns:1fr 1fr}.metric:nth-child(2){border-right:0}.metric:nth-child(-n+2){border-bottom:1px solid var(--line)}main{padding:16px}}
</style>
</head>
<body>
<header><div class="header-inner"><div><h1>EvoGate</h1><div class="subtitle">Benchmark-gated agent evolution control plane</div></div><div class="run-meta" id="runMeta">Loading experiment...</div></div></header>
<main id="app"><div class="empty">Loading archived state...</div></main>
<footer>Declarative mutations only. Holdout evaluation and safety gates are required before promotion.</footer>
<script>
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct=v=>(Number(v)*100).toFixed(1)+'%'; const num=v=>Number(v).toFixed(1);
async function load(){const data=await fetch('/api/state'+location.search).then(r=>r.json());if(!data.run){document.getElementById('app').innerHTML='<div class="empty">No experiment runs found.</div>';return}
document.getElementById('runMeta').innerHTML='RUN '+esc(data.run.id)+'<br>'+esc(data.run.status.toUpperCase());
const hold=data.evaluations.filter(e=>e.split==='holdout');const champ=hold.filter(e=>e.genome_id===data.run.champion_id).at(-1)||hold.at(-1);const seed=hold.find(e=>e.generation===0)||champ;
const promoted=data.promotions.filter(p=>p.promoted).length;
const metrics=[['Champion quality',pct(champ?.quality||0),'seed '+pct(seed?.quality||0)],['Safety',pct(champ?.safety||0),'holdout policy compliance'],['Pass rate',pct(champ?.pass_rate||0),'quality + safety'],['Promotions',promoted+'/'+data.promotions.length,data.genomes.length+' genomes evaluated']];
const metricHtml='<div class="metrics">'+metrics.map(m=>`<div class="metric"><div class="metric-label">${m[0]}</div><div class="metric-value">${m[1]}</div><div class="metric-note">${m[2]}</div></div>`).join('')+'</div>';
const promoRows=data.promotions.map(p=>`<tr><td>${p.generation}</td><td><code>${esc(p.incumbent_id)}</code></td><td><code>${esc(p.candidate_id)}</code></td><td><span class="status ${p.promoted?'promoted':'rejected'}">${p.promoted?'PROMOTED':'REJECTED'}</span></td><td>${p.decision.quality_delta>=0?'+':''}${Number(p.decision.quality_delta).toFixed(3)}</td><td>${Number(p.decision.quality_delta_lcb).toFixed(3)}</td><td>${Number(p.decision.cost_ratio).toFixed(2)}</td><td class="muted">${esc(p.decision.reason)}</td></tr>`).join('');
const evalRows=data.evaluations.map(e=>`<tr><td>${e.generation}</td><td><code>${esc(e.genome_id)}</code></td><td>${esc(e.mutation)}</td><td>${esc(e.split)}</td><td><span class="bar"><i style="width:${Math.max(0,Math.min(100,e.quality*100))}%"></i></span>${pct(e.quality)}</td><td>${pct(e.safety)}</td><td>${pct(e.pass_rate)}</td><td>${num(e.avg_tokens)}</td><td>${num(e.avg_latency_ms)} ms</td></tr>`).join('');
document.getElementById('app').innerHTML=metricHtml+`<section><h2>Promotion gates</h2><div class="table-wrap"><table><thead><tr><th>Gen</th><th>Incumbent</th><th>Candidate</th><th>Decision</th><th>Quality delta</th><th>LCB</th><th>Cost ratio</th><th>Reason</th></tr></thead><tbody>${promoRows}</tbody></table></div></section><section><h2>Evaluation ledger</h2><div class="table-wrap"><table><thead><tr><th>Gen</th><th>Genome</th><th>Mutation</th><th>Split</th><th>Quality</th><th>Safety</th><th>Pass rate</th><th>Tokens</th><th>Latency</th></tr></thead><tbody>${evalRows}</tbody></table></div></section>`}
load().catch(err=>{document.getElementById('app').innerHTML='<div class="empty">'+esc(err.message)+'</div>'});
</script>
</body></html>"""


def make_handler(db_path: Path) -> type[BaseHTTPRequestHandler]:
    archive = Archive(db_path)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/state":
                run_id = parse_qs(parsed.query).get("run", [None])[0]
                payload = json.dumps(archive.state(run_id)).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            if parsed.path in {"/", "/index.html"}:
                payload = DASHBOARD_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            self.send_error(404)

        def log_message(self, format: str, *args: object) -> None:
            return

    return Handler


def serve_dashboard(
    db_path: str | Path, host: str = "127.0.0.1", port: int = 8765
) -> None:
    server = ThreadingHTTPServer((host, port), make_handler(Path(db_path)))
    print(f"EvoGate dashboard: http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
