import json, os, datetime, urllib.request
from pathlib import Path
F = Path(__file__).resolve().parent.parent / 'data/github.json'
U = os.environ.get('GH_USER', 'MusaAis'); T = os.environ.get('GITHUB_TOKEN')
old = json.loads(F.read_text()) if F.exists() else {'days': {}}
fresh = {}
try:
    for pg in (1, 2, 3):
        h = {'User-Agent': 'portfolio'}
        if T: h['Authorization'] = 'Bearer ' + T
        with urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/users/{U}/events/public?per_page=100&page={pg}', headers=h), timeout=25) as r: ev = json.load(r)
        if not ev: break
        for e in ev:
            d, t = e['created_at'][:10], e['type']
            n = (e.get('payload', {}).get('size') or 1) if t == 'PushEvent' else 1 if t in ('PullRequestEvent', 'IssuesEvent', 'PullRequestReviewEvent') else 0
            fresh[d] = fresh.get(d, 0) + n
except Exception as e:
    print('kept old data:', e)
if fresh:
    old['days'].update(fresh); old['as_of'] = datetime.date.today().isoformat()
    F.write_text(json.dumps(old, indent=1))
print('days with activity:', len(old['days']))
