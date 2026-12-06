import json, re, shutil, sys, datetime, markdown
from pathlib import Path
from jinja2 import Environment, DictLoader
R = Path(__file__).parent; D = R / 'dist'
P = json.loads((R / 'data/projects.json').read_text('utf-8')) if (R / 'data/projects.json').exists() else []
P = P['projects'] if isinstance(P, dict) else P
S = json.loads((R / 'data/site.json').read_text('utf-8'))
def LD(name):
    d = R / 'data' / name
    return sorted((json.loads(f.read_text('utf-8')) for f in sorted(d.glob('*.json'))), key=lambda x: x.get('order', 99)) if d.is_dir() else None
_x = LD('projects'); P = _x if _x is not None else P
for _k in ('recognition', 'skills', 'certs', 'experience', 'bring'):
    _x = LD(_k)
    if _x is not None: S[_k] = _x
cv = (R / 'static/cv.pdf').exists()
sf = R / 'data/stats.json'
ASOF = 'testnet activity, Dec 2026'
if sf.exists():
    ST = json.loads(sf.read_text('utf-8')); g = ST['agorafx']; f = lambda n: f'{n:,}'
    ASOF = 'testnet activity, ' + datetime.date.fromisoformat(ST['as_of']).strftime('%b %Y')
    m = {'Users': f(g['users']), 'Predictions': f(g['predictions']), 'Value staked': '$' + f(g['tvl']), 'Agent decisions': f(g['decisions']), 'Automatic payments': f(g['x402']), 'Agent accuracy': str(g['accuracy']) + '%'}
    for p in P:
        if p['slug'] == 'agorafx':
            for c in p['stats']: c['v'] = m.get(c['l'], c['v'])
            p['more'] = f"Created by the agent itself: {f(g['markets'])} markets, ${f(g['staked'])} put at stake and ${f(g['slashed'])} lost on wrong calls. Every market it created has been settled."

pf = R / 'data/posts.json'
_q = LD('posts')
if _q is None: _q = json.loads(pf.read_text('utf-8')) if pf.exists() else []
_q = _q['posts'] if isinstance(_q, dict) else _q
posts = [x for x in _q if x.get('published') or '--drafts' in sys.argv]
for x in posts:
    if x.get('body_md'): x['html'] = markdown.markdown(x['body_md'], extensions=['fenced_code'])
