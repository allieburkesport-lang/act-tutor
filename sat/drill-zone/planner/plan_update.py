#!/usr/bin/env python3
"""Patrick's SAT daily plan (to Sat Dec 5, 2026).
Reads his answers from Supabase + blueprint.json, re-works future days, writes
../plan.json (used by the dashboard) and plan_artifact.html (the pinned plan page).
Run: python3 plan_update.py   (no arguments; safe to re-run any time)"""
import json, os, re, datetime, urllib.request, collections, html
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); DZ = os.path.dirname(HERE)
SITE = 'https://allieburkesport-lang.github.io/act-tutor/sat/drill-zone/'
NEW = 'https://allieburkesport-lang.github.io/act-tutor/sat/prep/'   # the new site (Nov 21); all plan links go here
SB = 'https://wsoevgmculmcnxymivbp.supabase.co/rest/v1/answers'
KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Indzb2V2Z21jdWxtY254eW1pdmJwIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTQ3OTIwMTAsImV4cCI6MjExMDM2ODAxMH0.wl408Zf5rJjh-uhPbPuykvUtETHinQXQdttAJPvn1Jk'
TZ = ZoneInfo('America/New_York')
TEST = datetime.date(2026, 12, 5)

# Every SAT concept -> the Drill Zone lessons that teach it
LESSONS = {'lin1':['m1','m4'],'lin2':['t1'],'linf':['t1','a3'],'sys':['a2'],'ineq':['a5'],'equiv':['t2'],'nleq':['a1','a4'],'nlf':['t2','a1','a3'],
 'ratio':['a6'],'pct':['m2'],'data1':['d1'],'data2':['d3'],'prob':['d2'],'infer':['m2'],'claims':['d3'],'area':['t3','e1'],'lat':['e2'],'trig':['t3'],'circ':['t3'],
 'wic':['r1'],'tsp':['r5'],'cross':['r5'],'cid':['r2'],'coe':['r4'],'inf':['r3'],'bound':['s1','s2','s4'],'fss':['s3','s5','g1','g2','g3'],'trans':['s6'],'syn':['r6']}
LTITLE = {'s1':'Sentences','s2':'No wall','s3':'Apostrophes','s4':'Pairs','s5':'Subject X-ray','s6':'CARE transitions','r1':'Words in context','r2':'Main idea','r3':'Inferences','r4':'Evidence','r5':'Purpose + two texts','r6':'Notes questions',
 'm1':'Define FIND','m2':'Trap words','m4':'Verify','t1':'Lines and slope','t2':'Exponents','t3':'Circles, volume, trig','a1':'Quadratics','a2':'Systems','a3':'Functions','a4':'Absolute value','a5':'Inequalities','a6':'Ratios and units','d1':'Mean and median','d2':'Probability','d3':'Scatterplots','e1':'Similar shapes','e2':'Angles','g1':'Modifiers','g2':'Lists','g3':'Verb tense'}
