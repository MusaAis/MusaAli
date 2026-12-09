"""Shared data loading for build.py and scripts/build_cv.py (standard library only).

One place reads data/, applies the live numbers from data/stats.json and builds
the résumé model, so the website, the /resume/ page and cv.pdf cannot drift apart.
"""
import datetime, json, re, sys
from pathlib import Path


def read(path):
    try:
        return json.loads(Path(path).read_text('utf-8'))
    except json.JSONDecodeError as e:
        sys.exit(f'{path}: invalid JSON ({e})')


def _dir(R, name):
    d = R / 'data' / name
    if not d.is_dir():
        return None
    return sorted((read(f) for f in sorted(d.glob('*.json'))), key=lambda x: x.get('order', 99))


def fmt_date(s):
    """'2026-12-08' -> '8 Dec 2026'; '2026-12' -> 'Dec 2026'; anything else -> ''."""
    try:
        if re.fullmatch(r'\d{4}-\d{2}', s or ''):
            return datetime.date.fromisoformat(s + '-01').strftime('%b %Y')
        d = datetime.date.fromisoformat(s)
        return f'{d.day} {d.strftime("%b %Y")}'
    except (TypeError, ValueError):
        return ''


def _need(obj, keys, where):
    missing = [k for k in keys if k not in obj]
    if missing:
        sys.exit(f'data/stats.json: "{where}" is missing {", ".join(missing)}')


def apply_stats(P, ST):
    """Overwrite hand-typed numbers with the nightly ones. Returns {slug: 'as of' label}."""
    f = lambda n: f'{n:,}'
    asof = {}
    by = {p['slug']: p for p in P}

    def put(slug, mapping):
        for c in by[slug].get('stats', []):
            c['v'] = mapping.get(c['l'], c['v'])

    g = ST.get('agorafx')
    if g and 'agorafx' in by:
        _need(g, ['users', 'predictions', 'tvl', 'decisions', 'x402', 'accuracy', 'markets', 'staked', 'slashed'], 'agorafx')
        put('agorafx', {'Users': f(g['users']), 'Predictions': f(g['predictions']), 'Value staked': '$' + f(g['tvl']),
                        'Agent decisions': f(g['decisions']), 'Automatic payments': f(g['x402']),
                        'Agent accuracy': str(g['accuracy']) + '%'})
        more = (f"Created by the agent itself: {f(g['markets'])} markets, ${f(g['staked'])} put at stake "
                f"and ${f(g['slashed'])} lost on wrong calls.")
        # Only claim what the API reported: settled/active come from /stats on the AgoraFX API.
        if 'settled' in g and 'active' in g:
            more += (' Every market it created has been settled.' if g['active'] == 0
                     else f" {f(g['settled'])} have settled and {f(g['active'])} are still open.")
        by['agorafx']['more'] = more
        if fmt_date(ST.get('as_of')):
            asof['agorafx'] = 'testnet activity, as of ' + fmt_date(ST['as_of'])

    k = ST.get('kudiarc')
    if k and 'kudiarc' in by:
        _need(k, ['swaps', 'wallets', 'volume', 'yield_usyc'], 'kudiarc')
        put('kudiarc', {'Swaps via the app': f(k['swaps']), 'Wallets': f(k['wallets']),
                        'Volume': '$' + f(round(k['volume'])), 'Yield TVL': f(round(k['yield_usyc'])) + ' USYC'})
        if fmt_date(k.get('as_of')):
            asof['kudiarc'] = 'testnet activity, as of ' + fmt_date(k['as_of'])

    c = ST.get('ceedebooks')
    if c and 'ceedebooks' in by:
        _need(c, ['tags', 'latest'], 'ceedebooks')
        put('ceedebooks', {'Version tags': str(c['tags']), 'Latest release': c['latest']})
        if fmt_date(c.get('as_of')):
            asof['ceedebooks'] = 'version tags as of ' + fmt_date(c['as_of'])
    return asof


