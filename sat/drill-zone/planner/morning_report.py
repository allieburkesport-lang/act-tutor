#!/usr/bin/env python3
"""SAT HELM morning report: builds a phone-friendly HTML email about one day of Patrick's work.
Usage: HELM_PLANNER_TOKEN=... python3 morning_report.py [YYYY-MM-DD] > report.html
Default day = yesterday (US Eastern). Reads answers + tutor questions through the token-protected
Supabase functions, plus bank.json, plan.json and blueprint.json. No API credits are used."""
import json, os, re, sys, html, datetime, collections, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); DZ = os.path.join(HERE, '..')
TOK = os.environ.get('HELM_PLANNER_TOKEN') or open(os.path.expanduser('~/.helm_planner_token')).read().strip()
URL = 'https://wsoevgmculmcnxymivbp.supabase.co/rest/v1/rpc/'
HDR = {'apikey': 'sb_publishable_ncTnyRItcb1Ww_FUSpMlew_uv-7gPg_', 'Content-Type': 'application/json'}
def _rpc1(name, q=''): return json.loads(urllib.request.urlopen(urllib.request.Request(URL + name + q, json.dumps({'tok': TOK}).encode(), HDR)).read())
def rpc(name):  # Supabase returns at most 1000 rows per call: page through lists until a short page
    r = _rpc1(name)
    if not isinstance(r, list) or len(r) < 1000: return r
    out, o = list(r), 1000
    while True:
        b = _rpc1(name, f'?offset={o}&limit=1000'); out += b; o += 1000
        if len(b) < 1000: return out