# % of its section on the SAT, per question type (Nov 21, 2026 research; College Board publishes only domain counts):
#  Math = Sigma Prep count of all 8 official Bluebook practice tests (PT 4-11, 528 questions, College Board's own skill labels)
#  Reading & Writing = The Test Advantage count of 57 real test forms (Jun 2023 - Dec 2025), share of 54
SHARE = {'wic':15.7,'tsp':8.7,'cross':2.0,'cid':4.3,'coe':13.5,'inf':10.2,'bound':12.4,'fss':9.4,'syn':13.1,'trans':10.7,'lin1':6.1,'lin2':7.0,'linf':10.5,'sys':7.0,'ineq':4.1,'equiv':5.5,'nleq':10.0,'nlf':16.8,'ratio':3.6,'pct':3.6,'data1':4.1,'data2':3.6,'prob':1.8,'infer':0.9,'claims':0.2,'area':4.1,'lat':5.0,'trig':3.4,'circ':3.4}
# Base schedule (Allie approved the dashboard plan on Nov 19; Nov 20 rebuilt as concept + drills + cumulative review)
# kind: learn | test | off | light | weak | final | sat
BASE = [
 ('2026-11-19','learn',['nlf','nleq','fss'],"Nonlinear functions + quadratics + grammar forms"),
 ('2026-11-20','learn',['trig','circ','trans'],""),
 ('2026-11-21','learn',['nleq','prob','cid'],"Drills today instead of Practice Test 3 (Allie, Nov 21)"),
 ('2026-11-22','learn',['ratio','pct','bound'],""),
 ('2026-11-23','learn',['linf','lin2','wic'],""),
 # ---- FOCUS PLAN TO 1300 (Allie, Nov 23): from Nov 24 only the 8 biggest, most learnable point-winners. Nothing else is taught or reviewed.
 ('2026-11-24','learn',['nlf','bound','syn'],"Focus plan to 1300 · round 1"),
 ('2026-11-25','learn',['linf','fss','trans'],"Focus plan to 1300 · round 1"),
 ('2026-11-26','learn',[],"Full day (Allie, Nov 26): 2-2.5 hours"),
 ('2026-11-27','learn',[],"Full day (Allie, Nov 26): 2-2.5 hours"),
 ('2026-11-28','learn',[],"Regular questions (no practice test)."),  # Allie, Nov 28-29: no practice test Saturday; regular set, reopened Sunday
 ('2026-11-29','learn',['nleq','lin2','bound','syn'],"Focus plan to 1300 · round 2"),
 ('2026-11-30','learn',['nlf','linf','fss','trans'],"Focus plan to 1300 · round 2"),
 ('2026-12-01','weak',[],"Focus skills he is weakest in right now · Also: download the exam in Bluebook and charge the laptop"),
 ('2026-12-02','weak',[],"Bluebook Practice Test 4: full test, timed, in the Bluebook app (the one official test he has never seen). Upload the score report and a follow-up set is added the same day."),  # Allie, Dec 1
 ('2026-12-03','weak',[],"Focus skills + mixed set at SAT pace"),
 ('2026-12-04','light',[],"Taper (Allie, Dec 3): under 1 hour, even Easy/Medium/Hard split · pack the bag, early bed"),
 ('2026-12-05','sat',[],"SAT · check in by 7:45 AM"),
]
FOCUS = ['nlf', 'linf', 'nleq', 'lin2', 'bound', 'fss', 'trans', 'syn', 'wic']   # + Words in context (Allie, Nov 23)   # 4 Math + 4 Reading & Writing (Allie, Nov 23)
FOCUS_FROM = datetime.date(2026, 11, 24)
MATH = {'lin1','lin2','linf','sys','ineq','equiv','nleq','nlf','ratio','pct','data1','data2','prob','infer','claims','area','lat','trig','circ'}


# ---- FOCUS SET (Allie, Nov 23): from Nov 23 every study day is ONE set built from where the points are.
# Priority of a category = questions on the real SAT x share he currently misses (= questions he'd lose on test day).
# Math 30 / R&W 20 (light days half). The top 6 categories per section get blocks sized by priority^1.3; the next ones rotate
# (3 Math + 1 R&W a day). Each category is served as one block, all in a row. Re-ranked every night from his latest accuracy.
GAP_FROM = datetime.date(2026, 11, 23)
SECQ = {'Math': 44, 'English': 54}
def gap_mix(accp, dd, light=False):
    """accp(skill) -> fraction right (0-1) or None. Returns [[skill, n, 'core'|'rotation'], ...] in serving order."""
    out = []; idx = (dd - GAP_FROM).days
    # Allie, Nov 26: at least 2-2.5 hours a day until the test -> 45 Math + 30 R&W (his pace: ~75 s Math, ~50 s R&W, plus follow-ups and reading the help)
    for sec, total, rot_n in (('Math', 45, 3), ('English', 30, 1)):
        if light: total, rot_n = total // 2, (1 if sec == 'Math' else 0)
        sk = [s for s in SHARE if (s in MATH) == (sec == 'Math')]
        miss = {}
        for s in sk:
            a = accp(s); a = 0.5 if a is None else a
            miss[s] = SHARE[s] / 100 * SECQ[sec] * (1 - a)
        ranked = sorted(sk, key=lambda s: -miss[s])
        core, rest = ranked[:6], [s for s in ranked[6:] if miss[s] >= 0.6]
        slots = total - rot_n
        w = {s: miss[s] ** 1.3 for s in core}; W = sum(w.values())
        raw = {s: slots * w[s] / W for s in core}; n = {s: max(1, int(raw[s])) for s in core}
        for s in sorted(core, key=lambda s: -(raw[s] - int(raw[s]))):
            if sum(n.values()) >= slots: break
            n[s] += 1
        while sum(n.values()) > slots: m = max(core, key=lambda s: n[s]); n[m] -= 1
        out += [[s, n[s], 'core'] for s in core]
        if rest and rot_n:
            st = (idx * rot_n) % len(rest)
            out += [[s, 1, 'rotation'] for s in (rest[st:] + rest[:st])[:rot_n]]
    return out