T = {
'base': '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title><link rel="canonical" href="{{s.url}}{{path}}">{% if s.gsv %}<meta name="google-site-verification" content="{{s.gsv}}">{% endif %}<meta name="description" content="{{desc}}"><meta property="og:title" content="{{title}}"><meta property="og:description" content="{{desc}}"><meta property="og:image" content="{{s.url}}/assets/portrait.jpg"><meta property="og:url" content="{{s.url}}"><meta name="twitter:card" content="summary">
<link rel="preload" href="/fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/inter-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="icon" href="/assets/favicon.png"><link rel="stylesheet" href="/style.css">
<script>try{var t=localStorage.t;if(t)document.documentElement.dataset.t=t}catch(e){}</script>
<script type="application/ld+json">{{ld|safe}}</script><script defer src="/site.js"></script></head><body>
<header class="nav"><div class="w navin"><a class="brand" href="/">Musa<span> Ali</span></a><button class="burger" id="bg" aria-label="Menu">☰</button><nav id="nv"><a href="/">Home</a><a href="/about/">About</a><a href="/projects/">Projects</a>{% if posts %}<a href="/writing/">Writing</a>{% endif %}{% if cv %}<a href="/resume/">Résumé</a>{% endif %}<button id="tg" aria-label="Toggle theme">◐</button></nav></div></header>
<main class="w">{% block m %}{% endblock %}</main>
<footer class="foot"><div class="w fin"><div><b>Musa Ali</b><p class="mu"><b>Open to work:</b> {{s.open_short}}</p></div><p class="ln"><a href="mailto:{{s.email}}">Email</a><a href="{{s.github}}">GitHub</a><a href="{{s.x}}">X</a>{% if cv %}<a href="/cv.pdf">CV</a>{% endif %}</p><p class="mu sm">Designed and built by Musa Ali · © 2026</p></div></footer>
<script>document.getElementById('tg').onclick=function(){var d=document.documentElement,c=d.dataset.t||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'),n=c=='dark'?'light':'dark';d.dataset.t=n;try{localStorage.t=n}catch(e){}}</script></body></html>''',
'm': '''{% macro card(p,big=false) %}<article class="card pc{% if big %} big{% endif %} rv">{% if p.image %}<a class="pimg" href="{{ '/projects/'+p.slug+'/' if p.detail else p.links[0].u }}"><img src="/assets/{{p.image}}" alt="{{p.alt}}" loading="lazy"></a>{% endif %}<div class="pb"><div class="top"><h3>{{p.name}}</h3><span class="tag">{{p.status}}</span></div>{% if p.badges %}<p class="bd">{% for x in p.badges %}<span>{{x}}</span>{% endfor %}</p>{% endif %}<p>{{p.summary}}</p>
<div class="chips">{% for c in p.stats %}<span class="chip"><b>{{c.v}}</b>{{c.l}}</span>{% endfor %}</div>
<p class="mu sm">{{p.stack}}{% if p.slug=='agorafx' %} · {{asof}}{% elif p.slug=='kudiarc' %} · testnet activity, Dec 2026{% endif %}</p>
<p class="ln">{% for l in p.links[:3] %}<a href="{{l.u}}" target="_blank" rel="noopener">{{l.t}}</a>{% endfor %}{% if p.detail %}<a href="/projects/{{p.slug}}/">Details →</a>{% endif %}</p></div></article>{% endmacro %}''',
'home': '''{% extends 'base' %}{% from 'm' import card %}{% block m %}
<section class="bleed hero2"><canvas id="pt" aria-hidden="true"></canvas><div class="w hgrid"><div><p class="eyebrow">{{ s.eyebrow or 'Full-stack · AI agents · Web3' }}</p><p class="hi">Hello, I’m</p><h1 class="hname"><span class="gt">Musa Ali</span></h1><p class="aka">Also known online as <b>Musa Ais</b> (@Musa_Ais)</p><p class="roles" id="rl" data-roles='{{ roles|tojson }}'>&nbsp;</p><p class="lead">{{s.sub}}</p><p class="avail"><span class="dot"></span><span><b>Open to work:</b> {{s.open_short}}. Internships and collaborations welcome.</span></p><p class="cta"><a class="btn" href="/projects/">View projects</a>{% if cv %}<a class="btn ghost" href="/cv.pdf">Download CV</a>{% endif %}<a class="btn ghost" href="mailto:{{s.email}}">Contact</a></p></div><div class="hpic"><img src="/assets/portrait.webp" alt="Portrait of Musa Ali"></div></div></section>
<section class="sec"><h2 class="sh">Let me <span class="gt">introduce</span> myself</h2><div class="intro"><div><p>{{s.bio}}</p><p class="mu">{{s.open_long}}</p></div><div class="stats">{% for c in hstats %}<div class="rv"><b>{{c.v}}</b><span>{{c.l}}</span></div>{% endfor %}</div></div></section>
{% if s.bring %}<h2 class="sh">What I <span class="gt">bring</span></h2><div class="grid">{% for x in s.bring %}<article class="card rv"><h3>{{x.title}}</h3><p>{{x.text}}</p></article>{% endfor %}</div>{% endif %}{% if s.experience %}<h2 class="sh">Experience</h2>{% for e in s.experience %}<article class="card rv exp"><div class="top"><h3>{{e.role}}</h3><span class="tag">{{e.dates}}</span></div><p class="mu">{{e.org}}</p><p>{{e.summary}}</p><p class="mu sm">{{e.stack}}</p>{% if e.url %}<p class="ln"><a href="{{e.url}}" target="_blank" rel="noopener">Visit</a></p>{% endif %}</article>{% endfor %}{% endif %}<h2 class="sh">My recent <span class="gt">works</span></h2>{{ card(P[0],true) }}<div class="grid">{% for p in P[1:4] %}{{ card(p) }}{% endfor %}</div><p><a href="/projects/">All projects →</a></p>
<h2 class="sh">Professional <span class="gt">skillset</span></h2>{% for k in s.skills %}<h3 class="sg">{{k.g}}</h3><div class="pills">{% for t in pills(k.i) %}<span>{{t}}</span>{% endfor %}</div>{% endfor %}
{% if gh %}<h2 class="sh">Days I <span class="gt">code</span></h2><div class="rv">{{ gh|safe }}<p class="mu sm">{{ gh_note }}</p></div>{% endif %}<h2 class="sh">Recognition</h2><ol class="tl">{% for r in s.recognition[:4] %}<li class="rv">{% if r.u %}<a href="{{r.u}}" target="_blank" rel="noopener">{{r.t}}</a>{% else %}{{r.t}}{% endif %}</li>{% endfor %}</ol><p><a href="/about/">More about me →</a></p>
<section class="sec center"><h2 class="sh">Find me <span class="gt">on</span></h2><p class="mu">Feel free to connect with me.</p><p class="ln c"><a class="btn ghost" href="{{s.github}}">GitHub</a><a class="btn ghost" href="{{s.x}}">X</a><a class="btn" href="mailto:{{s.email}}">Email</a></p></section>{% endblock %}''',
'list': '''{% extends 'base' %}{% from 'm' import card %}{% block m %}<h2 class="sh">My recent <span class="gt">works</span></h2><p class="mu">Systems I designed, built and deployed.</p><div class="grid">{% for p in P %}{{ card(p) }}{% endfor %}</div>{% endblock %}''',
'detail': '''{% extends 'base' %}{% block m %}<section class="hero"><p class="tag">{{p.status}}</p><h1>{{p.name}}</h1><p class="lead">{{p.summary}}</p>{% if p.badges %}<p class="bd">{% for b in p.badges %}<span>{{b}}</span>{% endfor %}</p>{% endif %}
<p class="chips">{% for c in p.stats %}<span class="chip"><b>{{c.v}}</b>{{c.l}}</span>{% endfor %}</p><p class="mu sm">{{p.more}}{% if p.slug=='agorafx' %} All figures are {{asof}}.{% endif %}</p></section>
<h2>The problem</h2><p>{{p.problem}}</p><h2>Architecture</h2><ol class="flow">{% for x in p.flow %}<li{% if loop.index0==p.accent %} class="ac"{% endif %}>{{x}}</li>{% endfor %}</ol><p>{{p.how}}</p>
{% if p.image %}<img class="shot" src="/assets/{{p.image}}" alt="{{p.alt}}" loading="lazy">{% endif %}
<h2>Engineering highlights</h2><ul class="hl">{% for h in p.highlights %}<li>{{h}}</li>{% endfor %}</ul><h2>Limits</h2><ul class="hl">{% for h in p.limits %}<li>{{h}}</li>{% endfor %}</ul>
<h2>Links</h2><p class="ln">{% for l in p.links %}<a href="{{l.u}}" target="_blank" rel="noopener">{{l.t}}</a>{% endfor %}</p><p><a href="/projects/{{nxt.slug}}/">Next: {{nxt.name}} →</a></p>{% endblock %}''',
'wlist': '''{% extends 'base' %}{% block m %}<h2 class="sh">Writing</h2><div class="grid">{% for x in posts %}<article class="card rv"><p class="tag">{{x.date}}</p><h3><a href="/writing/{{x.slug}}/">{{x.title}}</a></h3><p>{{x.summary}}</p></article>{% endfor %}</div>{% endblock %}''',
'post': '''{% extends 'base' %}{% block m %}<section class="hero"><p class="tag">{{x.date}}</p><h1>{{x.title}}</h1></section><article class="prose">{% if x.html %}{{ x.html|safe }}{% endif %}{% for t in x.body %}{% if t is string %}<p>{{t}}</p>{% else %}<pre>{{t.code}}</pre>{% endif %}{% endfor %}</article><p><a href="/writing/">← All writing</a></p>{% endblock %}''',
'adm': '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Admin · Musa Ali</title><link rel="stylesheet" href="/style.css"><script>try{var t=localStorage.t;if(t)document.documentElement.dataset.t=t}catch(e){}</script></head><body>
<header class="nav"><div class="w navin"><a class="brand" href="/">← Site</a><nav><a href="/admin/editor/#/assets">Media</a><a href="/admin/editor/">Editor</a><button id="tg" aria-label="Toggle theme">◐</button></nav></div></header>
<main class="w"><section class="hero"><p class="tag">Admin</p><h1>Manage your portfolio</h1><p class="lead">Changes are saved to GitHub and the site redeploys in about a minute.</p><p class="ln"><a href="/admin/editor/">Open editor</a><a href="/" target="_blank" rel="noopener">View live site</a></p></section>
<div class="grid">{% for n,c,k in tiles %}<article class="card"><div class="top"><h3>{{n}}</h3><span class="tag">{{k}}{% if c=='posts' %} published{% endif %}</span></div><p class="ln"><a href="/admin/editor/#/collections/{{c}}">Open</a><a href="/admin/editor/#/collections/{{c}}/new">New</a></p></article>{% endfor %}
<article class="card"><div class="top"><h3>Site settings</h3></div><p class="mu sm">Headline, bio, contact, Open to, Google code.</p><p class="ln"><a href="/admin/editor/#/collections/settings/entries/site">Edit</a></p></article>
<article class="card"><div class="top"><h3>AgoraFX stats</h3></div><p class="mu sm">Users and predictions are edited by hand.</p><p class="ln"><a href="/admin/editor/#/collections/settings/entries/stats">Edit</a></p></article></div>
<p class="mu sm">Last build {{built}}. Sign in with your GitHub token in the editor.</p></main>
<script>document.getElementById('tg').onclick=function(){var d=document.documentElement,c=d.dataset.t||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'),n=c=='dark'?'light':'dark';d.dataset.t=n;try{localStorage.t=n}catch(e){}}</script></body></html>''',
'resume': '''{% extends 'base' %}{% block m %}<h2 class="sh">My <span class="gt">résumé</span></h2><p class="mu">Read it here, or download the PDF.</p><p class="ln"><a class="btn" href="/cv.pdf" download>Download CV</a></p>{% if cvimgs %}{% for i in cvimgs %}<img class="cvp" src="/assets/{{i}}" alt="Résumé, page {{loop.index}}">{% endfor %}{% else %}<object class="pdf" data="/cv.pdf#view=FitH" type="application/pdf"><p>Your browser can’t show the PDF here. <a href="/cv.pdf">Open it</a>.</p></object>{% endif %}<p class="ln"><a class="btn" href="/cv.pdf" download>Download CV</a></p>{% endblock %}''',
'about': '''{% extends 'base' %}{% block m %}<h2 class="sh">Know who <span class="gt">I’m</span></h2><div class="about"><img src="/assets/portrait.webp" alt="Portrait of Musa Ali"><div><p>{{s.bio}}</p><p>{{s.open_long}}</p><p><b>How I build.</b> {{s.how}}</p><p class="ln"><a class="btn" href="mailto:{{s.email}}">Get in touch</a>{% if cv %}<a class="btn ghost" href="/cv.pdf">Download CV</a>{% endif %}</p></div></div>
<h2 class="sh">Professional <span class="gt">skillset</span></h2>{% for k in s.skills %}<h3 class="sg">{{k.g}}</h3><div class="pills">{% for t in pills(k.i) %}<span>{{t}}</span>{% endfor %}</div>{% endfor %}
{% if s.experience %}<h2 class="sh">Experience</h2>{% for e in s.experience %}<article class="card rv exp"><div class="top"><h3>{{e.role}}</h3><span class="tag">{{e.dates}}</span></div><p class="mu">{{e.org}}</p><p>{{e.summary}}</p><p class="mu sm">{{e.stack}}</p>{% if e.url %}<p class="ln"><a href="{{e.url}}" target="_blank" rel="noopener">Visit</a></p>{% endif %}</article>{% endfor %}{% endif %}<h2 class="sh">Education and <span class="gt">community</span></h2><div class="grid"><article class="card rv"><h3>Education</h3><p>{{s.edu}}</p></article><article class="card rv"><h3>Community</h3><p>{{s.community}}</p></article></div>
<h2 class="sh">Recognition</h2><ol class="tl">{% for r in s.recognition %}<li class="rv">{% if r.u %}<a href="{{r.u}}" target="_blank" rel="noopener">{{r.t}}</a>{% else %}{{r.t}}{% endif %}</li>{% endfor %}</ol>
{% if s.certs %}<h2 class="sh">Certificates</h2><ol class="tl">{% for c in s.certs %}<li class="rv">{% if c.url %}<a href="{{c.url}}" target="_blank" rel="noopener">{{c.name}}</a>{% else %}{{c.name}}{% endif %} · {{c.issuer}}{% if c.date %}, {{c.date}}{% endif %}</li>{% endfor %}</ol>{% endif %}{% endblock %}'''}
def heat():
    gf = R / 'data/github.json'
    if not gf.exists(): return '', ''
    days = json.loads(gf.read_text('utf-8')).get('days', {})
    t = datetime.date.today(); s0 = t - datetime.timedelta(days=t.weekday(), weeks=25)
    cells, tot = [], 0
    for w in range(26):
        for d in range(7):
            dt = s0 + datetime.timedelta(days=w * 7 + d)
            if dt > t: continue
            n = days.get(dt.isoformat(), 0); tot += n
            lv = 0 if n == 0 else 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4
            fill = 'var(--bd)' if lv == 0 else 'color-mix(in srgb,var(--ac) %d%%,transparent)' % (25 + lv * 18)
            cells.append('<rect x="%d" y="%d" width="11" height="11" rx="2" style="fill:%s"><title>%s: %d</title></rect>' % (w * 14, d * 14, fill, dt.isoformat(), n))
    return '<svg class="heat" viewBox="0 0 364 98" role="img" aria-label="Public GitHub activity, last 26 weeks">' + ''.join(cells) + '</svg>', '%d public contributions in the last 26 weeks (commits, pull requests and issues).' % tot
env = Environment(loader=DictLoader(T), autoescape=True)
env.globals['asof'] = ASOF
env.globals['gh'], env.globals['gh_note'] = heat()
env.globals['cvimgs'] = sorted(p.name for p in (R / 'static/assets').glob('cv-*.png'))
env.globals['roles'] = S.get('roles') or ['Full-stack developer', 'AI agent engineer', 'Web3 builder', 'x402 agentic payments']
env.globals['hstats'] = S.get('hstats') or [{'v': str(len(P)), 'l': 'Projects built'}, {'v': '2', 'l': 'Hackathon placements'}, {'v': 'Arc and NEAR', 'l': 'Chains shipped on'}]
env.globals['pills'] = lambda t: [x.strip() for x in re.split(r'\s*·\s*|,\s*(?![^()]*\))', t) if x.strip()]
U = S.get('url', '').rstrip('/')
ld = json.dumps({"@context": "https://schema.org", "@type": "Person", "name": "Musa Ali", "alternateName": "Musa Ais", "url": U + '/', "image": U + '/assets/portrait.jpg', "description": S['headline'], "jobTitle": "Independent developer",
    "knowsAbout": ["Smart contracts", "Solidity", "AI agents", "Payments", "Prediction markets", "Python", "Rust"], "sameAs": [S['github'], S['x']]})
PG = []
def out(path, tpl, **k):
    pp = '/' if path == '.' else '/' + path + '/'; PG.append(pp)
    f = D / path / 'index.html'; f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(env.get_template(tpl).render(s=S, P=P, cv=cv, ld=ld, posts=posts, path=pp, **k), 'utf-8')
if D.exists(): shutil.rmtree(D)
shutil.copytree(R / 'static', D)
desc = S['headline']
out('.', 'home', title='Musa Ali (Musa Ais)', desc=desc)
out('projects', 'list', title='Projects · Musa Ali (Musa Ais)', desc=desc)
if cv: out('resume', 'resume', title='Résumé · Musa Ali (Musa Ais)', desc=S['headline'])
out('about', 'about', title='About · Musa Ali (Musa Ais)', desc=desc)
if posts:
    out('writing', 'wlist', title='Writing · Musa Ali (Musa Ais)', desc=desc)
    for x in posts:
        out('writing/' + x['slug'], 'post', x=x, title=x['title'] + ' · Musa Ali (Musa Ais)', desc=x['summary'])
det = [p for p in P if p['detail']]
for i, p in enumerate(det):
    out('projects/' + p['slug'], 'detail', p=p, nxt=det[(i + 1) % len(det)], title=p['name'] + ' · Musa Ali (Musa Ais)', desc=p['summary'])
(D / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{U}{x}</loc></url>' for x in PG) + '</urlset>', 'utf-8')
(D / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {U}/sitemap.xml\n', 'utf-8')
tiles = [('Projects', 'projects', len(P)), ('Writing', 'posts', sum(1 for x in _q if x.get('published'))), ('Skills', 'skills', len(S['skills'])), ('Recognition', 'recognition', len(S['recognition'])), ('Certificates', 'certs', len(S.get('certs', []))), ('Experience', 'experience', len(S.get('experience', []))), ('What I bring', 'bring', len(S.get('bring', [])))]
(D / 'admin').mkdir(exist_ok=True)
(D / 'admin' / 'index.html').write_text(env.get_template('adm').render(tiles=tiles, built=datetime.date.today().isoformat()), 'utf-8')
print('built', len(list(D.rglob('*.html'))), 'pages')
