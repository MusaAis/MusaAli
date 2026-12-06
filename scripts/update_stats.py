import json, os, urllib.request, datetime
from pathlib import Path
F = Path(__file__).resolve().parent.parent / 'data/stats.json'
S = json.loads(F.read_text()); a = S['agorafx']; old = dict(a)
A = os.environ.get('AGORAFX_API', '').rstrip('/')
def get(p, t=25):
    req = urllib.request.Request(A + p, headers={'User-Agent': 'portfolio-stats'})
    with urllib.request.urlopen(req, timeout=t) as r: return json.load(r)
jobs = [('/stats', 25, lambda d: {'markets': d['markets']['total'], 'decisions': d['agent']['total_decisions'], 'x402': d['agent']['x402_payments']}),
        ('/agent/reputation', 25, lambda d: {'accuracy': d['accuracy_pct'], 'staked': round(d['total_staked_usdc']), 'slashed': round(d['total_slashed_usdc'])}),
        ('/stats/chain/v5', 90, lambda d: {'tvl': round(d['tvl_usdc'])})]
ok = 0
for path, t, fn in jobs:
    try: a.update(fn(get(path, t))); ok += 1
    except Exception as e: print('kept last value for', path, '-', e)
for k in ('markets', 'decisions', 'x402'): a[k] = max(a[k], old[k])  # cumulative counts never go down
if ok: S['as_of'] = datetime.date.today().isoformat()
F.write_text(json.dumps(S, indent=1)); print('updated', ok, 'of', len(jobs))