# Allie, Nov 30: every study day must cover his biggest point-losers (minimums) and spend little on topics he already
# does fine in (caps). Total stays the same: extra questions come from capped topics, then rotation topics, then the
# biggest other topic in the same section that is above its minimum.
MIX_MIN = {'nlf': 6, 'linf': 5, 'nleq': 5, 'wic': 5, 'bound': 5, 'syn': 4, 'fss': 4, 'coe': 4, 'inf': 4, 'trans': 4}
MIX_CAP = {'lin1': 2, 'sys': 2, 'lat': 1}
# Allie, Dec 1: every category that is not "Strong" on ALL data (HELM + Blueprint, under 70%) gets at least 2 questions a day,
# so no weak category goes a day with nothing planned (e.g. Lines, angles and triangles at 67%).
COVER_MIN, COVER_BELOW = 2, 0.70
def rebalance(mix, accp=None):
    n = collections.OrderedDict((s, c) for s, c, _ in mix); typ = {s: t for s, _, t in mix}
    mins = dict(MIX_MIN)
    if accp:
        for s in SHARE:
            a = accp(s)
            if a is not None and a < COVER_BELOW and SHARE[s] >= 2 and mins.get(s, 0) < COVER_MIN: mins[s] = COVER_MIN   # tiny categories (under 2% of the test) excluded
    need = [(s, mins[s] - n.get(s, 0)) for s in mins if n.get(s, 0) < mins[s]]
    def take():
        for s in list(n):
            if s in MIX_CAP and n[s] > max(MIX_CAP[s], mins.get(s, 0)): n[s] -= 1; return True
        for s in list(n):
            if typ.get(s) == 'rotation' and n[s] > 0: n[s] -= 1; return True
        cand = [s for s in n if n[s] > max(mins.get(s, 0), 2)]
        if not cand: return False
        n[max(cand, key=lambda s: n[s] - mins.get(s, 0))] -= 1; return True
    for s, k in need:
        for _ in range(k):
            if not take(): break
            if s not in n: typ[s] = 'core'
            n[s] = n.get(s, 0) + 1
    for s, c in MIX_CAP.items():   # caps hold even when nothing needed the room: spare questions go to the weakest big topics
        while n.get(s, 0) > max(c, mins.get(s, 0)):
            n[s] -= 1; tgt = min(MIX_MIN, key=lambda x: n.get(x, 0) - MIX_MIN[x])
            typ.setdefault(tgt, 'core'); n[tgt] = n.get(tgt, 0) + 1
    out = [[s, c, typ[s]] for s, c in n.items() if c > 0]
    return [m for m in out if m[0] in MATH] + [m for m in out if m[0] not in MATH]   # Math block first, then R&W

