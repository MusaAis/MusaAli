"""Generate static/cv.pdf from the same data the website uses.

    pip install -r requirements-dev.txt
    python scripts/build_cv.py

The output is deterministic: the same data produces the same bytes, so the nightly
job only commits a new PDF when something actually changed.
"""
import datetime, os, sys
from pathlib import Path
from xml.sax.saxutils import escape

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / 'scripts'))
import sitedata
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

INK, MUTED, ACCENT, RULE = HexColor('#1B1A17'), HexColor('#5A564D'), HexColor('#A35E00'), HexColor('#E3DFD4')
for name, file in (('Inter', 'Inter-400.ttf'), ('Inter-Semi', 'Inter-600.ttf')):
    pdfmetrics.registerFont(TTFont(name, str(R / 'scripts/fonts' / file)))
pdfmetrics.registerFontFamily('Inter', normal='Inter', bold='Inter-Semi', italic='Inter', boldItalic='Inter-Semi')

def style(name, **kw):
    base = dict(fontName='Inter', fontSize=9.2, leading=12.6, textColor=INK, linkUnderline=1, underlineWidth=0.4)
    base.update(kw)
    return ParagraphStyle(name, **base)

ST = {
    'eyebrow': style('eyebrow', fontName='Inter-Semi', fontSize=8, leading=10, textColor=ACCENT),
    'name': style('name', fontName='Inter-Semi', fontSize=25, leading=28, spaceBefore=2),
    'tag': style('tag', fontSize=11, leading=15, textColor=MUTED),
    'contact': style('contact', fontSize=8.8, leading=12, textColor=MUTED, spaceBefore=3),
    'h': style('h', fontName='Inter-Semi', fontSize=8.2, leading=10, textColor=ACCENT, spaceBefore=10, spaceAfter=2),
    'body': style('body'),
    'item': style('item', fontName='Inter-Semi', spaceBefore=4.5),
    'meta': style('meta', fontSize=8.4, leading=11.4, textColor=MUTED),
    'foot': style('foot', fontSize=8, leading=11, textColor=MUTED, spaceBefore=10),
}

def link(text, url, color=None):
    c = f' color="{color}"' if color else ''
    return f'<a href="{escape(url)}"{c}>{escape(text)}</a>'

def contact_line(items):
    return '  |  '.join(link(t, u, '#5A564D') if u else escape(t) for t, u in items)

def story(m):
    s = [Paragraph(escape(m['eyebrow']), ST['eyebrow']), Paragraph(escape(m['name']), ST['name']),
         Paragraph(escape(m['tagline']), ST['tag']), Paragraph(contact_line(m['contact']), ST['contact'])]
    def head(t):
        s.append(Paragraph(t.upper(), ST['h']))
        s.append(HRFlowable(width='100%', thickness=0.5, color=RULE, spaceBefore=0, spaceAfter=4))
    head('Summary'); s.append(Paragraph(escape(m['summary']), ST['body']))
    head('Experience')
    for e in m['experience']:
        s.append(Paragraph(f'{escape(e["role"])} <font name="Inter" color="#5A564D" size="8.6">{escape(e["dates"])}</font>', ST['item']))
        s.append(Paragraph(escape(e['text']), ST['body']))
    head('Projects')
    for p in m['projects']:
        block = [Paragraph(f'{escape(p["name"])} <font name="Inter" color="#5A564D" size="8.6">({escape(p["status"])})</font>', ST['item']),
                 Paragraph(escape(p['text']), ST['body'])]
        if p['metrics']:
            block.append(Paragraph(escape(p['metrics']), ST['meta']))
        if p['links']:
            block.append(Paragraph('  |  '.join(link(t, u, '#A35E00') for t, u in p['links']), ST['meta']))
        s.append(KeepTogether(block))
    head('Education'); s.append(Paragraph(escape(m['education']), ST['body']))
    head('Technical depth')
    s.append(Paragraph(' '.join(f'<b>{escape(g)}:</b> {escape(i)}.' for g, i in m['tech']), ST['body']))
    head('Recognition and community')
    s.append(Paragraph('  |  '.join(escape(r) for r in m['recognition']), ST['body']))
    t, u = m['footnote_link']
    s.append(Paragraph(f'{escape(m["footnote"])} {link(t, u, "#A35E00")}', ST['foot']))
    return s

def stamp(m):
    try:
        d = datetime.datetime.fromisoformat(m['stamp'] if len(m['stamp']) > 7 else (m['stamp'] + '-01'))
    except ValueError:
        d = datetime.datetime(2026, 1, 1)
    return d.replace(tzinfo=datetime.timezone.utc).timestamp()

def build(out=None):
    D = sitedata.load(R)
    m = sitedata.cv_model(R, D)
    if m is None:
        sys.exit('data/cv.json is missing')
    # ReportLab reads SOURCE_DATE_EPOCH, so the PDF dates follow the data, not the clock.
    os.environ['SOURCE_DATE_EPOCH'] = str(int(stamp(m)))

    class Canvas(rl_canvas.Canvas):
        def __init__(self, *a, **k):
            k.update(invariant=1, lang='en', initialFontName='Inter')
            super().__init__(*a, **k)
    out = Path(out or R / 'static/cv.pdf')
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=42, rightMargin=42, topMargin=38, bottomMargin=34,
                            title=f'{m["name"]} CV', author='Musa Ali', subject='Curriculum vitae',
                            keywords='full-stack, AI agents, Web3, x402, Solidity, Python', creator='scripts/build_cv.py')
    doc.build(story(m), canvasmaker=Canvas)
    return out

if __name__ == '__main__':
    print('wrote', build())
