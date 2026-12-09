"""Refresh data/github.json with the contribution calendar from the GitHub GraphQL API.

Environment:
    GH_STATS_TOKEN  a personal access token with the read:user scope, stored as a repository
                    secret. With it the calendar matches your profile, including private
                    contributions if "Private contributions" is enabled on your profile.
                    Falls back to GITHUB_TOKEN (public contributions only).
    GH_USER         GitHub login (default MusaAis)

The calendar is authoritative for the days it covers, so those days are replaced,
not merged. Older days outside the window are kept.
"""
import datetime, json, os, urllib.request
from pathlib import Path

DEFAULT_FILE = Path(__file__).resolve().parent.parent / 'data/github.json'
WEEKS = 27  # a little more than the 26 weeks the site draws
QUERY = ('query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection('
         'from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}')


def warn(msg):
    print(f'::warning::{msg}')


def graphql(token, login, start, end):
    body = json.dumps({'query': QUERY, 'variables': {'login': login, 'from': f'{start}T00:00:00Z',
                                                     'to': f'{end}T23:59:59Z'}}).encode()
    req = urllib.request.Request('https://api.github.com/graphql', data=body, headers={
        'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'User-Agent': 'portfolio-activity'})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get('errors') or not (payload.get('data') or {}).get('user'):
        raise RuntimeError(json.dumps(payload.get('errors') or 'user not found')[:300])
    weeks = payload['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return {d['date']: d['contributionCount'] for w in weeks for d in w['contributionDays']}


def main(path=None, today=None, fetch=graphql):
    F = Path(path or DEFAULT_FILE)
    token = os.environ.get('GH_STATS_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        warn('GH_STATS_TOKEN is not set; GitHub activity was not refreshed')
        return None
    today = today or datetime.date.today()
    start = today - datetime.timedelta(weeks=WEEKS)
    try:
        fresh = fetch(token, os.environ.get('GH_USER', 'MusaAis'), start.isoformat(), today.isoformat())
    except Exception as e:
        warn(f'GitHub activity: kept old data ({e})')
        return None
    old = json.loads(F.read_text('utf-8')) if F.exists() else {'days': {}}
    lo, hi = start.isoformat(), today.isoformat()
    days = {d: n for d, n in old.get('days', {}).items() if not (lo <= d <= hi)}
    days.update({d: n for d, n in fresh.items() if lo <= d <= hi and n > 0})
    out = {'days': dict(sorted(days.items())), 'as_of': today.isoformat(), 'source': 'github graphql'}
    F.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', 'utf-8')
    print('days with activity:', len(out['days']))
    return out


if __name__ == '__main__':
    main()
