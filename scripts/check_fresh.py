"""Fail (so GitHub emails you) when a nightly data source has not refreshed for too long.

    python scripts/check_fresh.py                 # default limit: 3 days
    MAX_STALE_DAYS=5 python scripts/check_fresh.py
    SKIP_FRESH_CHECK=kudiarc,github python scripts/check_fresh.py
"""
import datetime, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse(s):
    try:
        return datetime.date.fromisoformat(s if len(s or '') > 7 else (s or '') + '-01')
    except ValueError:
        return None


def stale(root=ROOT, today=None, limit=None, skip=None):
    today = today or datetime.date.today()
    limit = int(os.environ.get('MAX_STALE_DAYS', 3)) if limit is None else limit
    skip = set((os.environ.get('SKIP_FRESH_CHECK', '') if skip is None else skip).split(','))
    st = json.loads((root / 'data/stats.json').read_text('utf-8'))
    gh = json.loads((root / 'data/github.json').read_text('utf-8'))
    sources = [('agorafx', 'AgoraFX stats', st.get('as_of')),
               ('kudiarc', 'KudiArc stats', st.get('kudiarc', {}).get('as_of')),
               ('ceedebooks', 'CeedeBooks tags', st.get('ceedebooks', {}).get('as_of')),
               ('github', 'GitHub activity', gh.get('as_of'))]
    out = []
    for key, label, raw in sources:
        if key in skip:
            continue
        d = parse(raw)
        age = (today - d).days if d else None
        if age is None or age > limit:
            out.append(f'{label}: last refreshed {raw or "never"}' + (f' ({age} days ago)' if age is not None else ''))
    return out


if __name__ == '__main__':
    problems = stale()
    for p in problems:
        print(f'::error::{p}')
    sys.exit(1 if problems else 0)