def load(R):
    S = read(R / 'data/site.json')
    P = _dir(R, 'projects')
    if P is None:
        legacy = R / 'data/projects.json'
        P = read(legacy) if legacy.exists() else []
        P = P['projects'] if isinstance(P, dict) else P
    if not P:
        sys.exit('No projects found in data/projects/')
    for p in P:
        for key in ('slug', 'name', 'summary'):
            if not p.get(key):
                sys.exit(f'data/projects: "{p.get("name") or p.get("slug") or "?"}" is missing "{key}"')
        p.setdefault('detail', False)
        p.setdefault('status', '')
        p.setdefault('stats', [])
        p.setdefault('links', [])
        p.setdefault('badges', [])
        if p['detail']:
            for key, default in (('problem', ''), ('how', ''), ('flow', []), ('highlights', []), ('limits', []), ('more', '')):
                p.setdefault(key, default)
    for key in ('recognition', 'skills', 'certs', 'experience', 'bring'):
        items = _dir(R, key)
        if items is not None:
            S[key] = items
    sf = R / 'data/stats.json'
    ST = read(sf) if sf.exists() else {}
    ASOF = apply_stats(P, ST)
    posts_all = _dir(R, 'posts')
    if posts_all is None:
        legacy = R / 'data/posts.json'
        posts_all = read(legacy) if legacy.exists() else []
        posts_all = posts_all['posts'] if isinstance(posts_all, dict) else posts_all
    return {'S': S, 'P': P, 'ST': ST, 'ASOF': ASOF, 'posts_all': posts_all}


def post_date(x):
    """Publication date for the RSS feed: optional iso_date, else the first of the month in 'December 2026'."""
    for raw, fmts in ((x.get('iso_date'), ('%Y-%m-%d',)), (x.get('date'), ('%B %Y', '%b %Y', '%Y-%m-%d'))):
        for fmt in fmts:
            try:
                return datetime.datetime.strptime((raw or '').strip(), fmt).replace(tzinfo=datetime.timezone.utc)
            except ValueError:
                pass
    return None


# ---- résumé model ---------------------------------------------------------

def _clean(t):
    return t.replace(' → ', ' to ').replace('→', 'to')


def _shown(url):
    return re.sub(r'^https?://(www\.)?', '', url).rstrip('/')


def _slug(label):
    return re.sub(r'\W+', '_', label.lower()).strip('_')


class _Vals(dict):
    def __missing__(self, key):
        raise KeyError(key)


def cv_model(R, D):
    cf = R / 'data/cv.json'
    if not cf.exists():
        return None
    C = read(cf)
    S, P, ASOF = D['S'], D['P'], D['ASOF']
    email = S['email']
    contact = [(C['location'], None), (email, 'mailto:' + email), (_shown(S['url']), S['url']),
               (_shown(S['github']), S['github']), (_shown(S['x']), S['x'])]
    projects = []
    for p in P:
        cfg = C.get('projects', {}).get(p['slug'])
        if not cfg:
            continue
        vals = _Vals({_slug(c['l']): c['v'] for c in p['stats']})
        try:
            metrics = cfg.get('metrics', '').format_map(vals)
        except KeyError as e:
            sys.exit(f'data/cv.json: project "{p["slug"]}" metrics uses {{{e.args[0]}}}, '
                     f'but its stats only have: {", ".join(sorted(vals))}')
        if ASOF.get(p['slug']):
            metrics = (metrics + ' · ' if metrics else '') + ASOF[p['slug']]
        links = []
        for title in cfg.get('links', []):
            hit = next((l for l in p['links'] if l['t'].startswith(title)), None)
            if hit:
                links.append((title.lower() if title.lower() == 'mainnet proof' else _shown(hit['u']), hit['u']))
        projects.append({'name': p['name'], 'status': cfg.get('status', p['status']), 'text': _clean(cfg['text']),
                         'metrics': _clean(metrics), 'links': links})
    split = lambda t: [x.strip() for x in re.split(r'\s*·\s*|,\s*(?![^()]*\))', t) if x.strip()]
    tech = []
    for g in S.get('skills', []):
        items = C['learning'] if g['g'] == 'Learning' and C.get('learning') else ', '.join(split(g['i']))
        tech.append((g['g'], items))
    return {'eyebrow': C['eyebrow'], 'name': C['title'], 'tagline': S['headline'], 'location': C['location'],
            'contact': contact, 'summary': C['summary'], 'experience': C['experience'], 'projects': projects,
            'education': S['edu'], 'tech': tech, 'recognition': C['recognition'], 'footnote': C['footnote'],
            'footnote_link': (_shown(S['url']) + '/projects/', S['url'].rstrip('/') + '/projects/'),
            'stamp': D['ST'].get('as_of', '')}
