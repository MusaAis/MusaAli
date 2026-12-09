import json, re, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent


def pages(dist):
    return [p for p in dist.rglob('index.html') if 'admin' not in p.parts]


def test_one_h1_per_page(dist):
    for p in pages(dist) + [dist / '404.html']:
        assert len(re.findall(r'<h1[ >]', p.read_text('utf-8'))) == 1, p


def test_og_url_matches_canonical(dist):
    for p in pages(dist):
        h = p.read_text('utf-8')
        can = re.search(r'rel="canonical" href="([^"]+)"', h).group(1)
        assert re.search(r'property="og:url" content="([^"]+)"', h).group(1) == can, p
        assert 'og.png' in h and 'summary_large_image' in h and 'og:type' in h


def test_404_is_noindex_and_not_in_sitemap(dist):
    h = (dist / '404.html').read_text('utf-8')
    assert 'noindex' in h and 'rel="canonical"' not in h
    sm = (dist / 'sitemap.xml').read_text('utf-8')
    assert '404' not in sm and '/admin' not in sm


def test_feed_is_valid_xml_with_every_published_post(dist):
    root = ET.fromstring((dist / 'feed.xml').read_bytes())
    items = root.findall('./channel/item')
    published = [json.loads(f.read_text('utf-8')) for f in (ROOT / 'data/posts').glob('*.json')]
    assert len(items) == sum(1 for x in published if x.get('published'))
    assert all(i.find('link').text.startswith('https://') for i in items)


def test_descriptions_are_unique_per_page(dist):
    seen = {}
    for p in pages(dist):
        d = re.search(r'name="description" content="([^"]*)"', p.read_text('utf-8')).group(1)
        if p.parent.name in ('projects', 'resume', 'about', 'writing'):
            assert d not in seen.values(), p
            seen[p] = d


def test_email_changed_everywhere(dist):
    blob = ''.join(p.read_text('utf-8') for p in dist.rglob('*.html'))
    assert 'musaali313@yahoo.com' in blob and 'musa143ais@gmail.com' not in blob
    text = ''.join(pg.extract_text() for pg in PdfReader(ROOT / 'static/cv.pdf').pages)
    assert 'musaali313@yahoo.com' in text and 'musa143ais' not in text


def test_no_stale_cv_image(dist):
    assert 'cv-1.png' not in ''.join(p.read_text('utf-8') for p in dist.rglob('*.html'))


def test_unsupported_settled_claim_is_not_hardcoded(dist):
    st = json.loads((ROOT / 'data/stats.json').read_text('utf-8'))
    html = (dist / 'projects/agorafx/index.html').read_text('utf-8')
    if 'settled' not in st['agorafx']:
        assert 'has been settled' not in html


def test_images_have_the_right_shape():
    og = Image.open(ROOT / 'static/assets/og.png')
    fav = Image.open(ROOT / 'static/assets/favicon.png')
    assert og.size == (1200, 630) and fav.size[0] == fav.size[1]
    assert (ROOT / 'static/assets/favicon.png').stat().st_size < 20_000


def test_cv_pdf_is_one_page_linked_and_embeds_fonts():
    r = PdfReader(ROOT / 'static/cv.pdf')
    assert len(r.pages) == 1
    links = [a.get_object()['/A']['/URI'] for a in r.pages[0]['/Annots']]
    assert len(links) >= 12 and any('musaali.vercel.app' in u for u in links)
    fonts = r.pages[0]['/Resources']['/Font']
    for f in fonts.values():
        assert '/FontFile2' in f.get_object()['/DescendantFonts'][0].get_object()['/FontDescriptor'] \
            if '/DescendantFonts' in f.get_object() else '/FontDescriptor' in f.get_object()


def test_resume_page_and_cv_share_the_same_projects(dist):
    html = (dist / 'resume/index.html').read_text('utf-8')
    text = ''.join(pg.extract_text() for pg in PdfReader(ROOT / 'static/cv.pdf').pages)
    for name in ('AgoraFX', 'CeedeBooks', 'Bylaw', 'KudiArc', 'Vigil'):
        assert name in html and name in text