ET = datetime.timezone(datetime.timedelta(hours=-5))
et = lambda s: datetime.datetime.fromisoformat(s).astimezone(ET)
day = sys.argv[1] if len(sys.argv) > 1 else (datetime.datetime.now(ET) - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
banner = os.environ.get('REPORT_BANNER', '')
A = rpc('planner_answers'); T = rpc('planner_tutor')
B = json.load(open(os.path.join(DZ, 'bank.json'))); SK = {s['id']: s for s in B['skills']}
P = json.load(open(os.path.join(DZ, 'plan.json'))); BP = json.load(open(os.path.join(DZ, 'blueprint.json')))
nm = lambda k: SK.get(k, {}).get('name', k)
secn = lambda k: 'Math' if SK.get(k, {}).get('sec') == 'Math' else 'Reading & Writing'
D0 = datetime.date.fromisoformat(day); nxt = (D0 + datetime.timedelta(days=1)).isoformat()
pretty = lambda d: datetime.date.fromisoformat(d).strftime('%a, %b %-d')
test = datetime.date(2026, 12, 5); left = (test - D0).days

# SAT rules (Allie, Nov 23): a question scores only the FIRST time he ever answers it, and only if he opened no help before answering.
def _scored(rows):
    seen, out = set(), []
    for a in sorted(rows, key=lambda a: a['created_at']):
        if (a.get('attempt') or 1) != 1: continue
        q = (a.get('question') or '').split(' ')[0]
        if q in seen: continue
        seen.add(q)
        if et(a['created_at']).strftime('%Y-%m-%d') < '2026-11-22': continue  # Nov 21 warm-up never counts (Allie, Nov 23)
        hm = re.search(r'help ([a-z+]+)', a.get('part') or '')
        if 'coached' in (a.get('part') or '') or (hm and set(hm.group(1).split('+')) - {'desmos', 'ref'}): continue  # Desmos + reference sheet are SAT tools, not help
        out.append(a)
    return out
SC = _scored(A); SCID = {id(a) for a in SC}
R = [a for a in A if et(a['created_at']).strftime('%Y-%m-%d') == day]
F = [a for a in R if id(a) in SCID]
n = len(F); ok = sum(a['correct'] for a in F)
# ---- 1500 Blueprint work that day (Allie, Nov 26): the email covers ALL his work from the day, HELM + Blueprint, in every stat ----
BPD = [i for i in BP.get('items', []) if i.get('day') == day]          # first-try records (Blueprint second tries count as help)
BPDAY = next((d for d in BP.get('daily', []) if d.get('day') == day and not d.get('week')), None)
bn = len(BPD) or (BPDAY['n'] if BPDAY else 0)
bok = sum(i['ok'] for i in BPD) if BPD else (round(BPDAY['n'] * BPDAY['acc'] / 100) if BPDAY else 0)
def bp_day(d):  # (n, right) Blueprint on any day
    it = [i for i in BP.get('items', []) if i.get('day') == d]
    if it: return len(it), sum(i['ok'] for i in it)
    r = next((x for x in BP.get('daily', []) if x.get('day') == d and not x.get('week')), None)
    return (r['n'], round(r['n'] * r['acc'] / 100)) if r else (0, 0)
def bp_before(k):  # Blueprint totals for a skill BEFORE the report day (the totals in blueprint.json already include later days)
    s = BP['skills'].get(k)
    if not s: return None
    later = [i for i in BP.get('items', []) if i.get('skill') == k and i.get('day', '') >= day]
    nn, oo = s['n'] - len(later), s['ok'] - sum(i['ok'] for i in later)
    return (nn, oo) if nn > 0 else None
BPK = collections.OrderedDict()
for i in BPD: v = BPK.setdefault(i['skill'], [0, 0]); v[0] += 1; v[1] += i['ok']
# HELM palette
FONT = 'font-family:-apple-system,Helvetica,Arial,sans-serif'
NAVY, BLUE, PUR, G, RED, INK, GRY, LN = '#1E3A8A', '#2563EB', '#7C3AED', '#059669', '#DC2626', '#111827', '#4B5563', '#E5E7EB'
TINT = {NAVY: '#EEF2FF', PUR: '#F5F3FF', G: '#ECFDF5', RED: '#FEF2F2', BLUE: '#EFF6FF'}
col = lambda p: G if p >= 80 else (PUR if p >= 60 else RED)
nolink = lambda s: s.replace(':', '&#8288;:&#8288;').replace(' 5', '&nbsp;&#8288;5')
SITE = 'https://allieburkesport-lang.github.io/act-tutor/sat/prep/'
HN = {'show': 'Show me how', 'desm': 'Desmos steps', 'form': 'Formula', 'learn': 'Learn it', 'video': 'Video', 'tutor': 'Ask the tutor', 'desmos': 'Desmos calculator', 'ref': 'Reference sheet'}
TOOLS = {'desmos', 'ref'}
T0 = "<table role='presentation' width='100%' cellpadding='0' cellspacing='0' border='0'"
def qlabel(qid): k, _, num = qid.rpartition('-'); return f"{nm(k)} #{int(num) if num.isdigit() else num}"
def qlink(qid): return f"<a href='{SITE}#/look/{qid}' style='color:{BLUE};font-weight:700;text-decoration:none'>{html.escape(qlabel(qid))}&nbsp;›</a>"
def section(title, c, inner, count=None):
    cnt = f"<td align='right' style='font-size:15px;font-weight:800;color:#fff'>{count}</td>" if count is not None else ''
    return (f"{T0} style='margin:14px 0 0;border:1px solid {LN};border-radius:12px;border-collapse:separate;overflow:hidden'>"
            f"<tr><td style='background:{c};padding:9px 12px'>{T0}><tr><td style='font-size:16px;font-weight:800;color:#fff'>{title}</td>{cnt}</tr></table></td></tr>"
            f"<tr><td style='padding:4px 12px 8px;background:#fff'>{inner}</td></tr></table>")
def rows(items):  # items: (left_html, right_html)
    return T0 + '>' + ''.join(f"<tr><td style='padding:8px 0;{'border-top:1px solid '+LN+';' if i else ''}font-size:15px;line-height:20px'>{l}</td><td align='right' style='padding:8px 0 8px 8px;{'border-top:1px solid '+LN+';' if i else ''}font-size:13px;font-weight:800;white-space:nowrap'>{r}</td></tr>" for i, (l, r) in enumerate(items)) + '</table>'
pill = lambda t, c: f"<span style='display:inline-block;background:{TINT.get(c,'#F3F4F6')};color:{c};border-radius:999px;padding:2px 9px;font-size:12px;font-weight:800'>{t}</span>"
none = lambda t: f"<div style='padding:8px 0;font-size:15px;color:{GRY}'>{t}</div>"
def stat(v, lab, c): return f"<td width='25%' style='padding:3px'><div style='background:{TINT.get(c,'#F3F4F6')};border-radius:10px;padding:10px 2px;text-align:center'><div style='font-size:24px;line-height:28px;font-weight:900;color:{c}'>{v}</div><div style='font-size:11px;line-height:14px;font-weight:700;color:{INK}'>{lab}</div></div></td>"

# ---- plan completion ----
pd = next((d for d in P['days'] if d['date'] == day), None)
planned = done = right = pc = 0
if pd:
    reset = datetime.datetime.fromtimestamp(pd['reset_at'] / 1000, datetime.timezone.utc) if pd.get('reset_at') else None
    tag = f'plan {day}'; firsts = {}
    for a in sorted(R, key=lambda a: a['created_at']):
        if tag in (a.get('part') or '') and (not reset or datetime.datetime.fromisoformat(a['created_at']) > reset): firsts.setdefault(a['question'].split(' ')[0], a)
    done = len(firsts); right = sum(a['correct'] for a in firsts.values() if id(a) in SCID); planned = pd.get('n_questions') or 0
    pc = min(100, round(100 * done / planned)) if planned else 0
finished = pd and pc >= 100
pcol = G if finished else PUR if done else RED
fill = max(pc, 3)
barhtml = (f"{T0} style='margin:8px 0 0'><tr>"
           f"<td width='{fill}%' bgcolor='#FFFFFF' style='background:#FFFFFF;border-radius:6px 0 0 6px;height:14px;line-height:14px;font-size:10px'>&nbsp;</td>"
           + (f"<td width='{100-fill}%' bgcolor='#A78BFA' style='background:#A78BFA;border-radius:0 6px 6px 0;height:14px;line-height:14px;font-size:10px'>&nbsp;</td>" if fill < 100 else '') + "</tr></table>")
def pbox(v, lab): return f"<td width='33%' style='padding:3px'><div style='background:#8B5CF6;border-radius:10px;padding:8px 2px;text-align:center'><div style='font-size:24px;line-height:28px;font-weight:900;color:#fff'>{v}</div><div style='font-size:12px;font-weight:700;color:#EDE9FE'>{lab}</div></div></td>"
when = 'today' if day == datetime.datetime.now(ET).strftime('%Y-%m-%d') else pretty(day)
plan_html = (f"<div style='background:{pcol};border-radius:14px;padding:12px 14px 8px;margin:10px 0 0'>"
    f"{T0}><tr><td style='font-size:13px;font-weight:800;letter-spacing:.06em;color:#fff;text-transform:uppercase'>Daily plan · {html.escape(when)}</td>"
    f"<td align='right'><span style='background:#fff;color:{pcol};border-radius:999px;padding:3px 10px;font-size:13px;font-weight:900'>{'✓ DONE' if finished else 'NOT DONE'}</span></td></tr></table>"
    f"<div style='font-size:40px;line-height:42px;font-weight:900;color:#fff;margin-top:4px'>{pc}%<span style='font-size:18px;font-weight:800'> complete</span></div>"
    + barhtml +
    f"{T0} style='margin-top:8px'><tr>{pbox(planned,'Planned')}{pbox(done,'Completed')}{pbox(right,'Correct')}</tr></table></div>") if pd else ''

# ---- per-question rollup ----
asks = [m for m in T if m.get('role') == 'student' and et(m['created_at']).strftime('%Y-%m-%d') == day]
Q = collections.OrderedDict()
for a in sorted(R, key=lambda a: a['created_at']):
    qid = a['question'].split(' ')[0]; e = Q.setdefault(qid, {'first': None, 'help': set(), 'ok': False})
    if e['first'] is None: e['first'] = a['correct']
    e['ok'] = e['ok'] or a['correct']
    hm = re.search(r'help ([\w+]+)', a.get('part') or '')
    if hm: e['help'] |= set(hm.group(1).split('+'))
    elif 'coached' in (a.get('part') or ''): e['help'].add('show')
for m in asks:
    if m.get('question_id') in Q: Q[m['question_id']]['help'].add('tutor')
wrong = [k for k, e in Q.items() if e['first'] is False]
stuck = [k for k in wrong if not Q[k]['ok']]
helped = [k for k, e in Q.items() if e['help'] - TOOLS]
calc = [k for k, e in Q.items() if e['help'] & TOOLS]

# ================= Allie's approved design (table-based, inline CSS) =================
SHORT = {'Right triangles and trigonometry': 'Right triangles & trig', 'Probability and conditional probability': 'Probability',
         'Central ideas and details': 'Central ideas', 'Nonlinear equations and systems': 'Nonlinear equations',
         'Lines, angles and triangles': 'Lines, angles & triangles', 'Form, structure and sense': 'Form, structure & sense',
         'Ratios, rates, proportions and units': 'Ratios & rates', 'Observational studies and experiments': 'Observational studies',
         'Sample statistics and margin of error': 'Sample statistics', 'Text structure and purpose': 'Text structure'}
sn = lambda name: SHORT.get(name, name)
amp = lambda s: html.escape(s).replace(' and ', ' &amp; ')
DK, NV, GRN, RD, OR, MUT = '#0B2751', '#09244D', '#087638', '#AE2222', '#D97706', '#5B6C80'
FA = "font-family:Arial,Helvetica,sans-serif"
IC = "https://allieburkesport-lang.github.io/act-tutor/sat/drill-zone/planner/icons/"
EMO = {"plan":"🗓️","chart":"📊","doc":"📝","target":"🎯","xcirc":"❌","spark":"✨","calc":"🧮","watch":"⏱️","okbub":"✅","nobub":"❌","qbub":"💬","tgt":"🎯","check":"✔️","compass":"🧭"}
img = lambda k, sz, extra="": f"<span style='font-size:{max(14,int(sz*0.85))}px;line-height:{sz}px;{extra}'>{EMO[k]}</span>"
TB = "<table role='presentation' width='100%' cellpadding='0' cellspacing='0' border='0'"
KINDS = [('seq', r'sequence|\bterm\b', 'sequences (the n − 1 pattern)'), ('abs', r'\||absolute', 'absolute value'),
         ('vertex', r'vertex|minimum|maximum', 'vertex form / min–max'), ('zeros', r'x-intercept|zeros?\b|roots?\b|\(x\s*[−-]\s*\d+\)\s*\(x', 'zeros & factored form'),
         ('exp', r'exponential|grow|decay|doubl|percent|%|\(\s*[01]?\.\d+\s*\)|\d\.\d\d\)', 'exponential growth & decay'),
         ('fee', r'charge|fee|cost|\$|per\b|ticket', 'word problems: fixed fee + rate'), ('consts', r'constants?\b', 'unknown constants (a, b, c)'),
         ('slope', r'slope|rate of change', 'slope / rate of change'), ('table', r'table', 'reading a table'), ('area', r'area|rectangular|length|width', 'area & dimensions'),
         ('prod', r'product|consecutive|integers', 'number word problems'), ('quad', r'²|squared|quadratic|parabola', 'quadratics'), ('graph', r'graph|xy-plane', 'reading a graph')]
def kind(qtext):
    for k, rx, lab in KINDS:
        if re.search(rx, qtext or '', re.I): return lab
    return 'other'
QI = {}
for _a in A:
    _q, _, _t = (_a.get('question') or '').partition(' ')
    QI.setdefault(_q, (_a.get('concept_id'), _t))
def short_q(qid):  # the question's SAT skill, exactly as recorded with his answer (no guessing from the text)
    sk = QI.get(qid, (None, ''))[0]
    if not sk: k, _, num = qid.rpartition('-'); return f"{sn(nm(k))} #{int(num) if num.isdigit() else num}"
    return sn(nm(sk))
def bycount(ks): c = collections.Counter(short_q(k) for k in ks); return ', '.join(f"{html.escape(lab)} ({n})" for lab, n in c.most_common())
def snip(qid, n=70):
    t = re.sub(r'\s+', ' ', QI.get(qid, (None, ''))[1]).strip()
    return (t[:n].rsplit(' ', 1)[0] + '…') if len(t) > n else t
def ql(qid): return (f"<a href='{SITE}#/look/{qid}' style='color:#101C34;text-decoration:none;font-weight:700'>{html.escape(short_q(qid))}</a>"
                     + (f"<div style='font-size:12px;line-height:16px;color:#5B6C80;margin-top:2px'>{html.escape(snip(qid))}</div>" if snip(qid) else ''))
def grouped(entries):  # entries: [(qid, first_right, fixed_later, extra_set)] -> one row per skill · type (Allie, Nov 25: group, don't list every question)
    G = collections.OrderedDict()
    for k, first, ok, extra in entries:
        g = G.setdefault(short_q(k), {'n': 0, 'r': 0, 'fx': 0, 'nf': 0, 'x': set()})
        g['n'] += 1; g['r'] += bool(first); g['x'] |= extra or set()
        if not first: g['fx' if ok else 'nf'] += 1
    order = sorted(G.items(), key=lambda kv: (-kv[1]['nf'], -(kv[1]['n'] - kv[1]['r']), -kv[1]['n']))
    out = ''
    for i, (lab, g) in enumerate(order):
        w = g['n'] - g['r']
        sub = f"{g['n']} question{'s' if g['n'] != 1 else ''}" + (f" · {w} wrong: {g['fx']} fixed, {g['nf']} not fixed" if w else '') + (' · help: ' + ', '.join(HN.get(x, x) for x in sorted(g['x'])) if g['x'] else '')
        left = f"<b>{html.escape(lab)}</b><div style='font-size:12px;color:#5B6C80;margin-top:2px'>{sub}</div>"
        right = ((f"<span style='color:#00833E'>✓ {g['r']} right</span>" if g['r'] else '') + ('<br>' if g['r'] and w else '')
                 + (f"<span style='color:#C21D1D'>✕ {w} wrong</span>" if w else ''))
        out += item(left, right, '#101C34', i == 0)
    return out or item('None', '', MUT, True)
def item(left, right, rc, first): return (f"<tr><td style='padding:9px 0;{'' if first else 'border-top:1px solid #DFE4EB;'}font-size:14px;line-height:18px;color:#101C34'>{left}</td>"
                                         f"<td align='right' valign='top' style='padding:9px 0 9px 6px;{'' if first else 'border-top:1px solid #DFE4EB;'}font-size:13px;font-weight:800;color:{rc};white-space:nowrap'>{right}</td></tr>")
def metric(num, lab, c=DK, note='', ic='doc'):
    return (f"<td width='33%' valign='top' style='padding:4px'><div style='background:#FFFFFF;border:1px solid #DBE2ED;border-radius:12px;padding:10px 6px;height:56px'>"
            f"{TB} height='56'><tr><td width='26' valign='middle'>{img(ic, 22)}</td><td valign='middle' style='padding-left:5px'>"
            f"<div style='font-size:24px;line-height:27px;font-weight:800;color:{c}'>{num}</div><div style='font-size:11px;line-height:13px;font-weight:700;color:#101C34'>{lab}</div>"
            + (f"<div style='font-size:9px;color:#647287;margin-top:1px'>{note}</div>" if note else '') + "</td></tr></table></div></td>")
def bar(p, h=10, c='#0C8E40'):
    p = max(0, min(100, p)); w = max(p, 2)
    return (f"{TB} style='border-collapse:separate'><tr><td width='{w}%' bgcolor='{c}' style='background:{c};height:{h}px;font-size:1px;line-height:{h}px;border-radius:{h}px 0 0 {h}px'>&nbsp;</td>"
            + (f"<td width='{100-w}%' bgcolor='#D4DCE9' style='background:#D4DCE9;height:{h}px;font-size:1px;line-height:{h}px;border-radius:0 {h}px {h}px 0'>&nbsp;</td>" if w < 100 else '') + "</tr></table>")
def h2(t): return f"<div style='font-size:21px;font-weight:800;color:{NV};margin:20px 0 9px'>{img('chart', 22, 'margin:-3px 6px 0 0')}{t}</div>"
def panel(title, sym, bg, bub, rows_html):
    return (f"<div style='background:{bg};border-radius:14px;padding:11px 9px 9px'>"
            f"<div style='font-size:15px;line-height:20px;font-weight:800;color:#101C34;margin:0 0 8px'>{img(sym, 22, 'margin:-3px 5px 0 0')}{title}</div>"
            f"<div style='background:#FFFFFF;border-radius:11px;padding:2px 9px'>{rows_html}</div></div>")
def tk(label, text): return (f"<tr><td valign='top' width='26' style='padding:6px 0'>{img('check', 19)}</td>"
                             f"<td style='padding:6px 0;font-size:15px;line-height:21px;color:#101C34'><b>{label}:</b> {text}</td></tr>")

# hero
hero = (f"<div style='background:#063462;background-image:linear-gradient(110deg,#061D38,#063462 70%,#0A2747);border-left:6px solid #81B4D8;padding:18px 18px 16px'>{TB}><tr><td valign='middle'>"
        f"<div style='font-size:16px;font-weight:800;color:#80C3F1'>Patrick's</div>"
        f"<div style='font-size:30px;line-height:33px;font-weight:800;color:#FFFFFF;letter-spacing:-.5px;margin:2px 0 10px'>SAT HELM Report</div>"
        f"<div style='font-size:15px;color:#FFFFFF'>{pretty(day)} &nbsp;|&nbsp; Goal: <b>1300</b><br>SAT Dec&nbsp;5 · <b>{left} days</b> left</div></td><td width='70' align='right' valign='middle'>{img('compass', 64, 'opacity:.55')}</td></tr></table></div>")
# plan
if pd:
    status = ("<span style='display:inline-block;background:#E7F5ED;color:#087638;border-radius:30px;font-size:13px;font-weight:700;padding:4px 11px;margin-top:5px'>Completed</span>" if finished
              else "<span style='display:inline-block;background:#FAE7E8;color:#B32428;border-radius:30px;font-size:13px;font-weight:700;padding:4px 10px;margin-top:5px;white-space:nowrap'>Not Completed</span>")
    plan = (f"<div style='border:1px solid #D9E1EE;border-radius:16px;padding:13px 12px;background:#F7F9FC'>{TB}><tr>"
            f"<td width='46%' valign='middle' style='border-right:1px solid #CBD4E1;padding-right:8px'>{TB}><tr><td width='40' valign='middle'>{img('plan', 34)}</td><td valign='middle' style='padding-left:6px'><div style='font-size:17px;font-weight:800;color:#101C34'>Yesterday's Plan</div>{status}</td></tr></table></td>"
            f"<td valign='middle' style='padding-left:12px'><div style='font-size:15px;color:#101C34'><span style='font-size:30px;font-weight:800;color:#071A35'>{pc}%</span> <b>Complete</b></div>"
            f"<div style='margin:6px 0'>{bar(pc, 10)}</div><div style='font-size:13px;color:#34435A'><b>{done} / {planned}</b> completed · <b>{right}</b> correct</div></td></tr></table></div>")
else: plan = ''

takes = []; WINS = []; coach = ''
if n or bn or R:
    hacc_d = round(100 * ok / n) if n else None
    tn, tok = n + bn, ok + bok; acc = round(100 * tok / tn) if tn else 0
    secs = round(sum(a.get('seconds') or 0 for a in F) / n) if n else 0
    if R: t0 = min(et(a['created_at']) for a in R); t1 = max(et(a['created_at']) for a in R); mins = round((t1 - t0).seconds / 60)
    else: mins = 0
    bwrong = bn - bok
    split = (f"<b>HELM</b> {len(Q)} questions · {ok} of {n} right first try" + (f" ({hacc_d}%)" if n else '')
             + (f" &nbsp;|&nbsp; <b>1500 Blueprint</b> {bn} questions · {bok} right first try ({round(100*bok/bn)}%)" if bn else " &nbsp;|&nbsp; <b>1500 Blueprint</b> none"))
    summary = (h2('Summary of the Day') + f"<div style='font-size:13px;color:#101C34;margin:-4px 0 7px'>All of his work: HELM + 1500 Blueprint</div>"
        f"<div style='background:#F0F3F9;border-radius:15px;padding:6px'>{TB}>"
        f"<tr>{metric(len(Q) + bn,'Questions Done', note=f'{tn} scored', ic='doc')}{metric(f'{acc}%','Right First Try', GRN if acc>=80 else OR, note=f'{tok} of {tn} scored', ic='target')}{metric(tn - tok,'Wrong', RD, note='scored', ic='xcirc')}</tr>"
        f"<tr>{metric(len(helped),'Used Help On', OR, note='HELM', ic='spark')}{metric(len(calc),'Used Calculator', note='HELM', ic='calc')}{metric(f'{secs}s','Time per Question', DK, note='HELM', ic='watch')}</tr></table></div>"
        f"<div style='font-size:13px;color:#101C34;margin-top:7px;line-height:19px'>{split}</div>"
        f"<div style='font-size:13px;color:{MUT};margin-top:4px'>{mins} minutes on HELM &nbsp;·&nbsp; {len(asks)} tutor question{'s' if len(asks)!=1 else ''} asked</div>")
    # Blueprint panel: every Blueprint question that day, by skill
    def bprow(i, k, v):
        w = v[0] - v[1]; diffs = collections.Counter(x['diff'] for x in BPD if x['skill'] == k)
        dl = ', '.join(f"{c} {({'E':'Easy','M':'Medium','H':'Hard'}).get(d, d)}" for d, c in diffs.items())
        left = f"<b>{html.escape(sn(nm(k)))}</b><div style='font-size:12px;color:#5B6C80;margin-top:2px'>{v[0]} question{'s' if v[0] != 1 else ''}{' · ' + dl if dl else ''}</div>"
        right = ((f"<span style='color:#00833E'>✓ {v[1]} right</span>" if v[1] else '') + ('<br>' if v[1] and w else '') + (f"<span style='color:#C21D1D'>✕ {w} wrong</span>" if w else ''))
        return item(left, right, '#101C34', i == 0)
    bprows = (''.join(bprow(i, k, v) for i, (k, v) in enumerate(sorted(BPK.items(), key=lambda kv: (kv[1][1] / kv[1][0], -kv[1][0]))))
              or (item(f"{bn} questions, {bok} right first try ({BPDAY['acc']}%) — the Blueprint report has no skill breakdown for this day", '', MUT, True) if bn else ''))
    bpanel = (f"<div style='margin-top:12px'>{panel(f'1500 Blueprint ({bn} questions · {bok} right · {bwrong} wrong)', 'target', '#EEF2FF', NAVY, TB + '>' + bprows + '</table>')}</div>") if bn else ''
    HN2 = {k: v for k, v in HN.items()}
    hrows = grouped([(k, Q[k]['first'], Q[k]['ok'], Q[k]['help'] - TOOLS) for k in helped])
    arows = grouped([(k, e['first'], e['ok'], None) for k, e in Q.items()])
    panels = (f"<div style='margin-top:18px'>{panel(f'Questions He Got Help On ({len(helped)})', 'okbub', '#E7F5ED', '#239D6C', TB + '>' + hrows + '</table>')}</div>"
              f"<div style='margin-top:12px'>{panel(f'Right &amp; Wrong by Skill ({len(Q)} questions · {len(wrong)} wrong)', 'nobub', '#FAE8E9', '#D83D37', TB + '>' + arows + '</table>')}</div>")
    # Tutor results (Allie, Nov 23): did he get the question right after asking, and how did he do on NEW questions of that skill afterwards (SAT rules: first try, no help)
    def tutor_after(m):
        qid = m.get('question_id'); qa = next((a for a in A if (a.get('question') or '').split(' ')[0] == qid), None)
        sk = qa.get('concept_id') if qa else None; t0 = m['created_at']
        rows = [a for a in A if a['created_at'] > t0 and (a.get('question') or '').split(' ')[0] == qid]
        res = ('✓ Right after tutor', '#00833E') if any(a['correct'] for a in rows) else (('✓ Already right', '#00833E') if qid in Q and Q[qid]['first'] else ('✕ Not solved yet', '#C21D1D'))
        nx = [a for a in SC if sk and a.get('concept_id') == sk and a['created_at'] > t0 and (a.get('question') or '').split(' ')[0] != qid]
        after = f"<div style='font-size:12px;color:#5B6C80;margin-top:3px'>{html.escape(nm(sk)) if sk else 'This skill'} since: <b style='color:#101C34'>{sum(a['correct'] for a in nx)} of {len(nx)}</b> new questions right, no help</div>" if nx else f"<div style='font-size:12px;color:#5B6C80;margin-top:3px'>No new {html.escape(nm(sk)) if sk else ''} questions since yet</div>"
        return res, after
    tg = collections.OrderedDict()
    for m in asks: tg.setdefault(m.get('question_id') or m['created_at'], []).append(m)
    trows = list(tg.items())
    def trow(i, k, ms):
        res, after = tutor_after(ms[0])
        left = (ql(ms[0]['question_id']) + '<br>' if ms[0].get('question_id') else '') + '<br>'.join('“' + html.escape(m['content'][:200]) + '”' for m in ms) + after
        return item(left, res[0], res[1], i == 0)
    tutor = (f"<div style='margin-top:12px'>{panel(f'What He Asked the Tutor ({len(trows)})', 'qbub', '#E9F2FC', '#24639E', TB + '>' + ''.join(trow(i, k, ms) for i, (k, ms) in enumerate(trows)) + '</table>')}</div>") if asks else ''
    by = collections.defaultdict(lambda: [0, 0, 0, 0])
    for a in F: v = by[a['concept_id']]; v[0] += 1; v[1] += a['correct']; v[2] += a.get('seconds') or 0; v[3] += 1
    for k, (bn_, bo_) in BPK.items(): v = by[k]; v[0] += bn_; v[1] += bo_  # Blueprint counts too (no time recorded)
    order = sorted(by.items(), key=lambda x: (x[1][1] / x[1][0], -x[1][0]))
    def srow(k, v, first):
        p = round(100 * v[1] / v[0]); c = GRN if p >= 80 else OR if p >= 60 else RD
        bt = '' if first else 'border-top:1px solid #DCE3EB;'
        return (f"<tr><td style='padding:9px 0;{bt}font-size:13px;line-height:16px;font-weight:700;color:#101C34'>{amp(sn(nm(k)))}</td>"
                f"<td width='26%' style='padding:9px 6px;{bt}'>{bar(p, 8, '#0C8E40' if p >= 80 else OR if p >= 60 else '#C21D1D')}</td>"
                f"<td width='40' align='right' style='padding:9px 0;{bt}font-size:12px;color:#101C34;white-space:nowrap'>{v[1]}/{v[0]}</td>"
                f"<td width='44' align='right' style='padding:9px 0;{bt}font-size:16px;font-weight:800;color:{c}'>{p}%</td></tr>")
    weak5 = [x for x in order if x[1][1] < x[1][0]][:5] or order[:5]
    perfect = [k for k, v in order if v[1] == v[0] and (k, v) not in weak5]
    skills = (h2('By Skill (Weakest First) · HELM + Blueprint') + TB + '>' + ''.join(srow(k, v, i == 0) for i, (k, v) in enumerate(weak5)) + '</table>'
              + (f"<div style='font-size:13px;color:#101C34;margin-top:8px'><b style='color:{GRN}'>100%:</b> " + ', '.join(amp(sn(nm(k))) for k in perfect) + "</div>" if perfect else ''))
    # ---- Trend (Allie, Nov 25): right-first-try % per day (SAT rules) so she can see if he is getting more right ----
    byd = collections.OrderedDict()
    for a in sorted(SC, key=lambda a: a['created_at']):
        dd = et(a['created_at']).strftime('%Y-%m-%d')
        if dd > day: continue
        v = byd.setdefault(dd, [0, 0, 0, 0]); v[0] += 1; v[1] += a['correct']
    for d0 in sorted({x['day'] for x in BP.get('daily', []) if not x.get('week')} | {x['day'] for x in BP.get('items', [])}):
        if '2026-11-22' <= d0 <= day:  # same window as HELM (HELM counts from Nov 22)
            bn_, bo_ = bp_day(d0); v = byd.setdefault(d0, [0, 0, 0, 0]); v[0] += bn_; v[1] += bo_; v[2] += bn_; v[3] += bo_
    byd = collections.OrderedDict(sorted(byd.items()))
    tdays = [(d, v) for d, v in byd.items() if v[0] >= 5][-6:]
    def trow_d(i, d, v):
        p = round(100 * v[1] / v[0]); bt = '' if i == 0 else 'border-top:1px solid #DCE3EB;'
        c = '#0C8E40' if p >= 80 else OR if p >= 60 else '#C21D1D'
        return (f"<tr><td width='70' style='padding:8px 0;{bt}font-size:13px;font-weight:{800 if d == day else 600};color:#101C34'>{datetime.date.fromisoformat(d).strftime('%a %-m/%-d')}<div style='font-size:10px;font-weight:600;color:#5B6C80;white-space:nowrap'>{('HELM ' + str(v[1]-v[3]) + '/' + str(v[0]-v[2]) + ' · ' if v[0]-v[2] else '') + 'BP ' + str(v[3]) + '/' + str(v[2]) if v[2] else ''}</div></td>"
                f"<td style='padding:8px 6px;{bt}'>{bar(p, 8, c)}</td><td width='44' align='right' style='padding:8px 0;{bt}font-size:12px;color:#101C34'>{v[1]}/{v[0]}</td>"
                f"<td width='44' align='right' style='padding:8px 0;{bt}font-size:16px;font-weight:800;color:{c}'>{p}%</td></tr>")
    trend = ''
    if len(tdays) >= 2:
        ps = [round(100 * v[1] / v[0]) for _, v in tdays]; dlt = ps[-1] - ps[-2]
        arrow = (f"<span style='color:{GRN}'>▲ up {dlt} points</span>" if dlt > 0 else f"<span style='color:#C21D1D'>▼ down {-dlt} points</span>" if dlt < 0 else "<span>no change</span>")
        sk_tr = []
        for k in sorted({a['concept_id'] for a in F} | set(BPK)):
            bef = [a['correct'] for a in SC if a.get('concept_id') == k and et(a['created_at']).strftime('%Y-%m-%d') < day]
            bef += [i['ok'] for i in BP.get('items', []) if i.get('skill') == k and '2026-11-22' <= i.get('day', '') < day]
            now = [a['correct'] for a in F if a.get('concept_id') == k] + [i['ok'] for i in BPD if i['skill'] == k]
            if len(bef) >= 3 and now:
                pb, pn = round(100 * sum(bef) / len(bef)), round(100 * sum(now) / len(now))
                sk_tr.append(f"{amp(sn(nm(k)))}: {pb}% before → <b style='color:{GRN if pn > pb else '#C21D1D' if pn < pb else '#101C34'}'>{pn}%</b>")
        trend = (h2('Trend · Right on First Try') + f"<div style='font-size:14px;color:#101C34;margin:-4px 0 6px'>{pretty(day)} vs. his last practice day: <b>{arrow}</b></div>"
                 + TB + '>' + ''.join(trow_d(i, d, v) for i, (d, v) in enumerate(tdays)) + '</table>'
                 + (f"<div style='font-size:13px;color:#101C34;margin-top:8px;line-height:20px'>{'<br>'.join(sk_tr)}</div>" if sk_tr else '')
                 + f"<div style='font-size:11px;color:{MUT};margin-top:6px'>HELM + 1500 Blueprint together (BP = Blueprint). SAT rules: first answer only, no help. Days with fewer than 5 questions are left out.</div>")
        takes.insert(0, tk('Trend', f"{ps[-1]}% right on first try, {'up' if dlt > 0 else 'down' if dlt < 0 else 'same as'} {abs(dlt) if dlt else ''}{' points from' if dlt else ''} {ps[-2]}% last practice day"))
    # ---- Follow-ups ("Prove it") (Allie, Nov 25): how many were added, did he get them, did he use help on them ----
    fu = collections.OrderedDict(); pl = collections.OrderedDict()
    for a in sorted(R, key=lambda a: a['created_at']):
        qid = a['question'].split(' ')[0]; part = a.get('part') or ''
        m = re.search(r'prove it (\d)', part); tgt = fu if m else pl
        e = tgt.setdefault(qid, {'first': None, 'ok': False, 'help': set(), 'k': int(m.group(1)) if m else 0, 'sk': a.get('concept_id')})
        if e['first'] is None: e['first'] = a['correct']
        e['ok'] = e['ok'] or a['correct']
        hm = re.search(r'help ([\w+]+)', part)
        if hm: e['help'] |= set(hm.group(1).split('+')) - TOOLS
        if 'coached' in part: e['help'].add('show')
    for m in asks:
        if m.get('question_id') in fu: fu[m['question_id']]['help'].add('tutor')
    follow = ''
    if fu:
        f1 = sum(1 for e in fu.values() if e['first']); fh = [k for k, e in fu.items() if e['help']]
        p1 = sum(1 for e in pl.values() if e['first']); fp, pp = round(100 * f1 / len(fu)), round(100 * p1 / len(pl)) if pl else 0
        cnt = collections.Counter(e['sk'] for e in fu.values())
        frows = grouped([(k, e['first'], e['ok'], e['help']) for k, e in fu.items()])
        follow = (f"<div style='margin-top:12px'>{panel(f'Follow-Up Questions Added ({len(fu)})', 'spark', '#FFF4E5', OR, TB + '>' + frows + '</table>')}</div>"
                  f"<div style='font-size:13px;color:#101C34;margin-top:7px;line-height:19px'>Added on top of the plan after a miss or help: "
                  + ', '.join(f"{amp(sn(nm(k)))} {v}" for k, v in cnt.items())
                  + f".<br>Right on first try: <b>{f1} of {len(fu)} ({fp}%)</b> on follow-ups vs. <b>{p1} of {len(pl)} ({pp}%)</b> on planned questions."
                  + f"<br>Help used on follow-ups: <b>{len(fh) if fh else 'none'}</b>{' (' + bycount(fh) + ')' if fh else ' — he did them on his own'}.</div>")
        takes.insert(1 if trend else 0, tk('Follow-ups', f"{len(fu)} added, {f1} right on first try ({fp}%), help on {len(fh) if fh else 'none'}"))
    # ---- Category breakdown (Allie, Nov 25): planned vs. first pass vs. follow-ups, change, test weight, SAT + Blueprint vs. today, insights ----
    SAT_OFF = [('Sep 12', {'alg': '550–600', 'adv': '550–600', 'psda': '470–540', 'geo': '420–460', 'ii': '490–540', 'cs': '490–540', 'eoi': '490–540', 'sec': '490–540'}),
               ('Oct 3', {'alg': '470–540', 'adv': '550–600', 'psda': '550–600', 'geo': '470–540', 'ii': '420–480', 'cs': '490–540', 'eoi': '200–360', 'sec': '420–480'}),
               ('Nov 7', {'alg': '550–600', 'adv': '470–540', 'psda': '420–460', 'geo': '610–670', 'ii': '420–480', 'cs': '420–480', 'eoi': '550–600', 'sec': '490–540'})]
    DOMK = {'Algebra': 'alg', 'Advanced Math': 'adv', 'Problem-Solving and Data Analysis': 'psda', 'Geometry and Trigonometry': 'geo', 'Information and Ideas': 'ii',
            'Craft and Structure': 'cs', 'Expression of Ideas': 'eoi', 'Standard English Conventions': 'sec'}
    def dpct(band): a, _, z = band.partition('–'); return round(((int(a) + int(z or a)) / 2 - 200) / 6)
    pskills = {x['skill']: x for x in P.get('skills', [])}
    mix = dict((k, n) for k, n, *_ in (pd or {}).get('mix', []))
    qrows = collections.OrderedDict()
    for a in sorted(R, key=lambda a: a['created_at']):
        qid = a['question'].split(' ')[0]; part = a.get('part') or ''
        e = qrows.setdefault(qid, {'sk': a.get('concept_id'), 'fu': bool(re.search(r'prove it \d', part)), 'first': a['correct'], 'ok': False, 'sec': a.get('seconds') or 0,
                                   'kind': kind((a.get('question') or '').split(' ', 1)[-1])})
        e['ok'] = e['ok'] or a['correct']
    cats = [k for k in list(mix) + [e['sk'] for e in qrows.values()] if any(e['sk'] == k for e in qrows.values())]
    cats = list(dict.fromkeys(cats + [k for k in mix if k in BPK] + list(BPK)))
    def pct(a, b): return round(100 * a / b) if b else None
    def ln(lab, val): return f"<tr><td style='padding:6px 0;border-top:1px solid #DCE3EB;font-size:13px;color:#34435A'>{lab}</td><td align='right' style='padding:6px 0;border-top:1px solid #DCE3EB;font-size:14px;color:#101C34'>{val}</td></tr>"
    def chg(d): return '—' if d is None else (f"<b style='color:{GRN}'>▲ +{d} pts</b>" if d > 0 else f"<b style='color:#C21D1D'>▼ {d} pts</b>" if d < 0 else '<b>no change</b>')
    cards = ''
    for k in cats:
        ps = pskills.get(k, {}); sec_ = SK.get(k, {}).get('sec'); N = 44 if sec_ == 'Math' else 54; share = ps.get('share') or 0; nq = round(share / 100 * N)
        fp = [e for e in qrows.values() if e['sk'] == k and not e['fu']]; fu_ = [e for e in qrows.values() if e['sk'] == k and e['fu']]
        fpr, fur = sum(e['first'] for e in fp), sum(e['first'] for e in fu_); pf, pu = pct(fpr, len(fp)), pct(fur, len(fu_))
        dom = SK.get(k, {}).get('dom') or ''; dk = DOMK.get(dom)
        sat = ' · '.join(f"{lab} {dpct(d[dk])}%" for lab, d in SAT_OFF if dk and d.get(dk)) or '—'
        bp = bp_before(k); bpp = pct(bp[1], bp[0]) if bp else None; bpt = BPK.get(k)
        before = [a for a in SC if a.get('concept_id') == k and et(a['created_at']).strftime('%Y-%m-%d') < day]; hb = pct(sum(a['correct'] for a in before), len(before))
        fk = [a for a in F if a.get('concept_id') == k]  # SAT rules: first answer only, no help
        today = pct(sum(a['correct'] for a in fk) + (bpt[1] if bpt else 0), len(fk) + (bpt[0] if bpt else 0))
        # insights by kind of question
        kk = collections.OrderedDict()
        for e in fp: kk.setdefault(e['kind'], [[0, 0], [0, 0]])[0][0] += 1; kk[e['kind']][0][1] += e['first']
        for e in fu_: kk.setdefault(e['kind'], [[0, 0], [0, 0]])[1][0] += 1; kk[e['kind']][1][1] += e['first']
        ins = []
        hard = [(lab, v) for lab, v in kk.items() if lab != 'other' and v[0][0] and v[0][1] / v[0][0] < .5]
        if hard: ins.append('Struggled at first with ' + '; '.join(f"{lab} ({v[0][1]} of {v[0][0]} right)" for lab, v in hard[:3]) + '.')
        better = [(lab, v) for lab, v in kk.items() if lab != 'other' and v[1][0] and v[1][1] / v[1][0] >= .6 and (not v[0][0] or v[1][1] / v[1][0] > v[0][1] / v[0][0])]
        if better: ins.append('Improved on ' + '; '.join(f"{lab} ({v[0][1]}/{v[0][0]} → {v[1][1]}/{v[1][0]})" if v[0][0] else f"{lab} ({v[1][1]}/{v[1][0]} on follow-ups)" for lab, v in better[:3]) + '.')
        still = [(lab, v) for lab, v in kk.items() if lab != 'other' and v[1][0] and v[1][1] / v[1][0] < .6]
        if still: ins.append('Still shaky: ' + '; '.join(f"{lab} ({v[1][1]} of {v[1][0]} on follow-ups)" for lab, v in still[:3]) + '.')
        if fp and fu_:
            t1, t2 = round(sum(e['sec'] for e in fp) / len(fp)), round(sum(e['sec'] for e in fu_) / len(fu_))
            if abs(t1 - t2) >= 10: ins.append(f"{'Faster' if t2 < t1 else 'Slower'} on follow-ups: {t1}s → {t2}s per question.")
        if hb is not None and today is not None and today - hb >= 10: ins.append(f"Yesterday ({today}%, HELM + Blueprint) was well above his HELM average before that ({hb}%) in this category.")
        # What this category is worth (Allie, Nov 25): baseline = his best official SAT level in this domain (superscore rule); goal level for 1300 ≈ 75% right
        ppq = 600 / N; bestp = max((dpct(d[dk]) for _, d in SAT_OFF if dk and d.get(dk)), default=None)
        base_r = round((bestp if bestp is not None else (bpp or 50)) / 100 * nq); goal_r = min(nq, -(-75 * nq // 100)); gain_q = max(0, goal_r - base_r); gain = round(gain_q * ppq)
        worth = (f"Keep going: getting to the 1300 level here (<b>{goal_r} of {nq}</b> right, up from about {base_r} at his best SAT) adds about <b style='color:{GRN}'>+{gain} points</b> to his {'Math' if N == 44 else 'R&amp;W'} score."
                 if gain else f"He is already at the 1300 level here ({base_r} of {nq}). Keep it there.")
        WINS.append({'k': k, 'today': today, 'bp': bpp, 'hb': hb, 'gain': gain, 'goal_r': goal_r, 'nq': nq, 'sec': 'Math' if N == 44 else 'Reading & Writing', 'pf': pf, 'pu': pu, 'bpn': bp[0] if bp else 0, 'tn': len(fk) + (bpt[0] if bpt else 0), 'tbp': bool(bpt)})
        cards += (f"<div style='margin-top:12px;border:1px solid #D9E1EE;border-radius:14px;padding:11px 12px;background:#FFFFFF'>"
                  f"<div style='font-size:16px;font-weight:800;color:#101C34'>{amp(nm(k))}</div>"
                  f"<div style='font-size:12px;color:{MUT};margin:2px 0 6px'>{html.escape(dom)} · about <b>{share:g}%</b> of the {'Math' if N == 44 else 'Reading &amp; Writing'} section ≈ <b>{nq} of {N}</b> questions on the test</div>"
                  f"{TB}>"
                  + ln('Planned', f"<b>{mix.get(k, 0)}</b>")
                  + ln('First pass (did / right first try)', f"<b>{len(fp)}</b> · {fpr} right" + (f" (<b>{pf}%</b>)" if pf is not None else ''))
                  + ln('Follow-ups added (right first try)', f"<b>{len(fu_)}</b> · {fur} right" + (f" (<b>{pu}%</b>)" if pu is not None else ''))
                  + ln('Change: follow-ups vs. first pass', chg(pu - pf) if pf is not None and pu is not None else '—')
                  + ln('1500 Blueprint that day (right first try)', f"<b>{bpt[0]}</b> · {bpt[1]} right (<b>{pct(bpt[1], bpt[0])}%</b>)" if bpt else '—')
                  + ln('Overall that day, HELM + Blueprint (first try)', f"<b>{today}%</b>" if today is not None else '—')
                  + ln('HELM before that day', f"{hb}% ({len(before)} q)" if hb is not None else '—')
                  + ln('Blueprint before that day', f"{bpp}% ({bp[0]} q)" if bp else '—')
                  + ln(f"Official SAT ({html.escape(dom)} score band)", sat)
                  + "</table>"
                  + f"<div style='margin-top:8px;background:#E7F5ED;border-radius:10px;padding:8px 10px;font-size:13px;line-height:19px;color:#101C34'>🎯 {worth}</div>"
                  + (f"<div style='margin-top:8px;background:#F7F9FC;border-radius:10px;padding:8px 10px;font-size:13px;line-height:19px;color:#101C34'><b>Insights</b><br>" + '<br>'.join('• ' + html.escape(x) for x in ins) + "</div>" if ins else '')
                  + "</div>")
    untouched = [k for k in mix if k not in cats]
    catsec = (h2('By Category · Planned vs. Follow-Ups') + cards
              + (f"<div style='font-size:13px;color:#101C34;margin-top:10px'><b>Planned but not reached:</b> " + ', '.join(f"{amp(sn(nm(k)))} ({mix[k]})" for k in untouched) + "</div>" if untouched else '')
              + f"<div style='font-size:11px;color:{MUT};margin-top:6px'>Test share = this category's share of its SAT section (44 Math / 54 Reading &amp; Writing questions). Official SAT % is estimated from the College Board score band for the whole domain, not just this category.</div>") if cats else ''
    # ---- Words of encouragement for Patrick (Allie, Nov 25): honest, based on the real numbers ----
    up = [w for w in WINS if w['today'] is not None and ((w['bp'] is not None and w['today'] > w['bp']) or (w['pf'] is not None and w['pu'] is not None and w['pu'] > w['pf']))]
    lines = []
    tps = [round(100 * v[1] / v[0]) for _, v in tdays]
    tr_up = len(tps) >= 2 and tps[-1] > tps[-2]
    if tr_up or up:
        lines.append("With all of your hard work, this is really paying off. <b>Good job!</b>")
    else:
        lines.append("Tough questions yesterday, and you kept working through them. That is exactly how scores go up. <b>Keep going!</b>")
    if tr_up: lines.append(f"You got <b>{tps[-1]}%</b> right on the first try, up <b>{tps[-1]-tps[-2]} points</b> from your last practice day.")
    for w in up[:2]:
        # Allie, Nov 29: say plainly that the Blueprint number is his average BEFORE the report day, and show how many questions each number is based on
        frm = (f"his Blueprint average before yesterday ({w['bp']}%, {w['bpn']} questions)" if w['bp'] is not None and w['today'] > w['bp']
               else f"{w['pf']}% on your first pass")
        to = (f"{w['today']}% yesterday on {'HELM + Blueprint' if w['tbp'] else 'HELM'} ({w['tn']} question{'' if w['tn'] == 1 else 's'})" if w['bp'] is not None and w['today'] > w['bp']
              else f"{w['pu']}% on the follow-ups")
        lines.append(f"<b>{amp(nm(w['k']))}</b>: from {frm} to <b>{to}</b>.")
    # Dec 3 fix: the total must add up only the categories named in the sentence (it used to add every category, e.g. +396)
    gw = [w for w in WINS if w['gain']]
    tot = sum(w['gain'] for w in gw[:3])
    if gw:
        lines.append("Keep going and your score will lift: " + '; '.join(f"getting {amp(nm(w['k']))} to the 1300 level ({w['goal_r']} of {w['nq']} on the test) is worth about <b>+{w['gain']} points</b>" for w in gw[:3])
                     + (f" — about <b>+{tot} points</b> from {'these two' if len(gw[:3]) == 2 else 'these three'} together toward your 1300 goal." if len(gw) > 1 else " toward your 1300 goal."))
    coach = (f"<div style='margin:12px 0 0;border-radius:14px;padding:13px 14px;background:#E7F5ED;border-left:6px solid #0C8E40'>"
             f"<div style='font-size:17px;font-weight:800;color:#087638;margin-bottom:4px'>💪 Patrick, great work</div>"
             f"<div style='font-size:15px;line-height:22px;color:#101C34'>{'<br>'.join(lines)}</div></div>")
    timed = [x for x in by.items() if x[1][3]]
    slow = max(timed, key=lambda x: x[1][2] / x[1][3]) if timed else None
    if by: takes += [tk('Weakest skill', f"{amp(sn(nm(order[0][0])))} ({round(100*order[0][1][1]/order[0][1][0])}%)"),
             tk('Slowest skill', f"{amp(sn(nm(slow[0])))} (~{round(slow[1][2]/slow[1][3])}s/question on HELM)" if slow else '—'),
             tk('Speed', f"{secs}s/question on HELM (SAT pace: 70–95s)")]
    if stuck: takes.append(tk('Review next', f"{len(stuck)} missed question{'s' if len(stuck)!=1 else ''} not fixed yet: " + bycount(stuck)))
    if pd and not finished: takes.append(tk('Plan', f"{planned - done} of {planned} planned questions still left"))
    if calc: takes.append(tk('Calculator', 'Desmos on ' + bycount(calc)))
    if bn: takes.insert(0, tk('1500 Blueprint', f"{bn} questions, {bok} right first try ({round(100*bok/bn)}%)" + (': ' + ', '.join(f"{amp(sn(nm(k)))} {v[1]}/{v[0]}" for k, v in BPK.items()) if BPK else '')))
    takes.insert(0, tk('All work', f"{len(Q) + bn} questions done (HELM {len(Q)} + Blueprint {bn}); {tn} scored under SAT rules (first try, new question, no help), {tok} of {tn} right ({acc}%)"))
    day_html = coach + plan + summary + bpanel + trend + catsec + (panels if Q else '') + follow + tutor + (skills if by else '')
else:
    takes = [tk('No work', f"No HELM questions on {pretty(day)}")]
    day_html = plan

# ---- Marked for review (Allie, Nov 30): every question he marked, by day; each one brings 2 new same-kind questions into the next day ----
try: MK = [m for m in (rpc('planner_marked') or {}).values() if m and not m.get('off')]
except Exception: MK = []
MK.sort(key=lambda m: (m.get('date', ''), m.get('ts', 0)))
mk_day = [m for m in MK if m.get('date') == day]
if MK:
    def mrow(i, m):
        qid = m['id']; lab = short_q(qid) if qid in QI else sn(nm(m.get('skill', '')))
        sub = snip(qid)
        left = (f"<a href='{SITE}#/look/{qid}' style='color:#101C34;text-decoration:none;font-weight:700'>{html.escape(lab)}</a>"
                + (f"<div style='font-size:12px;line-height:16px;color:#5B6C80;margin-top:2px'>{html.escape(sub)}</div>" if sub else ''))
        return item(left, html.escape(pretty(m['date'])) if m.get('date') else '', '#5B6C80', i == 0)
    day_html += (f"<div style='margin-top:12px'>{panel(f'Marked for Review ({len(MK)})', 'check', '#FFF8DB', '#A16207', TB + '>' + ''.join(mrow(i, m) for i, m in enumerate(MK)) + '</table>')}</div>"
                 "<div style='font-size:12px;color:#5B6C80;margin:4px 2px 0'>Each marked question adds 2 new questions of the same kind to his next practice day.</div>")
    takes.append(tk('Marked for review', (f"{len(mk_day)} marked yesterday" + (': ' + ', '.join(html.escape(sn(nm(m.get('skill','')))) for m in mk_day) if mk_day else '') + f" · {len(MK)} marked in all")))

# overall + tomorrow inside takeaways
AF = SC
hacc = round(100*sum(a['correct'] for a in AF)/len(AF)) if AF else 0
bpn = sum(x['n'] for x in BP['daily']); bacc = round(100*sum(x['n']*x['acc']/100 for x in BP['daily'])/bpn) if bpn else 0
takes.append(tk('Overall', f"HELM {len(AF)} questions at {hacc}% · Blueprint {bpn} at {bacc}% · Best SAT 1050 (goal 1300)"))
nd = next((d for d in P['days'] if d['date'] == nxt), None)
if nd: takes.append(tk('Tomorrow', f"{nd.get('n_questions','?')} questions: " + amp(', '.join(sn(nm(k)) for k in nd.get('learn', []))) + (' + review' if nd.get('focus_names') else '')))
takeaway = (f"<div style='margin-top:20px;border-radius:15px;padding:14px 14px 10px;background:#E9F2FC'><div style='font-size:21px;font-weight:800;color:{NV};margin:0 0 6px'>{img('tgt', 24, 'margin:-3px 6px 0 0')}Key Takeaways</div>"
            f"{TB}>{''.join(takes)}</table></div>")
btn = f"<div style='text-align:center;margin:18px 0 6px'><a href='{SITE}#/stats' style='display:inline-block;background:#063462;color:#FFFFFF;text-decoration:none;font-weight:700;font-size:15px;padding:13px 24px;border-radius:10px'>Open the Stats dashboard</a></div>"
foot = f"<div style='text-align:center;color:#66778B;font-size:12px;padding:10px 0 16px'>SAT HELM • Daily progress report • {D0.strftime('%B %-d')}<br>Tap a question to open it in practice mode (nothing is saved).</div>"
H = (f"<div style='{FA};color:#101C34;max-width:600px;margin:0 auto;-webkit-text-size-adjust:100%'>{banner}{hero}"
     f"<div style='padding:12px 10px 0'>{day_html}{takeaway}{btn}{foot}</div></div>")
import emailsafe
# Dec 3 fix: declare UTF-8 and write every non-ASCII character as an HTML entity, so emojis, dots and dashes
# show correctly whether the report is sent inline or as an attached .html file (no more "Ã‚Â·" / "ðŸ" garble)
def compact(h):
    """Dec 3: keep the email small enough to send INSIDE the email (not as an attachment) and under Gmail's ~100 KB clip.
    Every inline style used 3+ times becomes a short class in one <style> block (Gmail, Apple Mail and iOS support this)."""
    cnt = collections.Counter(re.findall(r"style='([^']*)'", h))
    keep = [st for st, n in cnt.most_common() if n >= 2 and len(st) >= 12]
    names = {st: 'c%d' % i for i, st in enumerate(keep)}
    h = re.sub(r"style='([^']*)'", lambda m: f"class='{names[m.group(1)]}'" if m.group(1) in names else m.group(0), h)
    h = re.sub(r"(class='c\d+') (class='(c\d+)')", lambda m: m.group(1)[:-1] + ' ' + m.group(3) + "'", h)
    css = ''.join('.%s{%s}' % (names[st], st.strip(';').replace(';;', ';')) for st in keep)
    h = h.replace(" role='presentation'", '').replace(" border='0'", '')
    return css, h
CSS, BODY = compact(emailsafe.fix(H))
OUT = ("<!DOCTYPE html><html><head><meta charset='utf-8'><meta http-equiv='Content-Type' content='text/html; charset=utf-8'>"
       "<meta name='viewport' content='width=device-width,initial-scale=1'><title>Patrick's SAT HELM Report</title><style>" + CSS + "</style></head>"
       "<body style='margin:0;padding:0;background:#ffffff'>" + BODY + "</body></html>")
OUT = OUT.replace('</tr>', '</tr>\n').replace('</style>', '</style>\n')  # short lines so the sender can read the whole file; no visual change
sys.stdout.write(OUT.encode('ascii', 'xmlcharrefreplace').decode('ascii') + "\n")
