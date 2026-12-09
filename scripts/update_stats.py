"""Refresh data/stats.json from the live APIs and the CeedeBooks repo tags.

Environment:
    AGORAFX_API   base URL of the AgoraFX API (repository variable, required for AgoraFX)
    KUDIARC_API   base URL of KudiArc (optional, defaults to https://kudiarc.xyz)

Every source is independent. A source that fails keeps its last values and its
"as of" date, and prints a ::warning:: line that GitHub Actions shows as an annotation.
scripts/check_fresh.py fails the workflow when a date gets too old.
"""
import datetime, json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path

DEFAULT_FILE = Path(__file__).resolve().parent.parent / 'data/stats.json'
CEEDE_REPO = 'https://github.com/MusaAis/CeedeBooks.git'


def warn(msg):
    print(f'::warning::{msg}')


def get(base, path, timeout=25):
    last = None
    for attempt in (1, 2):
        try:
            req = urllib.request.Request(base.rstrip('/') + path, headers={'User-Agent': 'portfolio-stats'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:  # network, HTTP or JSON errors all mean "try again, then keep old values"
            last = e
            if attempt == 1:
                time.sleep(2)
    raise last


def version_tags(repo=CEEDE_REPO):
    out = subprocess.run(['git', 'ls-remote', '--tags', '--refs', repo], capture_output=True, text=True,
                         timeout=60, check=True).stdout
    names = [ln.split('refs/tags/', 1)[1].strip() for ln in out.splitlines() if 'refs/tags/' in ln]
    vers = [(tuple(int(x) for x in n[1:].split('.')), n) for n in names if re.fullmatch(r'v\d+(\.\d+)*', n)]
    if not vers:
        raise ValueError('no version tags found')
    return {'tags': len(vers), 'latest': max(vers)[1]}


def run_jobs(label, base, jobs, section):
    """Apply each job to `section`; True only if all of them worked."""
    ok = 0
    for path, timeout, fn in jobs:
        try:
            section.update(fn(get(base, path, timeout)))
            ok += 1
        except Exception as e:
            warn(f'{label}: kept last value for {path} ({e})')
    return ok == len(jobs)


def never_down(section, old, keys):
    """Cumulative counters must not fall (an API hiccup can answer 0)."""
    for k in keys:
        if k in old and section.get(k, 0) < old[k]:
            section[k] = old[k]


def agorafx(S, today):
    base = os.environ.get('AGORAFX_API', '').rstrip('/')
    if not base:
        warn('AGORAFX_API is not set; AgoraFX stats were not refreshed')
        return
    a = S.setdefault('agorafx', {})
    old = dict(a)

    def stats(d):
        m = d['markets']
        out = {'markets': m['total'], 'decisions': d['agent']['total_decisions'], 'x402': d['agent']['x402_payments']}
        if 'resolved' in m and 'active' in m:  # lets the site say how many markets have settled
            out['settled'], out['active'] = m['resolved'], m['active']
        return out

    jobs = [('/stats', 25, stats),
            ('/agent/reputation', 25, lambda d: {'accuracy': d['accuracy_pct'], 'staked': round(d['total_staked_usdc']),
                                                 'slashed': round(d['total_slashed_usdc'])}),
            ('/stats/chain/v5', 90, lambda d: {'tvl': round(d['tvl_usdc'])})]
    ok = run_jobs('AgoraFX', base, jobs, a)
    never_down(a, old, ('markets', 'decisions', 'x402', 'settled'))
    if ok:
        S['as_of'] = today


def kudiarc(S, today):
    base = os.environ.get('KUDIARC_API') or 'https://kudiarc.xyz'
    k = S.setdefault('kudiarc', {})
    old = dict(k)

    def swaps(d):
        out = {'swaps': d['swap_count'], 'wallets': d['unique_wallets'], 'volume': d['total_swap_volume']}
        if out['swaps'] < old.get('swaps', 0):  # the API answers zeros when its database query fails
            raise ValueError('swap count is lower than the last value; ignoring this answer')
        return out

    jobs = [('/api/admin/stats', 25, swaps),
            ('/api/yield/stats', 25, lambda d: {'yield_usyc': d['protocol_tvl']})]  # KeyError on its fallback answer
    if run_jobs('KudiArc', base, jobs, k):
        k['as_of'] = today
    never_down(k, old, ('swaps', 'wallets', 'volume'))


def ceedebooks(S, today):
    c = S.setdefault('ceedebooks', {})
    try:
        c.update(version_tags())
        c['as_of'] = today
    except Exception as e:
        warn(f'CeedeBooks: kept last tags ({e})')


def main(path=None, today=None):
    F = Path(path or DEFAULT_FILE)
    S = json.loads(F.read_text('utf-8'))
    today = today or datetime.date.today().isoformat()
    for job in (agorafx, kudiarc, ceedebooks):
        job(S, today)
    F.write_text(json.dumps(S, indent=1, ensure_ascii=False) + '\n', 'utf-8')
    print('stats written')
    return S


if __name__ == '__main__':
    main()
