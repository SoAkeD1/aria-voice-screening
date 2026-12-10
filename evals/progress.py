"""Plain live progress page for the persona simulation.

    uv run python -m evals.progress      # then open http://127.0.0.1:8765

The page never reloads: it asks /data for the latest numbers every 10 seconds and updates
itself in place. /data reads evals/results/phase3_personas.json each time.
"""

import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from evals.simulate import PERSONAS

RESULTS = Path(__file__).resolve().parents[1] / "evals/results/phase3_personas.json"
RUNS = 3
TOTAL = len(PERSONAS) * RUNS


def data() -> dict:
    rows = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else []
    done = {(r["persona"], r["run"]): r for r in rows}
    order = [(p, n) for p in PERSONAS for n in range(1, RUNS + 1)]
    current = next((k for k in order if k not in done), None)
    runs = []
    for p, n in order:
        r = done.get((p, n))
        if r is None:
            result = "running" if (p, n) == current else "waiting"
        else:
            result = "PASS" if r["pass"] else "FAIL"
        outcome = f"{r['outcome']}, phase {r['last_phase']}" if r else ""
        runs.append({"persona": p, "run": n, "result": result, "outcome": outcome})
    return {
        "done": len(done),
        "total": TOTAL,
        "passed": sum(r["pass"] for r in rows),
        "state": "ALL DONE"
        if len(done) >= TOTAL
        else f"Running now: {current[0]} run {current[1]}",
        "saved_at": datetime.fromtimestamp(RESULTS.stat().st_mtime).strftime("%H:%M:%S")
        if RESULTS.exists()
        else "-",
        "runs": runs,
    }


PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Simulations</title>
<style>
 body { font-family: system-ui, sans-serif; margin: 40px; color: #111; }
 #big { font-size: 120px; font-weight: 700; line-height: 1; }
 #sub { font-size: 28px; margin: 12px 0 24px; }
 table { border-collapse: collapse; font-size: 18px; }
 td { padding: 4px 16px; border-bottom: 1px solid #ddd; }
 .PASS { color: #0a7a2f; font-weight: 600; } .FAIL { color: #b00020; font-weight: 600; }
 .running { color: #b26a00; font-weight: 600; } .waiting { color: #888; }
 #note { color: #666; }
</style></head><body>
<div id="big">&hellip;</div>
<div id="sub"></div>
<p id="note"></p>
<table><thead><tr><td><b>Persona</b></td><td><b>Run</b></td><td><b>Result</b></td><td><b>Outcome</b></td></tr></thead>
<tbody id="rows"></tbody></table>
<script>
async function update() {
  try {
    const d = await (await fetch("/data", {cache: "no-store"})).json();
    document.getElementById("big").textContent = d.done + " / " + d.total;
    document.title = d.done + " / " + d.total + " simulations";
    document.getElementById("sub").textContent =
      "Phase 3 simulated interviews completed \\u00b7 " + d.passed + " passed \\u00b7 " + d.state;
    document.getElementById("note").textContent =
      "Last result saved at " + d.saved_at + ". Checked at " + new Date().toLocaleTimeString() + ".";
    const tbody = document.getElementById("rows");
    tbody.replaceChildren(...d.runs.map(r => {
      const tr = document.createElement("tr");
      for (const [text, cls] of [[r.persona], [r.run], [r.result, r.result], [r.outcome]]) {
        const td = document.createElement("td");
        td.textContent = text;
        if (cls) td.className = cls;
        tr.appendChild(td);
      }
      return tr;
    }));
  } catch (e) {
    document.getElementById("note").textContent = "Progress server not reachable; retrying.";
  }
}
update();
setInterval(update, 10000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/data"):
            body, kind = json.dumps(data()).encode("utf-8"), "application/json"
        else:
            body, kind = PAGE.encode("utf-8"), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep the console quiet
        pass


if __name__ == "__main__":
    print("Progress page: http://127.0.0.1:8765")
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
