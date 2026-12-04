"""Desmos way guard (Allie, Dec 4): every math question's "The Desmos way" tab must show a real Desmos, never a by-hand box.

Loads the real HELM page headless and renders desmosSol() for:
  - every math question in bank.json (with its qhelp.json help),
  - fixtures.json next to this file (copies of questions Patrick reported, e.g. College Board ones),
  - optional extra setups file (argv[1]) of {qid: setup} loaded into DSET (e.g. by-hand rules from desmos_setups).
FAILS if any output says "by hand", has no live Desmos, or any Desmos line errors in the real calculator.
Usage: python3 desmos_way_test.py [setups.json] [--shot qid out.png]
"""
import json, sys, os, subprocess
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = "b421d86fb1ac4ece8976ec06f2d31884"; JS = "/tmp/desmos_api.js"
if not os.path.exists(JS):
    subprocess.run(["curl", "-sL", "-m", "60", "-o", JS, f"https://www.desmos.com/api/v1.12/calculator.js?apiKey={KEY}"], check=True)
args = sys.argv[1:]; shot = None
if "--shot" in args:
    i = args.index("--shot"); shot = (args[i + 1], args[i + 2]); del args[i:i + 3]
extra = json.load(open(args[0])) if args else {}
bank = json.load(open(os.path.join(HERE, "..", "bank.json")))
qh = json.load(open(os.path.join(HERE, "..", "..", "prep", "qhelp.json")))
fx = json.load(open(os.path.join(HERE, "fixtures.json")))
math_sk = {s["id"] for s in bank["skills"] if s.get("sec") == "Math"}
qs = [q for q in bank["qs"] if q.get("skill") in math_sk] + fx
# setups that are only a by-hand rule: test them on a stub question
for qid, sp in extra.items():
    if not any(q["id"] == qid for q in qs):
        qs.append({"id": qid, "skill": "linf", "q": "", "ch": ["a", "b", "c", "d"], "ans": 0, "steps": []})
RUN = r"""async ([qs, qh, extra, skills]) => {
  skills.forEach(s => SK2[s.id] = s); Object.assign(QH, qh); Object.assign(DSET, extra);
  const box = document.createElement('div'); box.style.cssText = 'width:900px;height:600px'; document.body.appendChild(box);
  await dsLoad(); const c = Desmos.GraphingCalculator(box, {keypad:false}); const out = {};
  for (const q of qs) { QBY[q.id] = q; let h = '';
    try { h = desmosSol(q, QH[q.id] || {d:[], c:[]}); } catch (e) { out[q.id] = ['render error: ' + e.message]; continue; }
    const bad = [];
    if (/by hand/i.test(h)) bad.push('shows a by-hand box');
    const m = h.match(/data-spec='([^']*)'/);
    if (!m) { bad.push('no Desmos on the Desmos way tab'); out[q.id] = bad; continue; }
    const tx = document.createElement('textarea'); tx.innerHTML = m[1]; const sp = JSON.parse(tx.value);
    if (!(sp.ex || []).some(e => e.latex)) { if (q.id.startsWith('fx-')) bad.push('Desmos is empty'); else (out.__empty = out.__empty || []).push(q.id); }
    c.setBlank(); sp.ex.forEach((e, k) => { const {note, solve, ...x} = e; c.setExpression(Object.assign({id:'e' + k}, x)); });
    await new Promise(r => setTimeout(r, 80));
    const an = c.expressionAnalysis || {};
    Object.entries(an).filter(([k, v]) => v.isError).forEach(([k, v]) => bad.push('Desmos error: ' + (v.errorMessage || '') + ' | ' + ((sp.ex[+k.slice(1)] || {}).latex || '')));
    out[q.id] = bad; }
  return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome"); pg = b.new_page(viewport={"width": 760, "height": 1100})
    pg.route("**/desmos.com/api/**", lambda r: r.fulfill(path=JS, content_type="application/javascript"))
    pg.route("**/embed.js*", lambda r: r.fulfill(body="", content_type="application/javascript"))
    pg.route("**/auth.js*", lambda r: r.fulfill(body="window.HELM_AUTH=new Promise(()=>{});", content_type="application/javascript"))
    pg.goto("file://" + os.path.abspath(os.path.join(HERE, "..", "..", "prep", "sat.html")))
    pg.wait_for_function("typeof desmosSol === 'function' && typeof DSET !== 'undefined'", timeout=60000)
    res = pg.evaluate(RUN, [qs, qh, extra, bank["skills"]])
    if shot:
        q = next(x for x in qs if x["id"] == shot[0])
        pg.evaluate("""q => { document.body.innerHTML = '<div style="padding:16px;font-family:Helvetica;max-width:700px">' + desmosSol(q, QH[q.id] || {d:[],c:[]}) + '</div>'; }""", q)
        pg.wait_for_timeout(4000); pg.screenshot(path=shot[1], full_page=True)
    b.close()
empty = res.pop("__empty", [])
bad = {k: v for k, v in res.items() if v}
print("NOTE", len(empty), "rule/reading questions have no math to type (shown as 'The quick way · nothing to type'; the day check flags them for the nightly audit)")
for k, v in bad.items(): print("FAIL", k, "; ".join(v))
print(len(res), "questions tested,", len(bad), "failed")
sys.exit(1 if bad else 0)
