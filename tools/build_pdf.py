#!/usr/bin/env python3
"""Build the rulebook PDF from the Class B chapter files (Phase 2C).

Usage:
  python3 tools/build_pdf.py [--only NN[,NN...]] [--out PATH] [--html-only]

Pipeline: chapter Markdown -> pandoc (commonmark_x) -> structured HTML (one continuous two-column flow per
chapter; banner; sections; examples; tables; icons; cross-reference links; glossary keyword links) ->
WeasyPrint. Layout decisions made by eye live in layout/tuning.json so that the build is repeatable.
Outputs: build/book.html, build/book.pdf and build/pagemap.json (element positions per page). There is one
edition, in full colour on the parchment ground, for the screen and for printing.
A chapter file that does not exist yet is skipped with a warning, so partial builds are possible."""
import argparse, glob, json, os, pathlib, re, subprocess, sys
from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
ORDER = ['00'] + [f'{i:02d}' for i in range(1, 24)]
TUNING = json.loads((ROOT / 'layout/tuning.json').read_text(encoding='utf-8')) if (ROOT / 'layout/tuning.json').exists() else {}
TITLE = 'Dark Souls: The Board Game — Second Edition Rulebook'


def chapter_file(num):
    if num == '21':
        p = ROOT / '12_glossary.md'
        return p if p.exists() else None
    m = sorted(glob.glob(str(ROOT / f'10_manuscript_chapter_{num}_*.md')))
    return pathlib.Path(m[0]) if m else None


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def norm_term(s):
    return s.strip().lower().rstrip('.,;:')


def glossary_heads():
    """Map every accepted spelling of a glossary headword to its anchor slug."""
    gp = ROOT / '12_glossary.md'
    heads = {}
    if not gp.exists():
        return heads
    for h in re.findall(r'^\*\*([^*]+)\*\*', gp.read_text(encoding='utf-8'), re.M):
        key = norm_term(h); slug = 'g-' + slugify(key)
        heads[key] = slug
        m = re.match(r'^(.*?)\s*\(([^)]+)\)\s*$', key)
        if m:
            heads[m.group(1).strip()] = slug; heads[m.group(2).strip()] = slug
    return heads


def lookup_term(term, heads):
    t = norm_term(term)
    for cand in (t, t[:-1] if t.endswith('s') else None, t[:-2] if t.endswith('ed') else None, t + 'd',
                 (t[:-1] + 'e') if t else None, t[:-3] if t.endswith('ing') else None, (t[:-3] + 'e') if t.endswith('ing') else None,
                 t[:-2] if t.endswith('es') else None):
        if cand and cand in heads:
            return heads[cand]
    return None


def preprocess(md):
    """Markdown fixes before pandoc: numbered sub-steps (4.1.) become their own paragraph inside the list item."""
    out = []
    for line in md.splitlines():
        m = re.match(r'^(\s{2,})(\d+\.\d+)\.?\s+(.*)$', line)
        if m:
            out += ['', f'    @@SUB:{m.group(2)}@@ {m.group(3)}', '']
        else:
            out.append(line)
    return '\n'.join(out) + '\n'