def get_rows():
    rows, off = [], 0
    while True:
        # answers are private (sign-in only); the planner reads them through a token-protected function.
        # Token: env HELM_PLANNER_TOKEN or ~/.helm_planner_token (never in the repo).
        tok = os.environ.get('HELM_PLANNER_TOKEN') or open(os.path.expanduser('~/.helm_planner_token')).read().strip()
        url = f"{SB.replace('/answers', '/rpc/planner_answers')}?student=ilike.patrick*&select=created_at,kind,concept_id,correct,first_try,attempt,question,part&order=created_at.asc&offset={off}&limit=1000"
        req = urllib.request.Request(url, data=json.dumps({'tok': tok}).encode(), method='POST',
                                     headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
        part = json.load(urllib.request.urlopen(req, timeout=30)); rows += part
        if len(part) < 1000: return rows
        off += 1000

def main():
    now = datetime.datetime.now(TZ); today = now.date()
    names = {s['id']: s['name'] for s in json.load(open(os.path.join(DZ, 'bank.json')))['skills']}
    bp = json.load(open(os.path.join(DZ, 'blueprint.json')))['skills']
    try: rows = get_rows(); online = True
    except Exception as e: rows = []; online = False
    # first attempts per skill (dashboard drills, review, official warm-up)
    dz = collections.defaultdict(lambda: [0, 0]); byday = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    # Restarted days (Allie, Nov 21): keep reset_at/hold from the current plan; answers before the restart stay in skill totals but not in that day's result
    try: KEEP = {d['date']: {k: d[k] for k in ('reset_at', 'hold', 'reopen', 'done_earlier', 'pt', 'fix', 'fix_rw', 'mix_override', 'override_note', 'm1', 'em', 'even', 'no_redo', 'math_share_set') if k in d} for d in json.load(open(os.path.join(DZ, 'plan.json')))['days']}
    except Exception: KEEP = {}
    # SAT rules (Allie, Nov 23): only the FIRST time he ever answers a question counts, and only if he opened no help before answering.
    seen_q = set(); HELM_COUNT_FROM = '2026-11-22'
    for r in rows:
        if r.get('kind') not in ('bank', 'official') or (r.get('attempt') or 1) != 1: continue
        qid = (r.get('question') or '').split(' ')[0]
        if qid:
            if qid in seen_q: continue
            seen_q.add(qid)
        hm = re.search(r'help ([a-z+]+)', r.get('part') or '')
        if 'coached' in (r.get('part') or '') or (hm and set(hm.group(1).split('+')) - {'desmos', 'ref'}): continue  # Desmos + reference sheet are SAT tools, not help
        sk = r.get('concept_id')
        if sk not in SHARE: continue
        if datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).astimezone(TZ).date().isoformat() < HELM_COUNT_FROM: continue  # Nov 21 warm-up never counts (Allie, Nov 23)
        d = datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).astimezone(TZ).date().isoformat()
        dz[sk][0] += 1; dz[sk][1] += 1 if r.get('correct') else 0
        ts = datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).timestamp() * 1000
        if ts < KEEP.get(d, {}).get('reset_at', 0): continue
        byday[d][sk][0] += 1; byday[d][sk][1] += 1 if r.get('correct') else 0
    # every question he answered per day and skill (help or not; first attempt only) -> what he left unanswered that day
    answered = collections.defaultdict(lambda: collections.defaultdict(int)); seen_any = set()
    # Blueprint look-alikes (Allie, Nov 29): plan days can list 'fix' question ids (same kind as a Blueprint miss, new numbers)
    FIX_IDS = {q for v in KEEP.values() for q in v.get('fix', [])}; fix_done = set()
    for r in rows:
        if r.get('kind') not in ('bank', 'official') or (r.get('attempt') or 1) != 1: continue
        d = datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).astimezone(TZ).date().isoformat()
        qid = (r.get('question') or '').split(' ')[0]
        if qid and (d, qid) in seen_any: continue
        seen_any.add((d, qid))
        ts = datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).timestamp() * 1000
        if ts < KEEP.get(d, {}).get('reset_at', 0): continue
        if qid in FIX_IDS: fix_done.add(qid); continue   # Blueprint look-alikes are counted on their own (not in the mix roll-over)
        _pm = re.search(r'plan (\d{4}-\d\d-\d\d)', r.get('part') or '')   # Nov 30: count it for the plan day it belongs to, not the day he answered it
        answered[_pm.group(1) if _pm else d][r.get('concept_id')] += 1
    lessons_done = collections.defaultdict(int)
    for r in rows:
        if r.get('kind') in ('drill', 'lesson'):
            d = datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).astimezone(TZ).date().isoformat()
            lessons_done[d] += 1
    def acc_frac(sk):  # SAT-level accuracy for the focus set: Blueprint + HELM first tries (since Nov 22), smoothed
        n = bp.get(sk, {}).get('n', 0) + dz[sk][0]; ok = bp.get(sk, {}).get('ok', 0) + dz[sk][1]
        return (ok + 1) / (n + 2) if n else None
    try: KEEPMIX = {d['date']: d['mix'] for d in json.load(open(os.path.join(DZ, 'plan.json')))['days'] if d.get('mix')}
    except Exception: KEEPMIX = {}
    def acc(sk):  # blend: Drill Zone work counts double
        n = bp.get(sk, {}).get('n', 0) + 2 * dz[sk][0]; ok = bp.get(sk, {}).get('ok', 0) + 2 * dz[sk][1]
        return (round(100 * ok / n) if n else None), bp.get(sk, {}).get('n', 0) + dz[sk][0]
    # --- re-work: concepts from past learn days he did not practise move to the next learn day
    days = [dict(date=d, kind=k, learn=list(sk), note=n) for d, k, sk, n in BASE]
    for d in days: d.update(KEEP.get(d['date'], {}))
    carry, changes = [], []
    START = datetime.date(2026, 11, 20)   # the plan (and the nightly re-work) starts Fri Nov 20; Nov 19 was done in Blueprint
    for day in days:
        dd = datetime.date.fromisoformat(day['date'])
        if dd < START:
            day['status'] = 'done'; continue
        if dd < today and day['kind'] in ('learn', 'weak'):
            missed = [s for s in day['learn'] if byday[day['date']][s][0] < 5]
            did = [s for s in day['learn'] if s not in missed]
            day['status'] = 'done' if not missed else ('partly' if did else 'not done')
            carry += missed
    # spread missed concepts over the next learning days (max 4 concepts on any day)
    future = [d for d in days if datetime.date.fromisoformat(d['date']) >= today and d['kind'] in ('learn', 'weak')]
    carry = [s for s in carry if s in FOCUS]   # focus plan: skills outside the 8 are not carried forward
    for s in carry:
        tgt = next((d for d in future if s not in d['learn'] and len(d['learn']) < 4), None)
        if tgt:
            tgt['learn'].insert(0, s); tgt.setdefault('carried', []).append(s)
            changes.append(f"{names[s]} moved to {tgt['date']} (not practised on its day)")
    for d in future:
        if d.get('carried'):
            d['note'] = (d['note'] + ' · ' if d['note'] else '') + 'Carried over: ' + ', '.join(names[s] for s in d['carried'])
    # weak days filled with his current weakest concepts (weighted by share of the test)
    def weakness(s):
        p, n = acc(s); p = 50 if p is None else p
        return (100 - p) * SHARE[s]
    ranked_m = sorted([s for s in FOCUS if s in MATH], key=weakness, reverse=True)
    ranked_e = sorted([s for s in FOCUS if s not in MATH], key=weakness, reverse=True)
    for day in days:
        if day['kind'] == 'weak' and datetime.date.fromisoformat(day['date']) >= today:
            base = [s for s in day['learn']]
            have_e = sum(1 for x in base if x not in MATH)
            need_e = max(0, 1 - have_e); need_m = 4 - len(base) - need_e
            pick = [s for s in ranked_m if s not in base][:need_m] + [s for s in ranked_e if s not in base][:need_e]
            if day['date'] == '2026-12-03': pick = ranked_m[:3] + ranked_e[:1]; base = []
            day['learn'] = (base + pick)[:4]
    # --- cumulative review: each earlier concept gets 1 question (2 if under 60%), max 12, weakest first
    seen = []
    for day in days:
        if day['kind'] in ('learn', 'weak', 'light'):
            fday = datetime.date.fromisoformat(day['date']) >= FOCUS_FROM
            pool = [s for s in seen if s not in day['learn'] and (not fday or s in FOCUS)]
            pool.sort(key=lambda s: (acc(s)[0] if acc(s)[0] is not None else 50))
            # 1 question from EVERY earlier concept; extra questions go to math first so the whole day
            # (warm-up 6 math + 4 English, new concepts, review) is about 65% math / 35% English (USNA weights math)
            rev = [[s, 1] for s in pool]
            # still-weak skills (under 60% after at least 3 tries) always come back, even before their learn day
            cand = sorted([s for s in (FOCUS if fday else SHARE) if s not in day['learn'] and acc(s)[0] is not None and acc(s)[0] < 60 and acc(s)[1] >= 3], key=weakness, reverse=True)
            weak_now = [s for s in cand if s in MATH][:3] + [s for s in cand if s not in MATH][:1]   # his 4 biggest point-losers
            for s in weak_now:
                r = next((r for r in rev if r[0] == s), None)
                if r: r[1] = max(r[1], 2)
                else: rev.append([s, 2])
            day['focus'] = [s for s in weak_now]
            def mshare():
                m = 6 + 10 * sum(1 for x in day['learn'] if x in MATH) + sum(n for s2, n in rev if s2 in MATH)
                t = 10 + 10 * len(day['learn']) + sum(n for _, n in rev)
                return m / t, t
            CAP = 26
            a = lambda s2: acc(s2)[0] if acc(s2)[0] is not None else 50
            math_order = sorted([r for r in rev if r[0] in MATH], key=lambda r: a(r[0]))
            eng_weak = sorted([r for r in rev if r[0] not in MATH and a(r[0]) < 60], key=lambda r: a(r[0]))
            k = 0
            while sum(n for _, n in rev) < CAP and math_order:
                sh, _ = mshare()
                if sh < 0.65 or not eng_weak:
                    r = math_order[k % len(math_order)]
                    if r[1] >= 3: break
                    r[1] += 1; k += 1
                else:
                    eng_weak.pop(0)[1] += 1
            day['math_share'] = round(100 * mshare()[0])
            day['review'] = rev
        else: day['review'] = []; day['math_share'] = None; day['focus'] = []
        for s in day['learn']:
            if s not in seen: seen.append(s)
    # --- REDO (Allie, Nov 26): every question whose latest first try was wrong comes back, oldest first, up to 15 a day,
    # inside the day's total (it replaces a fresh question in the same skill). Re-planned every night, so once he gets it right it drops off.
    last = {}
    for r in rows:
        if r.get('kind') not in ('bank', 'official') or (r.get('attempt') or 1) != 1: continue
        qid = (r.get('question') or '').split(' ')[0]; sk = r.get('concept_id')
        if not qid or sk not in SHARE: continue
        d = datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).astimezone(TZ).date().isoformat()
        if d < '2026-11-22': continue
        last[qid] = (d, sk, bool(r.get('correct')))
    REDO = [(q, v[1]) for q, v in sorted(last.items(), key=lambda kv: kv[1][0]) if not v[2]]
    # Allie, Nov 30: look-alikes go to his biggest point-losers first (not oldest-first), one topic at a time so
    # the 15 are spread out; topics under 4% of the test are skipped.
    def _w(sk):
        p_, _ = acc(sk); p_ = 50 if p_ is None else p_
        return (100 - p_) * SHARE[sk]
    _by = collections.OrderedDict()
    for q, sk in REDO:
        if SHARE.get(sk, 0) >= 4: _by.setdefault(sk, []).append((q, sk))
    _order = sorted(_by, key=_w, reverse=True); REDO = []
    while any(_by.values()):
        for sk in _order:
            if _by[sk]: REDO.append(_by[sk].pop(0))
    REDO_TOTAL = len(REDO)
    # --- what to click
    prev_mix = None   # (date, mix) of the latest past study day; its unanswered questions roll into today
    for day in days:
        dd = datetime.date.fromisoformat(day['date']); d0 = day['date']
        day['label'] = dd.strftime('%a %b ') + str(dd.day)
        day['concepts'] = [dict(skill=s, name=names[s], sec='Math' if s in MATH else 'English', share=SHARE[s], acc=acc(s)[0], tried=acc(s)[1],
                                lessons=[dict(id=l, title=LTITLE[l], url=NEW + '#/learn/' + s) for l in LESSONS[s]],
                                drill=NEW + '#/drill/' + s) for s in day['learn']]
        day['review_url'] = NEW + '#/drill/review:' + ','.join(f'{s}.{n}' for s, n in day['review']) if day['review'] else ''
        day['day_url'] = NEW + '#/day/' + d0; day['report_url'] = NEW + '#/report/' + d0
        day['review_names'] = [[names[s], n] for s, n in day['review']]
        day['focus_names'] = [names[s] for s in day.get('focus', [])]
        day['n_questions'] = 10 * len(day['learn']) + sum(n for _, n in day['review'])
        if dd >= GAP_FROM and day['kind'] in ('learn', 'weak', 'light'):
            if dd < today and KEEPMIX.get(d0): day['mix'] = KEEPMIX[d0]
            else:
                day['mix'] = gap_mix(acc_frac, dd, light=day['kind'] == 'light')
                # Roll-over (Allie, Nov 25): past days never stay open. Whatever he left unanswered on the last study day
                # moves into the NEXT study day (today's set), and the rest of that set is rebuilt from his latest results.
                if dd == today and prev_mix:
                    pdate, pmix = prev_mix
                    left = {s2: max(0, n2 - answered[pdate].get(s2, 0)) for s2, n2, _ in pmix}
                    left = {s2: n2 for s2, n2 in left.items() if n2 > 0}
                    if left:
                        base_total = sum(n2 for _, n2, _ in day['mix'])
                        total = max(base_total, min(sum(left.values()), 75))
                        room = total - sum(left.values())
                        fresh = {}
                        for s2, n2, _ in day['mix']:   # fresh questions fill what is left, biggest point-losers first
                            take = min(n2, max(0, room)); room -= take
                            if take: fresh[s2] = take
                        order_ = [s2 for s2, _, _ in day['mix']] + [s2 for s2, _, _ in pmix if s2 not in {x[0] for x in day['mix']}]
                        typ = {s2: t2 for s2, _, t2 in pmix}; typ.update({s2: t2 for s2, _, t2 in day['mix']})
                        merged = []
                        for sec_math in (True, False):   # keep Math block first, then Reading & Writing
                            for s2 in order_:
                                if (s2 in MATH) != sec_math: continue
                                n2 = left.get(s2, 0) + fresh.get(s2, 0)
                                if n2: merged.append([s2, n2, typ.get(s2, 'core')])
                        day['mix'] = merged
                        day['carried_q'] = dict(left); day['carried_from'] = pdate
                        changes.append(f"{sum(left.values())} unfinished questions from {pdate} moved to {d0}")
            if dd == today and day.get('fix_rw'):   # Allie, Nov 29: extra R&W questions in the skills he missed on Blueprint, kept if re-planned today
                for s2, n2 in day['fix_rw'].items():
                    m_ = next((m for m in day['mix'] if m[0] == s2), None)
                    if m_: m_[1] += n2
                    else: day['mix'].append([s2, n2, 'core'])
            if dd >= today: day['mix'] = rebalance(day['mix'], acc_frac)
            day['learn'], day['review'] = [], []
            day['concepts'] = [dict(skill=s2, name=names[s2], sec='Math' if s2 in MATH else 'English', share=SHARE[s2], acc=acc(s2)[0], tried=acc(s2)[1],
                                    lessons=[dict(id=l, title=LTITLE[l], url=NEW + '#/learn/' + s2) for l in LESSONS[s2]], drill=NEW + '#/drill/' + s2)
                               for s2, n2, t2 in day['mix'] if t2 == 'core']
            day['mix_names'] = [[names[s2], n2, 'Math' if s2 in MATH else 'English', t2] for s2, n2, t2 in day['mix']]
            day['n_questions'] = sum(n2 for _, n2, _ in day['mix']); day['review_url'] = ''; day['review_names'] = []
            day['note'] = 'Focus set: biggest point-losers first, each category in a row'
            if day.get('carried_q'):
                day['note'] += f" · includes {sum(day['carried_q'].values())} unfinished from {datetime.date.fromisoformat(day['carried_from']).strftime('%a')}"
            if dd >= today and REDO:
                chunk, REDO[:] = REDO[:15], REDO[15:]
                day['redo'] = [q for q, _ in chunk]
                for _, sk2 in chunk:   # keep the day the same length: one fewer fresh question in that skill
                    m_ = next((m for m in day['mix'] if m[0] == sk2 and m[1] > 0), None) or max(day['mix'], key=lambda m: m[1], default=None)
                    if m_ and m_[1] > 0: m_[1] -= 1
                day['mix'] = [m for m in day['mix'] if m[1] > 0]
                day['mix_names'] = [[names[s2], n2, 'Math' if s2 in MATH else 'English', t2] for s2, n2, t2 in day['mix']]
                day['n_questions'] = sum(n2 for _, n2, _ in day['mix']) + len(day['redo'])
                day['note'] += f" · {len(day['redo'])} new look-alikes for questions he missed (never the same question)"
                if dd == today: changes.append(f"{len(day['redo'])} missed questions to redo today ({REDO_TOTAL} missed in all)")
            if day.get('mix_override') and dd >= today:   # Allie, Dec 1: a hand-tuned set for one day is kept if the planner re-runs that day
                day['mix'] = [list(m) for m in day['mix_override']]
                day['mix_names'] = [[names[s2], n2, 'Math' if s2 in MATH else 'English', t2] for s2, n2, t2 in day['mix']]
                day['n_questions'] = sum(n2 for _, n2, _ in day['mix']) + len(day.get('redo', []))
                day['note'] = day.get('override_note') or day['note']
                if day.get('math_share_set'): day['math_share'] = day['math_share_set']   # Allie, Dec 2: 90% Math / 10% English through the test
            if day.get('no_redo') and dd >= today:   # Allie, Dec 1: Module 1 days carry no extra redo block
                day['redo'] = []; day['n_questions'] = sum(n2 for _, n2, _ in day['mix'])
            if day.get('m1'):   # Allie, Dec 1: Module 1 runs (Math 22, R&W 27) count toward the day's set
                day['n_questions'] += sum(r['n'] for r in day['m1'])
            if dd == today:   # look-alikes he has not answered on an earlier day roll into today, first in the set
                owed_fix = [q for d1 in days if d1['date'] < d0 for q in d1.get('fix', []) if q not in fix_done]
                if owed_fix:
                    day['fix'] = list(dict.fromkeys(owed_fix + day.get('fix', [])))
                    changes.append(f"{len(owed_fix)} unfinished Blueprint look-alikes moved to {d0}")
            if day.get('fix'):
                day['n_questions'] += len(day['fix'])
                day['note'] += f" · {len(day['fix'])} look-alikes of his Blueprint misses first"
            if day.get('reopen'):   # reopened past day (Allie, Nov 29): what he already did that day counts toward it; never rolls forward
                day['n_questions'] += day.get('done_earlier', 0)
                day['note'] = f"Regular questions (no practice test) · the {day.get('done_earlier', 0)} he already did count"
            elif dd < today: prev_mix = (d0, day['mix'])
        res = byday.get(d0, {})
        q = sum(v[0] for v in res.values()); ok = sum(v[1] for v in res.values())
        day['result'] = dict(questions=q, first_try=ok, pct=round(100 * ok / q) if q else None, lessons=lessons_done.get(d0, 0),
                             by_skill={names[s]: v for s, v in res.items()}) if dd < today or q else None
    out = dict(focus=dict(skills=FOCUS, start=FOCUS_FROM.isoformat()), updated=now.strftime('%a %b %-d, %-I:%M %p ET'), online=online, today=today.isoformat(), test=TEST.isoformat(),
               total_concepts=len(SHARE), math=len(MATH), english=len(SHARE) - len(MATH), changes=changes,
               skills=[dict(skill=s, name=names[s], sec='Math' if s in MATH else 'English', share=SHARE[s], acc=acc(s)[0], tried=acc(s)[1]) for s in SHARE],
               days=days)
    json.dump(out, open(os.path.join(DZ, 'plan.json'), 'w'), indent=1)
    tpl = open(os.path.join(HERE, 'plan_template.html'), encoding='utf-8').read()
    open(os.path.join(HERE, 'plan_artifact.html'), 'w', encoding='utf-8').write(tpl.replace('__PLAN__', json.dumps(out).replace('</', '<\\/')))
    open(os.path.join(DZ, 'plan.html'), 'w', encoding='utf-8').write(tpl.replace('__PLAN__', json.dumps(out).replace('</', '<\\/')))
    print('plan updated', out['updated'], 'rows', len(rows), 'changes', changes)

if __name__ == '__main__': main()