def pandoc(md):
    r = subprocess.run(['pandoc', '-f', 'commonmark_x', '-t', 'html5', '--wrap=none'], input=md, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('pandoc failed: ' + r.stderr)
    html = r.stdout
    html = re.sub(r'\{\{icon:([a-z0-9-]+)\}\}', lambda m: icon_tag(m.group(1)), html)
    html = re.sub(r'(<p>)?@@SUB:([\d.]+)@@ ', lambda m: f'<p class="substep"><span class="sn">{m.group(2)}</span> ', html)
    html = html.replace('\u221e', '<span class="sym">\u221e</span>')   # the body face has no infinity sign
    return html


MISSING_ICONS = set()
NO_ENDMARK = set(TUNING.get('no_endmark', []))   # chapters whose closing ornament would otherwise sit alone on a new page (or, set in
                                                 # the tuning file, would push the chapter's text off its opening page)
END_FREE = {}         # chapter id -> points of empty page under its closing ornament (measured on the first pass)
NO_PANEL = set()      # chapters whose gallery did not fit after all (verified on the second pass)
PAGE_FOOT = 742.0     # y of the foot of the text block, in points (792 - 50)
SEC_BREAK = {}        # section id -> 'page' | 'column': numbered sections that start a new page or column
SEC_FIXED = set()     # section ids already weighed and left where they fall
PLATES = {}           # section id -> art plate set in the room left before that section's break
NO_PLATE = set()      # section ids whose plate did not fit after all
FRONT = {}            # chapter id -> {'wide', 'h'}: the shape and height chosen for its frontispiece
FOOT = {}             # section id -> points of room at the foot of the page before its page break, for a foot gallery
GAPS = {}             # section id -> points of empty column before its break (measured when its picture is chosen)
ATTOP = set()         # headings that open a column after an unforced break: set flush with the column head
ATTOP_FORCE = set()   # headings that, once flush, would fit at the foot of the column before: pinned to the column head
ATTOP_NEVER = set()   # headings whose pin left a hole in the column before: left with their normal space for good
_SS = TUNING.get('section_starts') if isinstance(TUNING.get('section_starts'), dict) else {}
T_PAGE = float(_SS.get('page', 600))     # a section in the right column with this much column left, or less, starts a new page
T_COL = float(_SS.get('column', 345))    # a section in the left column with this much column left, or less, starts the next column
T_LAST = float(_SS.get('last', 400))     # a chapter's closing section shorter than this (both columns together) never starts a new page
COL_W = 252.0
PT_PER_PX = 72 / 150  # no image is set larger than 150 ppi allows
_SIZES = {}


def img_size(file):
    if file not in _SIZES:
        from PIL import Image
        with Image.open(ROOT / file) as im:
            _SIZES[file] = im.size
    return _SIZES[file]


_CUTOUT = {}


def is_cutout(file):
    """True for a picture with a transparent ground (a miniature, a token): it has no edge to align."""
    if file not in _CUTOUT:
        from PIL import Image
        with Image.open(ROOT / file) as im:
            _CUTOUT[file] = im.mode in ('RGBA', 'LA') and im.getchannel('A').getextrema()[0] < 128
    return _CUTOUT[file]


def is_object(file):
    """A miniature, token, card or dashboard: a thing shown at its own size, not a painting that fills the measure."""
    return is_cutout(file) or '/frames/' in file or '/photography/' in file


def hero_caption(file):
    stem = re.sub(r'^ast-\d+-', '', pathlib.Path(file).stem)
    caps = TUNING.get('captions', {})
    if '/art/' in file or stem in caps:        # paintings carry no caption unless one is given for the file
        return caps.get(stem, '')
    for prefix in ('', 'expansion-miniature-', 'miniature-', 'token-', 'game-tile-'):
        if stem.startswith(prefix) and stem[len(prefix):] in caps:
            return caps[stem[len(prefix):]]
    stem = re.sub(r'^(expansion-)?(miniature-)?(character-)?', '', stem)
    return ' '.join(w.capitalize() for w in stem.split('-'))


def cap_width(file):
    """Width a gallery caption needs on one line (6.1 pt capitals with tracking), up to 150 pt; longer captions wrap."""
    return min(150.0, len(hero_caption(file) or '') * 4.75 + 4)


def front_choices(art, wide):
    """The shapes and heights a chapter's painting may take, the preferred one first. In a column it is as wide as
    the column or, for an upright painting, up to 400 pt tall; it may be made smaller, down to three fifths. A broad
    painting may also stand across the measure. Whichever is chosen, the painting is whole."""
    pw, ph = img_size(art['file'])
    if wide:
        h0 = min(float(art.get('max_h', 300)), ph * PT_PER_PX, 520.0 * ph / pw)
        return [{'wide': True, 'h': round(h0 * k, 1)} for k in (1.0, 0.86, 0.72)]
    h0 = min(float(art.get('max_h', 400)), ph * PT_PER_PX, COL_W * ph / pw)
    out = [{'wide': False, 'h': round(h0 * k, 1)} for k in (1.0, 0.86, 0.72, 0.6)]
    if pw / ph >= 1.3 and pw * PT_PER_PX >= 440:
        hw = min(300.0, ph * PT_PER_PX, 520.0 * ph / pw)
        out += [{'wide': True, 'h': round(hw * k, 1)} for k in (1.0, 0.8)]
    return out


def frontispiece(soup, cid, art, wide):
    """A chapter's painting, whole and in its own shape: at the head of the first column, or across the measure
    (`span: full`, or the planner's choice in FRONT). Never cropped and never enlarged beyond 150 ppi; a tall
    painting is made narrower, not cut."""
    pw, ph = img_size(art['file'])
    pick = FRONT.get(cid) or front_choices(art, wide)[0]
    wide = pick['wide']; h = pick['h']; w = h * pw / ph
    div = soup.new_tag('div', id=f'front-{cid}'); div['class'] = ['frontis'] + (['wide'] if wide else [])
    im = soup.new_tag('img', src=art['file'], alt=''); im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt'
    div.append(framed(soup, im, w, h)); return div, wide


def end_panel(soup, cid, key, taken=()):
    """A gallery of product images that fills the empty foot of a chapter's last page. Its rows are sized from
    the room measured on the first pass (END_FREE), and it is anchored to the foot of the text block. Pictures
    already shown in the chapter's foot galleries (`taken`) are not shown again."""
    spec = TUNING.get('heroes', {}).get(key, {})
    pool = [f for f in spec.get('end') or [] if f not in taken]
    free = END_FREE.get(cid, 0)
    avail = free - 22
    art = spec.get('end_art')
    if not pool and art and cid not in NO_PANEL and avail >= 190:
        # a chapter with no product pictures of its own closes on a painting: whole, in its own shape, as large
        # as the room under the closing ornament allows
        pw, ph = img_size(art['file'])
        h = min(avail - 8, float(art.get('max_h', 330)), ph * PT_PER_PX, 520.0 * ph / pw); w = h * pw / ph
        panel = soup.new_tag('div', id=f'panel-{cid}'); panel['class'] = ['endpanel', 'endart']
        spare = free - h - 6
        panel['style'] = f'margin-top:{max(12.0, spare if spare < 70 else 20.0):.1f}pt'
        im = soup.new_tag('img', src=art['file'], alt=''); im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt'
        panel.append(framed(soup, im, w, h))
        return panel
    if not pool or cid in NO_PANEL or avail < 92:
        return None
    got = gallery(soup, f'panel-{cid}', pool, free, spec)
    return got[0] if got else None


def gallery(soup, pid, pool, free, spec, foot=False):
    """Rows of product images, captioned, centred on the measure, for `free` points of room. Returns the panel and
    the files it shows, or None. A foot gallery (`foot`) stands in the room a section leaves at the foot of a
    page when it starts the next one: one row, standing on the foot of the text block."""
    avail = free - (26 if foot else 22)
    width, pad, cap_h, gap = 520.0, 18.0, 19.0, 12.0
    nrows = 1 if foot else spec.get('rows') or (1 if avail < 250 else 2 if avail < 470 else 3)
    if spec.get('caption') and not foot:
        avail -= cap_h
    shown_n = None
    while True:
        row_h = min((avail - nrows * cap_h - (nrows - 1) * gap) / nrows, float(spec.get('max_row', 178.0)) if not foot else min(float(spec.get('max_row', 150.0)), 190.0))
        rows, cur, curw = [], [], 0.0
        scales = TUNING.get('gallery_scale', {})        # a model smaller than its neighbours is shown smaller
        for f in pool:
            pw, ph = img_size(f)
            dh = min(row_h, ph * PT_PER_PX) * scales.get(re.sub(r'^ast-\d+-', '', pathlib.Path(f).stem), 1.0); dw = pw * dh / ph
            if dw > width - pad:
                dw = width - pad; dh = ph * dw / pw
            cw = max(dw, cap_width(f))        # a cell is as wide as its image or its caption, whichever is wider
            if foot and cur and curw + cw + pad > width:
                continue                      # a foot gallery is one row: a picture too wide for what is left is passed over
            if cur and curw + cw + pad > width:
                rows.append(cur); cur, curw = [], 0.0
                if len(rows) == nrows:
                    break
            cur.append((f, dw, dh, cw)); curw += cw + pad
        if cur and len(rows) < nrows:
            rows.append(cur)
        n_now = sum(len(r) for r in rows)
        if shown_n is not None and n_now < shown_n[0]:
            nrows, shown_n = shown_n[1], (0, 0); continue          # larger pictures left one out: as first planned
        if foot or len(rows) >= nrows or not rows or shown_n is not None:
            break
        shown_n, nrows = (n_now, nrows), len(rows)                # once more, sized for the rows used
    if not rows or row_h < 56:
        return None
    if foot and sum(d[3] + pad for d in rows[0]) < 0.42 * width:
        return None                      # one small picture alone at the foot of a page looks lost
    if len(rows) > 1:   # share the images evenly between the rows when the even split also fits the measure
        flat = [d for r in rows for d in r]; n = len(rows); q, rem = divmod(len(flat), n)
        even, i = [], 0
        for k in range(n):
            size = q + (1 if k < rem else 0); even.append(flat[i:i + size]); i += size
        if all(r and sum(d[3] + pad for d in r) <= width for r in even):
            rows = even
    total = sum(max(d[2] for d in r) + (cap_h if any(hero_caption(d[0]) for d in r) else 0) for r in rows) + gap * (len(rows) - 1)
    if spec.get('caption') and not foot:
        total += cap_h
    panel = soup.new_tag('div', id=pid); panel['class'] = ['endpanel'] + (['footgal'] if foot else [])
    spare = free - total - 6
    # a gallery that nearly fills the room stands on the foot of the text block; a smaller one follows the
    # closing ornament, so that the empty room collects at the foot of the page
    panel['style'] = f'margin-top:{max(20.0, spare - 2):.1f}pt' if foot else f'margin-top:{max(12.0, spare if spare < 70 else 20.0):.1f}pt'
    for i, r in enumerate(rows):
        row = soup.new_tag('div'); row['class'] = 'prow'
        if i: row['style'] = f'margin-top:{gap}pt'
        caps = any(hero_caption(d[0]) for d in r)
        for f, dw, dh, cw in r:
            cell = soup.new_tag('div'); cell['class'] = 'pf'
            im = soup.new_tag('img', src=f, alt=hero_caption(f) or ''); im['style'] = f'width:{dw:.1f}pt;height:{dh:.1f}pt'
            turn = TUNING.get('gallery_rotate', {}).get(re.sub(r'^ast-\d+-', '', pathlib.Path(f).stem))
            if turn: im['style'] += f';transform:rotate({turn}deg)'      # a component photographed upside down
            cell.append(framed(soup, im, dw, dh) if '/art/' in f and not is_cutout(f) and not turn else im)
            if caps:
                c = soup.new_tag('div'); c['class'] = 'pc'; c['style'] = f'width:{cw:.0f}pt'; c.string = hero_caption(f) or '\u00a0'
                cell.append(c)
            row.append(cell)
        panel.append(row)
    if spec.get('caption') and not foot:
        c = soup.new_tag('div'); c['class'] = ['pc', 'pcall']; c.string = spec['caption']; panel.append(c)
    return panel, [d[0] for r in rows for d in r], total


def icon_tag(slug):
    p = ROOT / 'assets/icons' / f'{slug}.png'
    if not p.exists():
        MISSING_ICONS.add(slug); return ''
    alt = slug.split('-', 2)[2].replace('-', ' ') if slug.count('-') >= 2 else slug
    return f'<img class="icon" src="build/icons/{slug}.png" alt="{alt} icon">'


def split_h1(md):
    """A file may hold several chapters (the appendices): split before each level-one heading."""
    parts, cur = [], []
    for line in md.splitlines():
        if line.startswith('# ') and cur and any(l.strip() for l in cur):
            parts.append('\n'.join(cur)); cur = []
        cur.append(line)
    parts.append('\n'.join(cur))
    return [p for p in parts if p.strip()]


class Chapter:
    def __init__(self, num, md):
        self.num = num
        self.soup = BeautifulSoup(pandoc(preprocess(md)), 'html.parser')
        h1 = self.soup.find('h1')
        self.h1_text = h1.get_text(' ', strip=True) if h1 else ''
        m = re.match(r'^(\d+)\.\s+(.*)$', self.h1_text)
        a = re.match(r'^Appendix ([A-Z])\.\s+(.*)$', self.h1_text)
        if m:
            self.kind, self.label, self.title = 'chapter', m.group(1), m.group(2); self.id = f'ch-{self.label}'; self.kicker = f'Chapter {self.label}'
        elif a:
            self.kind, self.label, self.title = 'appendix', a.group(1), a.group(2); self.id = f'app-{self.label.lower()}'; self.kicker = f'Appendix {self.label}'
        else:
            self.kind, self.label, self.title = 'front', '', self.h1_text; self.id = 'front'; self.kicker = ''
        self.sections = []   # (id, number, title)
        self.ids = {self.id}

    def structure(self, heads):
        soup = self.soup
        h1 = soup.find('h1')
        if h1:
            h1.extract()
        nodes = [n for n in list(soup.contents) if not (isinstance(n, NavigableString) and not n.strip())]
        lead, secs, cur = [], [], None
        for n in nodes:
            n.extract()
            if isinstance(n, Tag) and n.name == 'h2':
                cur = [n]; secs.append(cur)
            elif cur is None:
                lead.append(n)
            else:
                cur.append(n)
        key = self.num if self.kind != 'appendix' else f'app-{self.label.lower()}'
        flow_cls = ['flow']
        if key in TUNING.get('single_column', []): flow_cls.append('single')
        if key in TUNING.get('ref_chapters', []): flow_cls.append('ref')
        if key in TUNING.get('small_type', []): flow_cls.append('small')
        sec = soup.new_tag('section', id=self.id); sec['class'] = ['chapter', f'ch{key}']
        # The opener: the kicker and the title, centred between two knotted rules as in the published rulebooks.
        # The chapter's painting follows it whole, as a frontispiece (see `frontispiece`).
        banner = soup.new_tag('header'); banner['class'] = 'banner'
        kt = soup.new_tag('div'); kt['class'] = 'ktitle'
        kick = soup.new_tag('div'); kick['class'] = 'kicker'; kick.string = self.kicker
        nh1 = soup.new_tag('h1'); nh1.string = self.title
        nh1['data-running'] = f'{self.label}  ·  {self.title}' if self.kind == 'chapter' else f'{self.kicker}  ·  {self.title}'
        nh1['data-bookmark'] = f'{self.label}. {self.title}' if self.kind == 'chapter' else f'{self.kicker}. {self.title}'
        row = soup.new_tag('div'); row['class'] = 'trow'
        for side in ('l', 'r'):
            arm = soup.new_tag('div'); arm['class'] = ['tarm', side]
            knot = soup.new_tag('i'); knot['class'] = 'kn'; line = soup.new_tag('span')
            for part in ((knot, line) if side == 'l' else (line, knot)): arm.append(part)
            if side == 'l': row.append(arm); row.append(nh1)
            else: row.append(arm)
        kt.append(kick); kt.append(row); banner.append(kt); sec.append(banner)
        hdr = TUNING.get('heroes', {}).get(key, {}).get('header')
        # a short lead of plain paragraphs sits under the banner, before the flow; anything else joins the flow
        lead_text = ''.join(n.get_text() for n in lead if isinstance(n, Tag))
        # the chapter's in-voice opening (its first plain paragraph) is set as a centred lead under the banner;
        # definitions and rules that precede the first section join the two-column flow
        tags = [n for n in lead if isinstance(n, Tag)]
        first = tags[0] if tags else None
        is_intro = (self.kind == 'chapter' and (secs or key not in TUNING.get('single_column', [])) and first is not None and first.name == 'p' and len(first.get_text()) <= 560
                    and not (first.contents and isinstance(first.contents[0], Tag) and first.contents[0].name == 'strong'))
        if is_intro:
            intro = soup.new_tag('div'); intro['class'] = 'intro'
            intro.append(first.extract())
            sec.append(intro); lead = [n for n in lead if n is not first and not (isinstance(n, NavigableString) and not n.strip())]
        for fig in figures_for(soup, key, 'top'):
            sec.append(fig)
        flow = soup.new_tag('div', id='flow-' + self.id); flow['class'] = flow_cls
        if hdr:
            pic, wide = frontispiece(soup, self.id, hdr, hdr.get('span') == 'full' or 'single' in flow_cls or 'ref' in flow_cls)
            (sec if wide else flow).append(pic)
        shown, nflow = [], 1                 # pictures shown in this chapter's foot galleries; flows so far
        if lead:
            d = soup.new_tag('div'); d['class'] = ['sec', 'lead']
            for n in lead: d.append(n)
            flow.append(d)
        for group in secs:
            h2 = group[0]
            text = h2.get_text(' ', strip=True)
            m = re.match(r'^(\d+\.\d+)\s+(.*)$', text)
            if m:
                sid = 'sec-' + m.group(1).replace('.', '-'); num, title = m.group(1), m.group(2)
                h2.clear(); sp = soup.new_tag('span'); sp['class'] = 'secnum'; sp.string = num; h2.append(sp); h2.append(' ' + title)
            else:
                sid = f'{self.id}-{slugify(text)}'; num, title = '', text
            h2['id'] = sid; self.ids.add(sid); self.sections.append((sid, num, title))
            d = soup.new_tag('div', id='box-' + sid); d['class'] = ['sec'] + ({'page': ['newpage'], 'column': ['newcol']}.get(SEC_BREAK.get(sid), []))
            for n in group: d.append(n)
            if SEC_BREAK.get(sid) == 'page' and _SS.get('mode') == 'whole' and flow.contents:
                # A section moved to the next page ends the flow before it, so that the two columns above end
                # level and the room given up lies across the foot of the page. Where that room is deep (FOOT)
                # it holds a row of the chapter's components.
                spec_ = TUNING.get('heroes', {}).get(key, {})
                got = gallery(soup, 'foot-' + sid, [f for f in spec_.get('foot') or spec_.get('end') or [] if f not in shown], FOOT[sid], spec_, foot=True) if sid in FOOT else None
                sec.append(flow)
                if got:
                    sec.append(got[0]); shown += got[1]
                nflow += 1
                flow = soup.new_tag('div', id=f'flow-{self.id}-{nflow}'); flow['class'] = flow_cls + ['cont']
                d['class'] = ['sec']
            plate = PLATES.get(sid)
            if plate and sid not in NO_PLATE and flow.contents:
                flow.contents[-1].append(plate_tag(soup, sid, plate))    # stands at the foot of the section before the break
            for h3 in d.find_all('h3'):
                h3['id'] = f'{sid}-{slugify(h3.get_text(" ", strip=True))}'; self.ids.add(h3['id'])
            flow.append(d)
            for fig in figures_for(soup, sid, 'in'):
                place_in_section(d, fig)
            for fig in figures_for(soup, sid, 'h3'):       # a figure set directly under a sub-heading of the section
                want = fig.attrs.pop('data-heading')
                h3 = next((h for h in d.find_all('h3') if h.get_text(' ', strip=True) == want), None)
                if h3 is not None:
                    h3.insert_after(fig)
        sec.append(flow)
        spec_h = TUNING.get('heroes', {}).get(key, {})
        for fig in figures_for(soup, key, 'end'):
            sec.append(fig)
        if self.id not in NO_ENDMARK:
            end = soup.new_tag('div', id=f'end-{self.id}'); end['class'] = 'endmark'
            end.append(soup.new_tag('img', src='assets/ornaments/ast-0082-section-divider-knot-rule-knot.png', alt=''))
            sec.append(end)
            panel = end_panel(soup, self.id, key, shown) if not spec_h.get('end_page') else None
            if panel is not None:
                sec.append(panel)
        if spec_h.get('end_page'):
            # the chapter's component pictures as a plate of their own: the page after the text, the rows set
            # a little above its middle
            room = PAGE_FOOT - 52.0
            got = gallery(soup, f'plate-{self.id}', [f for f in spec_h.get('end') or [] if f not in shown], room, spec_h)
            if got:
                got[0]['class'] = got[0]['class'] + ['endpage']; got[0]['style'] = f"padding-top:{0.36 * max(0.0, room - got[2]):.1f}pt"
                sec.append(got[0])
        soup.append(sec)
        self.decorate(heads)
        self.keep_headings()

    def keep_headings(self):
        """A heading and a short block that follows it travel together (WeasyPrint does not always honour
        break-after: avoid at a column foot)."""
        soup = self.soup
        for h in soup.find_all(['h3', 'h4']):
            nxt = h.find_next_sibling()
            if nxt is None or nxt.name in ('h2', 'h3', 'h4') or (h.parent and 'keep' in (h.parent.get('class') or [])):
                continue
            short = len(nxt.get_text()) < 260 and nxt.name in ('p', 'ol', 'ul', 'div')
            if short:
                w = soup.new_tag('div'); w['class'] = 'keep'; h.wrap(w); w.append(nxt.extract())

    def decorate(self, heads):
        for h in self.soup.find_all(['h2', 'h3']):
            if h.get('id') in ATTOP or h.get('id') in ATTOP_FORCE:
                h['class'] = (h.get('class') or []) + ['attop'] + (['forcecol'] if h.get('id') in ATTOP_FORCE else [])
        for h in self.soup.find_all('h3'):
            if len(h.get_text()) > 36:      # a long sub-heading is set tighter, so that it keeps to one line
                h['class'] = (h.get('class') or []) + ['long']
        soup = self.soup
        # every table row carries an id, so that the page map shows where each row fell (QA: widow and orphan rows)
        for ti, tb in enumerate(soup.find_all('table'), 1):
            for ri, tr in enumerate(tb.find_all('tr')):
                tr['id'] = f'{self.id}-t{ti}-r{ri}'
        is_gloss = self.num == '21'; is_faq = self.num == '22'
        for p in soup.find_all('p'):
            first = next((c for c in p.contents if not (isinstance(c, NavigableString) and not c.strip())), None)
            if isinstance(first, Tag) and first.name == 'em' and first.get_text().strip().lower().startswith('example'):
                box = soup.new_tag('div'); box['class'] = ['example'] + (['short'] if len(p.get_text()) < 480 else [])
                lab = soup.new_tag('span'); lab['class'] = 'exlabel'; lab.string = 'Example'
                first.replace_with(lab); p.wrap(box)
            elif isinstance(first, Tag) and first.name == 'strong':
                label = first.get_text().strip()
                if is_faq and label in ('Q.', 'A.'):
                    p['class'] = 'faq-q' if label == 'Q.' else 'faq-a'
                    lab = soup.new_tag('span'); lab['class'] = 'ql'; lab.string = label[0]; first.replace_with(lab)
                elif is_gloss and label.endswith('.'):
                    p['class'] = 'gloss'; gid = heads.get(norm_term(label))
                    if gid: p['id'] = gid; self.ids.add(gid)
                elif label.endswith('.') and 'substep' not in (p.get('class') or []):
                    p['class'] = (p.get('class') or []) + ['defn']
        for t in soup.find_all('table'):
            rows = t.find_all('tr')
            if len(rows) <= 10: t['class'] = 'nobreak'
            # in a reference chapter the sentence that introduces a table stays with it, so that a heading and its
            # sentence are not left at the foot of one page with the table at the head of the next
            prev = t.find_previous_sibling()
            if prev is not None and prev.name == 'p' and t.find_parent(class_='ref'):
                prev['class'] = (prev.get('class') or []) + ['keepnext']
            for cell in t.find_all(['td', 'th']):
                cell.attrs.pop('style', None)
                if re.fullmatch(r'[+−\-]?\d+([./:–]\d+)*( → \d+)?|—|-|∞', cell.get_text(strip=True) or ''):
                    cell['class'] = 'num'
            # a header cell above an all-numeric column is centred too
            body = [r.find_all('td') for r in rows if r.find('td')]
            for i in range(max((len(r) for r in body), default=0)):
                col = [r[i] for r in body if i < len(r)]
                if (len(col) > 2 and sum('num' in (c.get('class') or []) for c in col) >= 0.6 * len(col)
                        and not any(',' in c.get_text() for c in col)):     # a column with a list in it ("1, 1, 2, 2") is set left
                    for c in col: c['class'] = 'num'
            for i in range(max((len(r) for r in body), default=0)):
                col = [r[i] for r in body if i < len(r)]       # a column that mixes numbers and words is set left
                if any('num' in (c.get('class') or []) for c in col) and not all('num' in (c.get('class') or []) for c in col):
                    for c in col: c.attrs.pop('class', None)
            for i, th in enumerate(t.find_all('th')):
                col = [r[i] for r in body if i < len(r)]
                if col and all('num' in (c.get('class') or []) for c in col): th['class'] = 'num'
            # a short value ("Base health + 1") stays on one line, and a column of labels beside columns of
            # numbers takes the room the numbers do not need
            for r in body:
                for c in r:
                    if len(c.get_text(strip=True)) <= 16 and 'num' not in (c.get('class') or []):
                        c['class'] = (c.get('class') or []) + ['nw'] if isinstance(c.get('class'), list) else ['nw']
            ncol = max((len(r) for r in body), default=0)
            if ncol >= 3 and body and all('num' in (c.get('class') or []) for r in body for c in r[1:]) \
                    and max(len(r[0].get_text(strip=True)) for r in body) > 24:
                for r in rows:
                    cells = r.find_all(['td', 'th'])
                    if cells: cells[0]['style'] = 'width:46%'
            heads = [th.get_text(strip=True) for th in t.find_all('th')]
            if heads == ['Section', 'Encounters', 'Boss'] and not any('(' in r[1].get_text() for r in body if len(r) > 1):
                # the campaign tables that list levels only share one grid; one that names its encounters is
                # fitted to its contents, which keeps it short
                t['class'] = ([t['class']] if isinstance(t.get('class'), str) else (t.get('class') or [])) + ['camp']
                for c in t.find_all('td'):
                    if 'nw' in (c.get('class') or []): c['class'] = [k for k in c['class'] if k != 'nw']
            w = soup.new_tag('div'); w['class'] = 'tablewrap'; t.wrap(w)
        self.bind()

    def bind(self):
        """Small bindings a compositor makes by hand: a sentence that introduces a list stays with it; an icon is
        not parted from the word before it or the stop after it; and the last word of a paragraph does not stand
        on a line alone."""
        soup = self.soup
        for lst in soup.find_all(['ul', 'ol']):
            prev = lst.find_previous_sibling()
            if prev is not None and prev.name == 'p' and len(prev.get_text()) <= 220 and lst.parent.name != 'li':
                prev['class'] = (prev.get('class') or []) + ['leadin']
        for img in soup.find_all('img', class_='icon'):
            nxt, prev = img.next_sibling, img.previous_sibling
            m = re.match(r'[.,;:)\u2019]+', str(nxt)) if isinstance(nxt, NavigableString) else None
            if not m or img.find_parent(['table', 'h1', 'h2', 'h3', 'h4']):
                continue
            span = soup.new_tag('span'); span['class'] = 'nb'; img.wrap(span)
            span.append(m.group(0)); nxt.replace_with(str(nxt)[m.end():])
            w = re.search(r'(\S+ )$', str(prev)) if isinstance(prev, NavigableString) else None
            if w:
                prev.replace_with(str(prev)[:w.start()]); span.insert(0, w.group(1))
        for blk in soup.find_all(['p', 'li']):
            if blk.find_parent(['table', 'figure']) or len(blk.get_text()) < 70:
                continue
            if blk.name == 'li' and blk.find(['p', 'ul', 'ol']):
                continue
            last = blk.contents[-1] if blk.contents else None
            if not isinstance(last, NavigableString):
                continue
            m = re.match(r'^(.*?)(\S+ \S{1,10})\s*$', str(last), re.S)
            if m:
                span = soup.new_tag('span'); span['class'] = 'nb'; span.string = m.group(2)
                last.replace_with(*[x for x in (m.group(1), span) if x != ''])

    def link(self, all_ids, heads, missing):
        soup = self.soup
        ref = re.compile(r'§(\d+)(?:\.(\d+))?|Appendix ([A-Z])\b')
        for node in list(soup.find_all(string=True)):
            if not isinstance(node, NavigableString) or node.find_parent(['a', 'h1', 'h2', 'h3', 'h4', 'header']):
                continue
            s = str(node)
            if '§' not in s and 'Appendix' not in s:
                continue
            parts, last = [], 0
            for m in ref.finditer(s):
                if m.group(3):
                    target = f'app-{m.group(3).lower()}'
                else:
                    target = f'sec-{m.group(1)}-{m.group(2)}' if m.group(2) else f'ch-{m.group(1)}'
                if target not in all_ids:
                    missing.add((self.h1_text, m.group(0))); continue
                if target == self.id and m.group(3):
                    continue
                parts.append(s[last:m.start()])
                a = soup.new_tag('a', href='#' + target); a['class'] = 'xref'; a.string = m.group(0)
                parts.append(a); last = m.end()
            if parts:
                parts.append(s[last:])
                # two short references side by side ("§16.5, §18.3") stay on one line
                merged, i = [], 0
                while i < len(parts):
                    if (i + 2 < len(parts) and isinstance(parts[i], Tag) and parts[i + 1] in (', ', '; ') and isinstance(parts[i + 2], Tag)
                            and len(parts[i].get_text()) + len(parts[i + 2].get_text()) <= 12):
                        sp = soup.new_tag('span'); sp['class'] = 'xl'
                        sp.append(parts[i]); sp.append(parts[i + 1]); sp.append(parts[i + 2]); merged.append(sp); i += 3
                    else:
                        merged.append(parts[i]); i += 1
                for i in range(1, len(merged)):          # "see §7.5" is not parted
                    w = re.search(r'(\b[Ss]ee |\band |\bor )$', merged[i - 1]) if isinstance(merged[i - 1], str) else None
                    if w and isinstance(merged[i], Tag):
                        sp = soup.new_tag('span'); sp['class'] = 'xl'
                        sp.append(w.group(1)); sp.append(merged[i]); merged[i] = sp; merged[i - 1] = merged[i - 1][:w.start()]
                node.replace_with(*[p for p in merged if p != ''])
        for em in soup.find_all('em'):
            if em.find_parent(['a', 'h1', 'h2', 'h3', 'h4', 'header', 'figcaption']):
                continue
            gid = lookup_term(em.get_text(), heads)
            if gid and gid in all_ids:
                par = em.find_parent('p')
                if par is not None and par.get('id') == gid:
                    continue
                a = soup.new_tag('a', href='#' + gid); a['class'] = 'kw'; em.wrap(a)
        # words the hyphenation dictionary breaks badly ("beha-viour") and names that should not be broken stay whole
        whole = re.compile(r'\b([Bb]ehaviours?|Darkroot|Frostbreath)\b')
        for node in list(soup.find_all(string=True)):
            if not isinstance(node, NavigableString) or node.find_parent(['h1', 'h2', 'h3', 'h4', 'header', 'th', 'td', 'figcaption']):
                continue
            s = str(node)
            if not whole.search(s):
                continue
            parts, last = [], 0
            for m in whole.finditer(s):
                parts.append(s[last:m.start()])
                sp = soup.new_tag('span'); sp['class'] = 'nh'; sp.string = m.group(0); parts.append(sp); last = m.end()
            parts.append(s[last:])
            node.replace_with(*[x for x in parts if x != ''])


def figures_for(soup, key, where):
    """Figures placed by layout/tuning.json: {"figures": [{"file":…, "at":"top|end|in", "chapter"/"section":…, "caption":…, "width":…}]}"""
    out = []
    for f in TUNING.get('figures', []):
        if f.get('at') != where:
            continue
        if (where in ('in', 'h3') and f.get('section') != key) or (where not in ('in', 'h3') and f.get('chapter') != key):
            continue
        fig = soup.new_tag('figure'); fig['id'] = 'fig-' + slugify(pathlib.Path(f['file']).stem)
        if f.get('legend'): fig['class'] = 'legend'
        if f.get('float'): fig['class'] = 'side'        # a small picture beside the lines it shows, costing no depth
        img = soup.new_tag('img', src='build/fig/' + pathlib.Path(f['file']).name, alt=re.sub(r'<[^>]+>', '', f.get('caption', ''))[:120])
        if f.get('width'): img['style'] = f'width: {f["width"]}'
        fig.append(img)
        if f.get('caption'):
            ctext = re.sub(r'(?<![\w.])(\d{1,2}) (?=[A-Z])', '\\1\u00a0', f['caption'])
            cap = soup.new_tag('figcaption'); cap.append(BeautifulSoup(ctext, 'html.parser')); fig.append(cap)
        if where == 'in':
            fig['data-after'] = str(f.get('after', 1))
            out.append(fig)
        elif where == 'h3':
            fig['data-heading'] = f.get('heading', ''); out.append(fig)
        else:
            w = soup.new_tag('div'); w['class'] = 'topfig' if where == 'top' else 'endfig'; w.append(fig); out.append(w)
    return out


def place_in_section(div, fig):
    """Put a column-width figure after the n-th block of its section (never past the section's end)."""
    n = int(fig.attrs.pop('data-after', 1))
    blocks = [c for c in div.children if isinstance(c, Tag) and c.name != 'h2']
    if not blocks or n <= 0:
        div.find('h2').insert_after(fig)
    else:
        at = blocks[min(n, len(blocks)) - 1]; nxt = at.find_next_sibling()
        if at.name == 'p' and nxt is not None and nxt.name in ('ul', 'ol') and len(at.get_text()) <= 220:
            at.insert_before(fig)         # not between a sentence and the list it introduces
        else:
            at.insert_after(fig)


def front_matter(md):
    soup = BeautifulSoup(pandoc(preprocess(md)), 'html.parser')
    parts, cur = {}, None
    title = soup.find('h1').get_text(' ', strip=True)
    for n in soup.contents:
        if isinstance(n, Tag) and n.name == 'h2':
            cur = n.get_text(' ', strip=True); parts[cur] = []
        elif isinstance(n, Tag) and cur:
            parts[cur].append(str(n))
    subtitle = next((k for k in parts if not parts[k]), 'Second Edition Rulebook')
    main, _, rest = title.partition(':')
    cover = f'''<section class="cover"><div class="cscales"></div><div class="ctitle"><div class="c1">{main.strip()}</div><div class="c2">{rest.strip()}</div>
<div class="crule"></div><div class="c3">{subtitle}</div></div><div class="cfoot">An unofficial, non-commercial fan work</div></section>'''
    rule = '<div class="ftrule"><img src="assets/ornaments/ast-0082-section-divider-knot-rule-knot.png" alt=""></div>'
    # The colophon has the page behind the cover to itself, as a copyright page does, and the Foreword opens on the
    # right-hand page after it. With an even number of pages in all, the back cover is then the outside of the last leaf.
    fore = f'''<section class="front colophon-page"><div class="colophon">{rule}{"".join(parts.get("Colophon", []))}</div></section>
<section class="front" id="foreword"><div class="foreword"><h1 class="ft">Foreword</h1>{rule}{"".join(parts.get("Foreword", []))}</div></section>'''
    return cover, fore


def contents(chapters):
    rule = '<div class="ftrule"><img src="assets/ornaments/ast-0082-section-divider-knot-rule-knot.png" alt=""></div>'
    rows = []
    for c in chapters:
        label = c.label if c.kind == 'chapter' else c.label
        head = f'<a class="tch" href="#{c.id}"><span class="tn">{label}</span>{c.title}</a>'
        subs = ''.join(f'<a class="ts" href="#{sid}">{(num + " ") if num else ""}{title}</a>' for sid, num, title in c.sections) \
            if c.num not in TUNING.get('toc_no_sections', []) else ''
        rows.append(f'<div class="tc">{head}{subs}</div>')
    rows.append('<div class="tc"><a class="tch" href="#icon-reference"><span class="tn"></span>Icon Reference</a></div>')
    return f'<section class="front" id="contents"><h1 class="ft">Contents</h1>{rule}<div class="toc">{"".join(rows)}</div></section>'


ICON_NAMES = {
    'primary-spawn-node': 'Spawn node', 'encounter-level-1': 'Level 1 encounter', 'encounter-level-2': 'Level 2 encounter',
    'encounter-level-3': 'Level 3 encounter', 'green-dice': 'Green die', 'aggro-target-skull': 'Character with the aggro token', 'leap': 'Leap',
    'boss-icon-mini-boss-standard-skull': 'Mini-boss', 'boss-icon-main-boss-advanced-crowned-skull': 'Main-boss',
    'treasure-chest': 'Chest', 'barrel': 'Barrel', 'gravestone': 'Gravestone', 'primary-terrain-node': 'Terrain node',
    'trapped-encounter': 'Trapped encounter', 'threat-level': 'Threat', 'taunt': 'Threat (dashboard)', 'behaviour-deck-size': 'Behaviour deck size',
    'block-resist-shield': 'Block and resist values', 'starting-health': 'Health', 'heat-up-point': 'Heat-up point',
    'push-with-damage-satellite-glyph': 'Push with a damage value', 'target-nearest-character': 'Nearest character',
    'enemy-movement-composite-symbol': 'Movement icon', 'turn-90-right': 'Turn 90\u00b0 right', 'turn-90-left': 'Turn 90\u00b0 left', 'turn-around': 'Turn around',
    'enemy-attack-composite-symbol': 'Attack icon', 'area-attack-icon': 'Area attack', 'neutral-boss-arc': 'Neutral arc', 'attack-boss-arc': 'Attack arc',
    'weak-boss-arc': 'Weak arc', 'deal-magical-damage': 'Magical damage', 'one-handed-weapon': 'One-handed weapon', 'weapon-upgrade': 'Weapon upgrade',
    'two-handed-weapon': 'Two-handed weapon', 'armour-upgrade': 'Armour upgrade', 'armour': 'Armour', 'block': 'Block', 'upgrade-slots': 'Upgrade slots',
    'resist': 'Resist', 'black-dice': 'Black die', 'blue-dice': 'Blue die', 'node-attack': 'Node attack and area-of-effect', 'orange-dice': 'Orange die',
    'shaft': 'Shaft', 'shift': 'Shift', 'push-affected-enemies': 'Push', 'attack-range': 'Range', 'repeat-behaviour-or-attack': 'Repeat', 'dodge': 'Dodge',
    'bleed': 'Bleed', 'frostbite': 'Frostbite', 'poison': 'Poison', 'stagger': 'Stagger'}


def icon_reference(chapters):
    """Back-matter page: every rules icon, with its name and the first section that uses it. The icons that only name
    an enemy, a boss or a phantom are not repeated here: chapter 2 lists each beside its owner."""
    first = {}
    for c in chapters:
        for img in c.soup.find_all('img', class_='icon'):
            slug = pathlib.Path(img['src']).stem
            sec = img.find_parent('div', class_='sec')
            h2 = sec.find('h2') if sec else None
            first.setdefault(slug, (h2.get('id') if h2 else c.id, (h2.find('span', class_='secnum').get_text() if h2 and h2.find('span', class_='secnum') else '')))
    for slug in first:                    # an icon of the boss data card is found there, not at its first passing use
        if slug.split('-', 2)[2] in ('heat-up-point', 'behaviour-deck-size'):
            first[slug] = ('sec-15-4', '15.4')
    cells = []
    for slug in sorted(first, key=lambda s: ICON_NAMES.get(s.split('-', 2)[2], s).lower()):
        name = ICON_NAMES.get(slug.split('-', 2)[2])
        if not name: continue
        tid, num = first[slug]
        ref = f' <a class="xref" href="#{tid}">\u00a7{num}</a>' if num else ''
        cells.append(f'<div class="ik"><img src="build/icons/{slug}.png" alt="{name} icon"><span>{name}{ref}</span></div>')
    rule = '<div class="ftrule"><img src="assets/ornaments/ast-0082-section-divider-knot-rule-knot.png" alt=""></div>'
    return f'<section class="front" id="icon-reference"><h1 class="ft">Icon Reference</h1>{rule}<div class="ikgrid">{"".join(cells)}</div></section>'


def back_cover(intro_md, legal=''):
    """Closing page: the title, a painting, the Introduction's opening lines and its last one, and the fan-work
    notice of the colophon, on the back-cover ground (warmed to the parchment by tools/make_layout_assets.py)."""
    paras = [p.strip() for p in re.split(r'\n\s*\n', intro_md) if p.strip() and not p.startswith('#')]
    strip = lambda t: re.sub(r'\(see [^)]*\)', '', re.sub(r'[*_]', '', t)).replace('  ', ' ').replace(' .', '.').replace("'", '\u2019').strip()
    lead = ''.join(f'<p class="bc1">{strip(p)}</p>' for p in paras[:2])
    last = strip(paras[-1]) if len(paras) > 2 else ''
    art = TUNING.get('back_cover_art')
    ornaments = ''.join(f'<i class="cn c{k}"></i>' for k in '1234')
    pic = f'<div class="fr bcart"><img src="{art}" alt="">{ornaments}</div>' if art and (ROOT / art).exists() else ''
    head = ('<div class="bchead"><div class="b1">Dark Souls</div><div class="b2">The Board Game</div>'
            '<div class="b3"><img src="assets/ornaments/ast-0082-section-divider-knot-rule-knot.png" alt=""></div></div>')
    foot = f'<div class="bcfoot">{strip(legal)}</div>' if legal else ''
    return (f'<section class="backcover{" withart" if pic else ""}">{head}{pic}<div class="bc">{lead}<p class="bc2">{last}</p></div>{foot}</section>')


# The book is set on the leaves of a tome (tools/make_layout_assets.py cuts them): a left-hand and a right-hand
# ground, the page edges on the outer side.
# One edition serves the screen and the printer: pictures at up to 300 ppi at their placed size.
IMAGE_PPI = 300
LEAVES = ("<style>@page :left{background:#14110f url('build/tex/leaf_left.jpg') -46pt -52pt/612pt 792pt no-repeat}"
          "@page :right{background:#14110f url('build/tex/leaf_right.jpg') -46pt -52pt/612pt 792pt no-repeat}"
          "@page cover{background:none}@page backcover{background:none}</style>")      # placed from the text block's corner


def corners(soup, box):
    """The four compass ornaments of a framed painting (placed on its corners by the stylesheet)."""
    for k in '1234':
        c = soup.new_tag('i'); c['class'] = ['cn', 'c' + k]; box.append(c)
    return box


def framed(soup, im, w, h, extra=''):
    """A painting in its frame: a box of the picture's own size (so that nothing moves), a keyline and four corners."""
    box = soup.new_tag('div'); box['class'] = 'fr'; box['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt{extra}'
    box.append(im); return corners(soup, box)


def plate_tag(soup, sid, plate):
    """Illustrations set in the room a section break leaves at the foot of a column."""
    div = soup.new_tag('div', id='plate-' + sid); div['class'] = 'plate'; div['style'] = f"margin-top:{plate['mt']:.1f}pt"
    for k, it in enumerate(plate['items']):
        im = soup.new_tag('img', src=it['file'], alt=it.get('caption') or '')
        im['style'] = f"width:{it['w']:.1f}pt;height:{it['h']:.1f}pt" + (';object-fit:cover' if it.get('cover') else '')
        if is_cutout(it['file']):
            if k: im['style'] += ';margin-top:12pt'
            div.append(im)
        else:
            div.append(framed(soup, im, it['w'], it['h'], ';margin-top:12pt' if k else ''))
        if it.get('caption'):
            c = soup.new_tag('div'); c['class'] = 'pc'; c.string = it['caption']; div.append(c)
    return div


def decide_breaks(pm):
    """Weigh, chapter by chapter, the first numbered section not yet weighed. In the `whole` mode (the tuning file's
    `section_starts.mode`) the starts are settled beforehand, chapter by chapter, in `_plan_whole`, and nothing is
    added here; the older rule follows. A section that would start part
    way down the right column starts a new page instead, and one that would start low in the left column starts
    the right column, when the room given up is no more than T_PAGE or T_COL. A section already at the head of
    a page or column, or close under it, stays. One new break per chapter per pass, since a break moves
    everything after it. Returns True if a break was added."""
    by_ch = {}; col_top = {}
    for e in pm:
        if e['tag'] == 'h2' and re.match(r'sec-\d+-\d+$', e['id']):
            hs = by_ch.setdefault(e['id'].split('-')[1], [])
            if not hs or hs[-1]['id'] != e['id']:
                hs.append(e)
        elif e['tag'] == 'div' and e['id'].startswith('flow-'):
            col_top.setdefault(e['page'], e['y'])          # where the columns begin on that page
    added = False
    box_h = {}; box_pages = {}
    for e in pm:
        if e['tag'] == 'div' and e['id'].startswith('box-'):
            box_h[e['id']] = box_h.get(e['id'], 0.0) + e['h']
            box_pages.setdefault(e['id'], set()).add(e['page'])
    whole = _SS.get('mode') == 'whole'
    for ch, hs in by_ch.items():
        for i, h in enumerate(hs):
            sid = h['id']
            if i == 0 or sid in SEC_BREAK or sid in SEC_FIXED:
                continue
            if sid in _SS.get('never', []):
                SEC_FIXED.add(sid); continue
            if _SS.get('force', {}).get(sid) in ('page', 'column'):
                SEC_BREAK[sid] = _SS['force'][sid]; added = True; break
            left = h['x'] < 300; room = PAGE_FOOT - h['y']
            down = h['y'] - col_top.get(h['page'], 52.0)       # distance below the head of the column
            if whole:
                SEC_FIXED.add(sid); continue        # settled chapter by chapter in `_plan_whole`
            if down < 90:
                SEC_FIXED.add(sid); continue                    # heads a page or a column already, or nearly
            if not left and room <= T_PAGE:
                if i == len(hs) - 1 and box_h.get('box-' + sid, 1e9) < T_LAST:
                    SEC_FIXED.add(sid); continue                # a short closing section would leave a page nearly empty
                SEC_BREAK[sid] = 'page'; added = True; break
            if left and room <= T_COL:
                SEC_BREAK[sid] = 'column'; added = True; break
            SEC_FIXED.add(sid)
    return added


def forget_heads(sid):
    """The column-head headings of a chapter whose breaks are being settled afresh are judged afresh too."""
    pre = f"sec-{sid.split('-')[1]}-"
    for group in (ATTOP, ATTOP_FORCE, ATTOP_NEVER):
        for hid in [h for h in group if h.startswith(pre)]:
            group.discard(hid)


def choose_plates(pm):
    """After the breaks are settled: measure the room left before each break and pick an illustration for it."""
    spec = TUNING.get('plates', {})
    if not spec:
        return False
    last = {}                                # sec box id -> its last fragment
    order = []
    for e in pm:
        if e['tag'] == 'div' and e['id'].startswith('box-'):
            if e['id'] not in last: order.append(e['id'])
            last[e['id']] = e
    used = set(it['file'] for p in PLATES.values() for it in p['items'])
    changed = False
    todo = []
    for sid, kind in SEC_BREAK.items():
        if sid in PLATES or sid in NO_PLATE or 'box-' + sid not in last:
            continue
        i = order.index('box-' + sid)
        if i == 0 or order[i - 1].split('-')[2] != sid.split('-')[1]:      # the section before it, in the same chapter
            continue
        prev = last[order[i - 1]]
        gap = PAGE_FOOT - (prev['y'] + prev['h'])
        room0 = gap - 10
        if kind == 'page' and prev['x'] >= 300:
            # Columns are balanced before a forced page break: where the closing section runs through both
            # columns and both end short by about the same amount, a picture set at its end draws text up
            # into the left column, so the room is what both columns leave.
            mine = [e for e in pm if e['id'] == prev['id'] and e['page'] == prev['page'] and e['x'] < 300]
            if mine:
                gap_left = PAGE_FOOT - max(e['y'] + e['h'] for e in mine)
                if gap_left > 40 and abs(gap_left - gap) < 60:
                    room0 = min(gap + gap_left - 40, 640.0)
        GAPS[sid] = gap
        if room0 < spec.get('min_gap', 104) - 10:
            NO_PLATE.add(sid); continue
        todo.append((room0, sid, kind, prev, gap))
    # the largest rooms are served first, so that the pictures go where an empty column would show most
    for room0, sid, kind, prev, gap in sorted(todo, key=lambda t: -t[0]):
        ch = '%02d' % int(sid.split('-')[1])
        pool = [(f, 1.25) for f in spec.get('by_chapter', {}).get(ch, [])] + [(f, 1.0) for f in spec.get('pool', [])]
        items, room = [], room0
        while len(items) < spec.get('max_stack', 3):
            best = None
            for f, weight in pool:
                if f in used or not (ROOT / f).exists():
                    continue
                cap = hero_caption(f); avail = room - (13 if cap else 0)
                pw, ph = img_size(f)
                s = min(COL_W / pw, avail / ph, PT_PER_PX * spec.get('enlarge', 1.0))
                if is_cutout(f):
                    s = min(s, spec.get('max_cutout_h', 150) / ph)      # a miniature is not printed larger than the bosses
                elif is_object(f):
                    s = min(s, spec.get('max_card_h', 250) / ph)        # nor a card larger than about life size
                dw, dh = pw * s, ph * s
                if dh < spec.get('min_h', 70):
                    continue
                cover = False
                if not is_object(f) and dw < COL_W - 0.5:
                    # A painting stands at the full width of the column or not at all. One that the room's
                    # height made a little narrower is set at full width and loses a strip at top and foot;
                    # one that full width would enlarge beyond 150 ppi is not used.
                    if dw >= spec.get('min_w', 0.9) * COL_W and COL_W / pw <= PT_PER_PX * spec.get('enlarge', 1.0):
                        dw, cover = COL_W, True
                    else:
                        continue
                if items and is_object(f) != is_object(items[0]['file']):
                    continue                      # a stack is two paintings or two objects, not one of each
                score = dw * dh * weight
                if best is None or score > best[0]:
                    best = (score, f, dw, dh, cap, cover)
            if best is None:
                break
            _, f, dw, dh, cap, cover = best
            items.append({'file': f, 'w': dw, 'h': dh, 'caption': cap, 'cover': cover}); used.add(f)
            room -= dh + (13 if cap else 0) + 12
            if room < spec.get('min_h', 70) + 30:
                break
        if not items:
            NO_PLATE.add(sid); continue
        total = sum(it['h'] + (13 if it['caption'] else 0) for it in items) + 12 * (len(items) - 1)
        spare = (gap if room0 == gap - 10 else 0.0) - total - 3
        # a picture that nearly fills the room stands on the foot of the column; a smaller one follows the text
        PLATES[sid] = {'items': items, 'mt': max(8.0, spare if spare < 60 else 14.0), 'page': prev['page'], 'left': prev['x'] < 300, 'kind': kind}
        changed = True
    return changed


_PLAN = {}


def _plan_one(job):
    """Settle the section starts of one chapter by rendering it alone until no break is added (worker process)."""
    num, idx = job
    import wp_patch  # noqa: F401
    from weasyprint import HTML
    part = split_h1(chapter_file(num).read_text(encoding='utf-8'))[idx]
    cid = None
    for _ in range(40):
        ch = Chapter(num, part); ch.structure(_PLAN['heads']); ch.link(_PLAN['all_ids'], _PLAN['heads'], set()); cid = ch.id
        html = ('<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><link rel="stylesheet" href="layout/book.css"></head>'
                f'<body>{ch.soup}</body></html>')
        doc = HTML(string=html, base_url=str(ROOT) + '/').render()
        if not decide_breaks(pagemap(doc)):
            break
    mine = lambda s: cid and cid.startswith('ch-') and s.split('-')[1] == cid[3:]
    return {k: v for k, v in SEC_BREAK.items() if mine(k)}, {k for k in SEC_FIXED if mine(k)}


def _measure(pm):
    """Of one chapter rendered alone: its pages, the fragments of each section box in order, and the foot of the
    content on each page."""
    frag, foot, pages = {}, {}, 0
    for e in pm:
        pages = max(pages, e['page'])
        if e['tag'] == 'div' and e['id'].startswith('box-'):
            frag.setdefault(e['id'][4:], []).append(e)
        if e['tag'] != 'section' and not e['id'].startswith(('flow-', 'end-', 'panel-', 'foot-')):
            foot[e['page']] = max(foot.get(e['page'], 0.0), e['y'] + e['h'])
    return pages, frag, foot


ONE_PAGE = 2 * (PAGE_FOOT - 52.0) - 40      # a section no longer than this (both columns together) can stand on one page


def _plan_whole(job):
    """Settle one chapter so that its sections stand whole on their pages wherever that is possible (worker).

    The chapter is rendered alone for each shape and height its frontispiece may take. In each, the first section
    that runs over the foot of its page, and that is short enough to stand on one page, is tried at the head of the
    next page. The move is kept if the section then stands whole and the room it leaves at the foot of the page
    before is small (`max_blank`), or can hold a row of the chapter's component pictures (`max_band`); otherwise
    the section runs on. The arrangement with the lowest cost is kept: pages, sections still divided, empty room
    and a frontispiece smaller than preferred all cost."""
    num, idx = job
    import wp_patch  # noqa: F401
    from weasyprint import HTML
    part = split_h1(chapter_file(num).read_text(encoding='utf-8'))[idx]
    box = {}

    def render():
        ch = Chapter(num, part); ch.structure(_PLAN['heads']); ch.link(_PLAN['all_ids'], _PLAN['heads'], set())
        html = ('<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><link rel="stylesheet" href="layout/book.css"></head>'
                f'<body>{ch.soup}</body></html>')
        box['ch'] = ch
        return _measure(pagemap(HTML(string=html, base_url=str(ROOT) + '/').render()))

    probe = Chapter(num, part); probe.structure(_PLAN['heads']); cid = probe.id
    key = num if probe.kind != 'appendix' else f'app-{probe.label.lower()}'
    spec = TUNING.get('heroes', {}).get(key, {})
    hdr = spec.get('header')
    flow_cls = probe.soup.find('div', class_='flow')['class']
    choices = front_choices(hdr, hdr.get('span') == 'full' or 'single' in flow_cls or 'ref' in flow_cls) if hdr else [None]
    max_blank, max_band = float(_SS.get('max_blank', 140)), float(_SS.get('max_band', 300))
    c_page, c_split = float(_SS.get('cost_page', 110)), float(_SS.get('cost_split', 100))
    best, log = None, []
    mine = lambda d: {k: v for k, v in d.items() if k in order}
    # each shape is planned twice: moving every section that can be made whole, and moving only those that do
    # not add a page to the chapter
    for n, (pick, strict) in enumerate([(c, k) for c in choices for k in (False, True)]):
        if pick: FRONT[cid] = pick
        # a frontispiece smaller than preferred costs a little, a much smaller one more
        small = 0 if not pick else {1.0: 0, 0.86: 8, 0.8: 8, 0.72: 22, 0.6: 45}.get(round(pick['h'] / next(c['h'] for c in choices if c['wide'] == pick['wide']), 2), 30) + (10 if pick['wide'] != choices[0]['wide'] else 0)
        for d in (SEC_BREAK, FOOT):
            for k in [k for k in d if k in box.get('order', ())]: d.pop(k)
        fixed, white, shown, refused = set(), 0.0, [], []
        pages, frag, foot = render()
        order = list(frag); box['order'] = order
        for _ in range(40):
            cand = None
            for sid in order[1:]:
                fr = frag[sid]
                if sid in SEC_BREAK or sid in fixed or len({f['page'] for f in fr}) < 2:
                    continue
                if sum(f['h'] for f in fr) > ONE_PAGE or (fr[0]['x'] < 300 and fr[0]['y'] < 140):
                    fixed.add(sid); continue            # longer than a page, or at the head of one already
                cand = sid; break
            if cand is None:
                break
            SEC_BREAK[cand] = 'page'
            pages2, frag2, foot2 = render()
            fr = frag2.get(cand, [])
            band = PAGE_FOOT - foot2.get(fr[0]['page'] - 1, 0.0) if fr else 1e9
            keep = bool(fr) and len({f['page'] for f in fr}) == 1
            if strict and pages2 > pages: keep = False
            if keep and band > max_blank:
                got = gallery(box['ch'].soup, 'x', [f for f in spec.get('foot') or spec.get('end') or [] if f not in shown], band, spec, foot=True) if band <= max_band else None
                if got: FOOT[cand] = round(band, 1); shown += got[1]
                else: keep = False; refused.append((cand, round(band)))
            elif keep:
                white += band
            if keep:
                pages, frag, foot = pages2, frag2, foot2
            else:
                SEC_BREAK.pop(cand, None); fixed.add(cand)
        if any(k in FOOT for k in order):
            pages, frag, foot = render()                 # with the foot galleries in place
        split = [sid for sid in order if len({f['page'] for f in frag[sid]}) > 1 and sum(f['h'] for f in frag[sid]) <= ONE_PAGE]
        lost = [sid for sid in order if sid in SEC_BREAK and len({f['page'] for f in frag[sid]}) > 1]
        thin = pages > 1 and foot.get(pages, 0.0) < 52.0 + 90        # a last page that holds only a few lines
        cost = (c_page * pages + c_split * len(split) + 0.35 * white + 18 * sum(1 for k in order if k in FOOT)
                + 400 * len(lost) + (70 if thin else 0) + small)
        log.append((round(cost), pick, pages, split, {k: v for k, v in SEC_BREAK.items() if k in order}, round(white), mine(FOOT), refused, strict))
        if best is None or cost < best[0] - 0.5:
            best = (cost, pick, mine(SEC_BREAK), mine(FOOT), set(order) - set(mine(SEC_BREAK)))
    return cid, best, log


def plan_whole(jobs, heads, all_ids):
    import multiprocessing as mp, logging
    logging.getLogger('weasyprint').setLevel(logging.ERROR)
    _PLAN.update(heads=heads, all_ids=all_ids)
    trace = []
    with mp.get_context('fork').Pool(min(len(jobs), mp.cpu_count() or 1)) as pool:
        for cid, best, log in pool.map(_plan_whole, jobs, chunksize=1):
            _, pick, br, ft, fx = best
            if pick: FRONT[cid] = pick
            SEC_BREAK.update(br); FOOT.update(ft); SEC_FIXED.update(fx)
            trace.append({'chapter': cid, 'chosen': pick, 'tried': log})
    (ROOT / 'build').mkdir(exist_ok=True)
    (ROOT / 'build/plan_trace.json').write_text(json.dumps(trace, indent=1, default=list), encoding='utf-8')


def plan_breaks(jobs, heads, all_ids):
    import multiprocessing as mp, logging
    logging.getLogger('weasyprint').setLevel(logging.ERROR)
    _PLAN.update(heads=heads, all_ids=all_ids)
    with mp.get_context('fork').Pool(min(len(jobs), mp.cpu_count() or 1)) as pool:
        for br, fx in pool.map(_plan_one, jobs, chunksize=1):
            SEC_BREAK.update(br); SEC_FIXED.update(fx)


def build(only=None, out=None, html_only=False, _phase='plan', _n=0, reuse=False):
    import make_layout_assets
    if not (ROOT / 'build/tex/lava_scales_clean.jpg').exists() or not (ROOT / 'build/icons').exists():
        make_layout_assets.lava(); make_layout_assets.icons()
    if not (ROOT / 'build/tex/leaf_left.jpg').exists():
        make_layout_assets.leaves()
    if not (ROOT / 'build/tex/back.jpg').exists():
        make_layout_assets.back()
    make_layout_assets.figures()
    heads = glossary_heads()
    chapters, cover, fore, jobs = [], '', '', []
    for num in ORDER:
        if only and num not in only:
            continue
        f = chapter_file(num)
        if f is None:
            print(f'  (chapter {num} not drafted yet: skipped)'); continue
        md = f.read_text(encoding='utf-8')
        if num == '00':
            cover, fore = front_matter(md); continue
        for idx, part in enumerate(split_h1(md)):
            ch = Chapter(num, part); ch.structure(heads); chapters.append(ch); jobs.append((num, idx))
    all_ids = set().union(*[c.ids for c in chapters]) if chapters else set()
    state = ROOT / 'build/layout_plan.json'
    if _phase == 'plan' and not html_only:
        if reuse and state.exists():
            # the plan of an earlier build of the same text
            st = json.loads(state.read_text(encoding='utf-8'))
            SEC_BREAK.update(st['breaks']); SEC_FIXED.update(st['fixed']); PLATES.update(st['plates']); NO_PLATE.update(st['no_plate'])
            FRONT.update(st.get('front', {})); FOOT.update(st.get('foot', {})); END_FREE.update(st['end_free']); NO_ENDMARK.update(st['no_endmark']); NO_PANEL.update(st['no_panel']); ATTOP.update(st.get('attop', [])); ATTOP_FORCE.update(st.get('attop_force', [])); ATTOP_NEVER.update(st.get('attop_never', []))
            return build(only, out, html_only, _phase='verify', _n=_n + 1)
        if _SS.get('mode') == 'whole':
            plan_whole(jobs, heads, all_ids)
        elif TUNING.get('section_starts', True):
            plan_breaks(jobs, heads, all_ids)
        return build(only, out, html_only, _phase='breaks', _n=_n + 1)
    missing = set()
    for c in chapters:
        c.link(all_ids, heads, missing)
    # the Foreword is not a chapter object: its section references are linked here
    def _fore_ref(m):
        target = f'sec-{m.group(1)}-{m.group(2)}' if m.group(2) else f'ch-{m.group(1)}'
        if target in all_ids:
            return f'<a class="xref" href="#{target}">{m.group(0)}</a>'
        if not only:
            missing.add(('Foreword', m.group(0)))
        return m.group(0)
    fore = re.sub(r'§(\d+)(?:\.(\d+))?', _fore_ref, fore)
    intro = chapter_file('01')
    tail = (icon_reference(chapters) + (back_cover(intro.read_text(encoding='utf-8'), next((p for p in re.split(r'\n\s*\n', chapter_file('00').read_text(encoding='utf-8')) if p.strip().startswith('Based on')), '')) if intro else '')) if not only else ''
    body = cover + fore + (contents(chapters) if not only else '') + ''.join(str(c.soup) for c in chapters) + tail
    html = f'''<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{TITLE}</title>
<link rel="stylesheet" href="layout/book.css">{LEAVES}</head><body>{body}</body></html>'''
    (ROOT / 'build').mkdir(exist_ok=True)
    # The saved copy sits in build/, one level below the repository root that every asset URL is relative to.
    # Asset URLs are rewritten for it (fragment-only links are left alone, so the contents, cross-references
    # and glossary links still work in a browser). WeasyPrint is given the root as base_url instead.
    saved = re.sub(r'\b(src|href)="(?!#|[a-z]+:|/|\.\./)([^"]+)"', r'\1="../\2"', html)
    saved = re.sub(r"url\('(assets/[^']+)'\)", r"url('../\1')", saved)
    hp = ROOT / 'build/book.html'; hp.write_text(saved, encoding='utf-8')
    report = {'chapters': len(chapters), 'unresolved_refs': sorted(missing), 'missing_icons': sorted(MISSING_ICONS)}
    if html_only:
        print(json.dumps(report, ensure_ascii=False)); return report
    import wp_patch  # noqa: F401  (column-balancing patch; must precede rendering)
    from weasyprint import HTML
    # Images are embedded at no more than IMAGE_PPI at their placed size (none is enlarged).
    img_opts = dict(optimize_images=True, dpi=IMAGE_PPI, jpeg_quality=88)
    doc = HTML(string=lighter_images(html), base_url=str(ROOT) + '/').render(**img_opts)
    pm = pagemap(doc)
    ends = {e['id'][4:]: e for e in pm if e['id'].startswith('end-') and e['tag'] == 'div'}
    again = lambda phase: build(only, out, html_only, _phase=phase, _n=_n + 1)
    if _n < 40 and _phase == 'breaks':
        # Passes 1..k: settle where numbered sections start (one new break per chapter per pass).
        if TUNING.get('section_starts', True) and decide_breaks(pm):
            return again('breaks')
        # Breaks settled: this render is the measuring pass. A closing ornament stranded at a page top is
        # dropped; the room under the others is measured for the galleries, and the room before each break
        # for an illustration.
        stranded = {cid for cid, e in ends.items() if e['y'] < 70}
        NO_ENDMARK.update(stranded)
        END_FREE.clear()
        END_FREE.update({cid: PAGE_FOOT - (e['y'] + e['h']) for cid, e in ends.items() if cid not in stranded})
        plates = choose_plates(pm) if _SS.get('mode') != 'whole' else False    # no pictures between sections in the whole mode
        # A break is kept only if the room before it is small or a picture fills it. Where neither holds the
        # section runs on, and the pictures and rooms of the sections after it in the chapter are settled afresh.
        limit = float(_SS.get('max_blank', 130))
        unfilled = [sid for sid in list(SEC_BREAK) if sid in NO_PLATE and GAPS.get(sid, 0) > limit]
        if unfilled and TUNING.get('section_starts', True):
            order_ = [e['id'][4:] for e in pm if e['tag'] == 'div' and e['id'].startswith('box-')]
            order_ = list(dict.fromkeys(order_))
            for sid in unfilled:
                SEC_BREAK.pop(sid, None); SEC_FIXED.add(sid); NO_PLATE.discard(sid); GAPS.pop(sid, None)
                forget_heads(sid)
                for later in order_[order_.index(sid) + 1:] if sid in order_ else []:
                    if later.split('-')[1] == sid.split('-')[1]:
                        PLATES.pop(later, None); NO_PLATE.discard(later); GAPS.pop(later, None)
            return again('breaks')
        if stranded or plates or FOOT or (any(v >= 114 for v in END_FREE.values()) and TUNING.get('heroes')):
            return again('verify')
    elif _n < 40:
        # Verifying passes: a gallery or a plate that slipped to another page or column is withdrawn.
        moved = {e['id'][6:] for e in pm if e['id'].startswith('panel-') and e['id'][6:] in ends and e['page'] != ends[e['id'][6:]]['page']}
        seen = {e['id'][6:]: e for e in pm if e['id'].startswith('plate-')}
        frags = [e for e in pm if e['tag'] == 'div' and e['id'].startswith('box-')]

        def stands(sid, pl):
            """True if the picture still closes the column in which its section's text ends. Pages are not
            compared with the plan: a break given up earlier in the book moves every later page."""
            e = seen.get(sid)
            if e is None:
                return False
            mine = [f for f in frags if f['page'] == e['page'] and f['y'] - 1 <= e['y'] <= f['y'] + f['h']]
            box = next((f['id'] for f in mine if abs(f['x'] - e['x']) < 3), None)
            if box is None:
                return False
            same = [f for f in frags if f['id'] == box and f['page'] == e['page']]
            if any(abs(f['x'] - e['x']) < 3 and e['y'] - f['y'] > 20 for f in same):
                return True                              # text of its section stands above it in the column
            # before a page break the picture may fill the right column while the text keeps the left one
            return pl.get('kind') == 'page' and e['x'] >= 300 and any(f['x'] < 300 for f in same)

        slipped = {sid for sid, pl in PLATES.items() if sid not in NO_PLATE and not stands(sid, pl)}
        # a foot gallery stands on the page before its section, above the foot of the text block, or not at all
        gal = {e['id'][5:]: e for e in pm if e['id'].startswith('foot-')}
        start = {}
        for f in frags: start.setdefault(f['id'][4:], f['page'])
        astray = {sid for sid in FOOT if sid not in gal or gal[sid]['page'] != start.get(sid, -1) - 1 or gal[sid]['y'] + gal[sid]['h'] > PAGE_FOOT + 2}
        if astray:
            print('foot galleries withdrawn:', sorted(astray), file=sys.stderr)
            for sid in astray: FOOT.pop(sid)
            return again('verify')
        # an illustration set in the last column of a chapter can use the room its closing ornament and gallery
        # were measured for: an ornament that now heads a page is dropped with its gallery
        adrift = {cid for cid, e in ends.items() if e['y'] < 70} - NO_ENDMARK
        # one slipped picture moves everything after it in its chapter: only the first in each chapter is
        # withdrawn, and the rest are judged again on the next pass
        first, order_ = {}, list(dict.fromkeys(e['id'][4:] for e in frags))
        for sid in sorted(slipped, key=lambda x: order_.index(x) if x in order_ else 1e9):
            first.setdefault(sid.split('-')[1], sid)
        slipped = set(first.values())
        # A heading that opens a column after an unforced break keeps its space-before, so the column starts
        # lower than its neighbour. Such headings are set flush; one that leaves the column head again
        # afterwards gets its space back for good.
        ctop = {}
        for e in pm:
            if e['tag'] == 'div' and e['id'].startswith('flow-'):
                ctop.setdefault(e['page'], e['y'])
        outer, inner = {}, {}
        for e in pm:
            if e['tag'] in ('h2', 'h3'):
                if e['id'] not in outer: outer[e['id']] = e
                else: inner[e['id']] = min(inner.get(e['id'], 1e9), e['y'])
        at_head = {hid for hid, e in outer.items() if abs(e['y'] - ctop.get(e['page'], -1e9)) < 1.5}
        flush = {hid for hid in at_head if inner.get(hid, outer[hid]['y']) - outer[hid]['y'] > 2} - ATTOP - ATTOP_FORCE - ATTOP_NEVER
        # A heading that, without its space, fits at the foot of the column before would go back and forth:
        # it is pinned to the column head with a column break of its own. One that left the column head for
        # another reason (the text before it moved) simply gets its space back.
        gone = ATTOP - at_head
        pin = {hid for hid in gone if hid in outer and PAGE_FOOT - outer[hid]['y'] < 90}
        # a pin must not leave a hole larger than the heading and its first lines, which did not fit there anyway
        hole = set()
        for hid in ATTOP_FORCE:
            e = outer.get(hid)
            if e is None:
                continue
            col = (e['page'], True) if e['x'] >= 300 else (e['page'] - 1, False)
            foot = max((f['y'] + f['h'] for f in frags if f['page'] == col[0] and (f['x'] < 300) == col[1]), default=PAGE_FOOT)
            if PAGE_FOOT - foot > 85:
                hole.add(hid)
        if hole:
            ATTOP_FORCE.difference_update(hole); ATTOP_NEVER.update(hole)
            return again('verify')
        if os.environ.get('LAYOUT_TRACE'):
            print(f'[pass {_n}] moved={sorted(moved - NO_PANEL)} slipped={sorted(slipped)} adrift={sorted(adrift)} flush={sorted(flush)} gone={sorted(gone)} attop={sorted(ATTOP)} pinned={sorted(ATTOP_FORCE)}', file=sys.stderr)
        if not ((moved - NO_PANEL) or slipped or adrift) and (flush or gone):
            ATTOP.update(flush); ATTOP.difference_update(gone); ATTOP_FORCE.update(pin)
            ATTOP_NEVER.update(gone - pin)      # for good: a heading that left the column head is not set flush a second time
            return again('verify')
        if (moved - NO_PANEL) or slipped or adrift:
            NO_PANEL.update(moved | adrift); NO_ENDMARK.update(adrift)
            limit = float(_SS.get('max_blank', 130)); back = False
            for sid in slipped:
                PLATES.pop(sid, None); NO_PLATE.add(sid)       # its pictures are free for another place
                if GAPS.get(sid, 0) > limit and sid in SEC_BREAK:
                    # without its picture the break would leave a large empty column: the section runs on,
                    # and the rest of its chapter is measured again
                    SEC_BREAK.pop(sid, None); SEC_FIXED.add(sid); NO_PLATE.discard(sid); GAPS.pop(sid, None); back = True
                    forget_heads(sid)
                    for later in order_[order_.index(sid) + 1:] if sid in order_ else []:
                        if later.split('-')[1] == sid.split('-')[1]:
                            PLATES.pop(later, None); NO_PLATE.discard(later); GAPS.pop(later, None)
            return again('breaks' if back else 'verify')
    if not only:
        state.write_text(json.dumps({'breaks': SEC_BREAK, 'fixed': sorted(SEC_FIXED), 'front': FRONT, 'foot': FOOT, 'plates': PLATES, 'no_plate': sorted(NO_PLATE),
                                     'end_free': END_FREE, 'no_endmark': sorted(NO_ENDMARK), 'no_panel': sorted(NO_PANEL), 'attop': sorted(ATTOP), 'attop_force': sorted(ATTOP_FORCE), 'attop_never': sorted(ATTOP_NEVER)}, indent=1), encoding='utf-8')
    doc.metadata.title = TITLE; doc.metadata.authors = ['PittedPanda']; doc.metadata.lang = 'en-GB'
    out = pathlib.Path(out) if out else ROOT / 'build/book.pdf'
    doc.write_pdf(str(out), **img_opts)
    report.update(foot_galleries=sorted(FOOT), frontispieces={k: ('wide ' if v['wide'] else '') + str(v['h']) for k, v in FRONT.items()})
    report.update(passes=_n + 1, section_breaks={k: sum(1 for v in SEC_BREAK.values() if v == k) for k in ('page', 'column')}, plates=len([s for s in PLATES if s not in NO_PLATE]), no_endmark=sorted(NO_ENDMARK), galleries=sorted(e['id'][6:] for e in pm if e['id'].startswith('panel-')), no_gallery=sorted(NO_PANEL), pages=len(doc.pages), out=str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out), patch=wp_patch.PATCH_APPLIED)
    (ROOT / 'build/pagemap.json').write_text(json.dumps(pagemap(doc), indent=0), encoding='utf-8')
    if not only:
        (ROOT / 'build/report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    return report


_JPEG = {}


def lighter_images(html):
    """Each large opaque PNG is embedded as a JPEG copy (build/jpg/), a fraction of the size at the same pixel
    dimensions; pictures with transparency and small pictures keep the PNG.
    Only the copy given to the renderer is changed: the saved HTML still names the asset files."""
    from PIL import Image
    outdir = ROOT / 'build/jpg'; outdir.mkdir(parents=True, exist_ok=True)

    def copy_of(path):
        if path not in _JPEG:
            src = ROOT / path; dst = outdir / (src.stem + '.jpg'); _JPEG[path] = None
            with Image.open(src) as im:
                opaque = im.mode in ('RGB', 'L') or (im.mode == 'RGBA' and im.getchannel('A').getextrema()[0] == 255)
                if opaque and im.width * im.height >= 60000 and not path.startswith('assets/icons/'):
                    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
                        im.convert('RGB').save(dst, 'JPEG', quality=90, optimize=True)
                    _JPEG[path] = str(dst.relative_to(ROOT))
        return _JPEG[path]

    def swap(m):
        new = copy_of(m.group(2))
        return m.group(1) + (new or m.group(2)) + m.group(3)

    html = re.sub(r'(src=")(assets/[^"]+\.png)(")', swap, html)
    html = re.sub(r"(url\(')(assets/[^']+\.png)('\))", swap, html)
    # the cover painting is set by the stylesheet: the build overrides it with its JPEG copy
    css = (ROOT / 'layout/book.css').read_text(encoding='utf-8')
    m = re.search(r'\.cover \{[^}]*url\("\.\./(assets/[^"]+\.png)"\)', css)
    cov = copy_of(m.group(1)) if m else None
    if cov:
        html = html.replace('</head>', f"<style>.cover{{background-image:url('{cov}')}}</style></head>", 1)
    return html


def pagemap(doc):
    """For every element with an id: page number and box position in points (CSS px x 0.75)."""
    out = []
    def walk(box, pno):
        el = getattr(box, 'element', None)
        if el is not None and el.get('id') and getattr(box, 'element_tag', '').split('::')[0] == el.tag:
            out.append({'id': el.get('id'), 'tag': el.tag, 'page': pno, 'x': round(box.position_x * .75, 1), 'y': round(box.position_y * .75, 1),
                        'h': round(box.margin_height() * .75, 1) if hasattr(box, 'margin_height') else 0})
        for c in getattr(box, 'children', []) or []:
            walk(c, pno)
    for i, page in enumerate(doc.pages, 1):
        walk(page._page_box, i)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only'); ap.add_argument('--out'); ap.add_argument('--html-only', action='store_true')
    ap.add_argument('--reuse', action='store_true', help='reuse the layout plan of the last full build (build/layout_plan.json)')
    a = ap.parse_args()
    r = build(set(a.only.split(',')) if a.only else None, a.out, a.html_only, reuse=a.reuse)
    # A full build with an unresolved cross-reference or a missing icon is a failed build: the reference would
    # print as plain text and the icon would be left out. (A partial build cannot resolve other chapters.)
    if not a.only and (r.get('unresolved_refs') or r.get('missing_icons')):
        print('BUILD FAILED: unresolved references or missing icons (see the report above)', file=sys.stderr)
        sys.exit(1)
