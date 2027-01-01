#!/usr/bin/env python3
"""Build the rulebook PDF from the Class B chapter files (Phase 2C).

Usage:
  python3 tools/build_pdf.py [--only NN[,NN...]] [--out PATH] [--start-page N] [--html-only]

Pipeline: chapter Markdown -> pandoc (commonmark_x) -> structured HTML (one continuous two-column flow per
chapter; banner; sections; examples; tables; icons; cross-reference links; glossary keyword links) ->
WeasyPrint. Layout decisions made by eye live in layout/tuning.json so that the build is repeatable.
Outputs: build/book.html, build/book.pdf and build/pagemap.json (element positions per page). There is one
edition, in full colour on the parchment ground, for the screen and for printing.
A chapter file that does not exist yet is skipped with a warning, so partial builds are possible. A partial build
(--only) writes its HTML, page map, planner trace and report beside its own PDF and leaves those of the book alone;
--start-page gives its first page the number, and so the side of the spread, that it has in the book."""
import functools, argparse, datetime, glob, hashlib, json, os, pathlib, re, subprocess, sys
import pydyf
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
    md = '\n'.join(out) + '\n'
    return re.sub(r'\b(\d+x) of value (\d+)', '\\1\u00a0of\u00a0value\u00a0\\2', md)      # "1x of value 5" stays on one line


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
T_END = float(_SS.get('end_min', 240))   # a painting closes a chapter only where more than this is empty under the closing ornament
FORCE = _SS.get('force', {})             # section id -> 'page' | 'column': a start set by hand, kept by every planner
RUN = {}              # section id -> the span of sections its page holds ("15.4 to 15.5"), for the running head
UNPLACED = set()      # figures whose `after_text` or heading was not found, or was found more than once
MISSING_ALT = set()   # pictures without an alternative text
COL_W = 252.0
PT_PER_PX = 72 / 150  # no image is set larger than 150 ppi allows
_SIZES = {}


def img_size(file):
    if file not in _SIZES:
        from PIL import Image
        with Image.open(ROOT / file) as im:
            _SIZES[file] = im.size
    return _SIZES[file]


def svg_size(file):
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', (ROOT / file).read_text(encoding='utf-8')[:600]); return float(m.group(1)), float(m.group(2))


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


def band(file, w, h, art):
    """A painting set as a band of w x h points across the measure. A painting that is broad enough loses no more than a
    fifth of its height, round the line `y` (0 head, 1 foot); any other stands whole, in the middle (or at `x`) of a ground of
    its own edge colour, into which its sides fade."""
    from PIL import Image, ImageFilter
    src = Image.open(ROOT / file).convert('RGB'); pw, ph = src.size; out = ROOT / 'build/fig' / (pathlib.Path(file).stem + '-band.jpg')
    keep = w * ph and (pw * h / w) / ph          # the share of its height that a full-width crop would keep
    if keep >= float(art.get('keep', 0.8)):
        ch = round(pw * h / w)
        if ch <= ph: y = round((ph - ch) * float(art.get('y', 0.5))); im = src.crop((0, y, pw, y + ch))
        else: cw = round(ph * w / h); im = src.crop(((pw - cw) // 2, 0, (pw + cw) // 2, ph))
    else:
        W = round(ph * w / h); side = lambda a: tuple(round(sum(c) / len(c)) for c in zip(*list(src.crop((a, 0, a + 4, ph)).resize((1, 24)).getdata())))
        L, R = side(0), side(pw - 4); x = round((W - pw) * float(art.get('x', 0.5)))
        ramp = Image.linear_gradient('L').rotate(90).resize((W, ph)); im = Image.composite(Image.new('RGB', (W, ph), R), Image.new('RGB', (W, ph), L), ramp)
        # each row of the ground takes the colour of the painting's edge at that height, softened
        for a, x0, x1 in ((0, 0, x + pw // 2), (pw - 6, x + pw // 2, W)):
            im.paste(src.crop((a, 0, a + 6, ph)).resize((1, ph), Image.BOX).filter(ImageFilter.GaussianBlur(ph / 30)).resize((x1 - x0, ph)), (x0, 0))
        # and darkens to the ends of the band, as the vignettes of the covers do
        dusk = Image.linear_gradient('L').resize((1, W // 2)).rotate(90, expand=True).transpose(Image.FLIP_LEFT_RIGHT).resize((W // 2, ph)); veil = Image.new('L', (W, ph), 255)
        veil.paste(dusk, (0, 0)); veil.paste(dusk.transpose(Image.FLIP_LEFT_RIGHT), (W - W // 2, 0)); veil = veil.point(lambda v: min(255, round(8 + v * 1.25)))
        im = Image.composite(im, Image.new('RGB', (W, ph), (11, 11, 13)), veil)
        f = round(pw * float(art.get('fade', 0.2))); mask = Image.new('L', (pw, ph), 255); g = Image.linear_gradient('L').rotate(90).resize((f, ph))
        mask.paste(g, (0, 0)); mask.paste(g.transpose(Image.FLIP_LEFT_RIGHT), (pw - f, 0)); im.paste(src, (x, 0), mask)
    if im.width > 2200: im = im.resize((2200, round(2200 * im.height / im.width)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True); im.save(out, quality=92, subsampling=0); return 'build/fig/' + out.name


def back_page(file):
    """The painting of the back cover: the full page, from its head, its foot sunk in the dark on which the words stand."""
    from PIL import Image
    im = Image.open(ROOT / file).convert('RGB'); out = ROOT / 'build/fig' / (pathlib.Path(file).stem + '-band.jpg'); W = im.width; H = round(W * 11 / 8.5)
    im = im.crop((0, 0, W, H)); a, b = 0.50, 0.70           # where the dusk begins, and where it is all but dark
    dusk = Image.new('L', (1, H)); dusk.putdata([round(255 * (1 - 0.95 * (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (y / H - a) / (b - a)))))) for y in range(H)])
    out.parent.mkdir(parents=True, exist_ok=True); Image.composite(im, Image.new('RGB', (W, H), (7, 6, 5)), dusk.resize((W, H))).save(out, quality=92, subsampling=0)
    return 'build/fig/' + out.name


def alt_for(file, spec=None):
    """The alternative text of a picture: that of its entry in the tuning file, else that of `alts` (by file name
    without the asset number). A picture without one is reported."""
    if spec and spec.get('alt'):
        return spec['alt']
    stem = re.sub(r'^ast-\d+-', '', pathlib.Path(file).stem)
    alt = TUNING.get('alts', {}).get(stem)
    if not alt:
        MISSING_ALT.add(file)
    return alt or hero_caption(file) or ''


def cap_width(file):
    """Width a gallery caption needs on one line (7 pt capitals with tracking), up to 150 pt; longer captions wrap."""
    return min(150.0, len(hero_caption(file) or '') * 5.2 + 4)


def front_choices(art, wide):
    """The shapes and heights a chapter's painting may take, the preferred one first. In a column it is as wide as
    the column, so that every chapter opens alike (an upright painting up to 430 pt tall); only where the tuning file
    says `smaller` may it be made a little smaller, to 0.86 and no further. A broad painting may also stand across the measure.
    Whichever is chosen, the painting is whole."""
    pw, ph = img_size(art['file'])
    if wide:
        h0 = min(float(art.get('max_h', 300)), ph * PT_PER_PX, 520.0 * ph / pw)
        return [{'wide': True, 'h': round(h0 * k, 1)} for k in (1.0, 0.86)]
    h0 = min(float(art.get('max_h', 430)), ph * PT_PER_PX, COL_W * ph / pw)
    out = [{'wide': False, 'h': round(h0 * k, 1)} for k in ((1.0, 0.86) if art.get('smaller') else (1.0,))]
    if pw / ph >= 1.3 and pw * PT_PER_PX >= 440:
        hw = min(float(art.get('max_wide', 300)), pw * PT_PER_PX * ph / pw, 520.0 * ph / pw)
        out += [{'wide': True, 'h': round(hw * k, 1)} for k in (1.0, 0.86)]
    return out


def frontispiece(soup, cid, art, wide):
    """A chapter's painting, whole and in its own shape: at the head of the first column, or across the measure
    (`span: full`, or the planner's choice in FRONT). Never cropped and never enlarged beyond 150 ppi; a tall
    painting is made narrower, not cut."""
    pw, ph = img_size(art['file'])
    pick = FRONT.get(cid) or front_choices(art, wide)[0]
    wide = pick['wide']; h = pick['h']; w = h * pw / ph
    div = soup.new_tag('div', id=f'front-{cid}'); div['class'] = ['frontis'] + (['wide'] if wide else []) + (['alone'] if art.get('alone') else [])
    if wide and w < 519: w = 520.0
    if not wide and art.get('fill'): w = float(COL_W)      # a figure on a plain ground, which is carried on to the width of the column
    im = soup.new_tag('img', src=art['file'], alt=alt_for(art['file'], art)); im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt'
    if abs(h * pw / ph - w) > 1: im['src'] = band(art['file'], w, h, art)
    if art.get('unframed'): im['style'] += ';display:block;margin:0 auto'; div.append(im)      # a drawing on the parchment itself
    else: div.append(framed(soup, im, w, h))
    return div, wide


def end_panel(soup, cid, key, taken=()):
    """A gallery of product images that fills the empty foot of a chapter's last page. Its rows are sized from
    the room measured on the first pass (END_FREE), and it is anchored to the foot of the text block. Pictures
    already shown in the chapter's foot galleries (`taken`) are not shown again."""
    spec = TUNING.get('heroes', {}).get(key, {})
    pool = [f for f in spec.get('end') or [] if f not in taken]
    free = END_FREE.get(cid, 0)
    avail = free - 22
    art = spec.get('end_art')
    if not pool and art and not art.get('column') and cid not in NO_PANEL and free > float(art.get('min', T_END)):
        # a chapter whose last page is more than `end_min` empty (or its own `min`, for a shallow painting) closes on a
        # painting: whole, in its own shape, and in one of two widths (`w`), the measure or 288 pt. All stand on one line,
        # just above the foot of the text block. It may take the room of the ornament that is not drawn (12 pt of it)
        pw, ph = img_size(art['file'])
        h = min(free + 8, ph * PT_PER_PX, float(art.get('w', 288)) * ph / pw); w = h * pw / ph
        panel = soup.new_tag('div', id=f'panel-{cid}'); panel['class'] = ['endpanel', 'endart']
        # the painting is the close: the ornament before it is not drawn (its room stays)
        panel['style'] = f'margin-top:{free - h - 4:.1f}pt'
        im = soup.new_tag('img', src=art['file'], alt=alt_for(art['file'], art)); im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt'
        if float(art.get('w', 288)) == 520.0 and w < 519:      # across the measure, whatever room is left
            w = 520.0; im['src'] = band(art['file'], w, h, art); im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt'
        panel.append(framed(soup, im, w, h))
        return panel
    if not pool or cid in NO_PANEL or avail < 92:
        return None
    if spec.get('groups'):
        return grouped_row(soup, f'panel-{cid}', free, spec)
    got = gallery(soup, f'panel-{cid}', pool, free, spec)
    return got[0] if got else None


def grouped_row(soup, pid, free, spec):
    """One row of pictures in named groups (`groups`: [[name, number of pictures], ...], in the order of `end`): each
    group stands over its own rule and name."""
    files, pad, below = spec['end'], 10.0, 38.0
    room = 520.0 - 28.0 * len(spec['groups']) - pad * len(files); share = 66.0
    # one scale for all, so that a stooping figure is not drawn as tall as a standing one; the name may be the wider part
    size = {f: img_size(f) for f in files}; tall = max(s[1] for s in size.values())
    h = min(float(spec.get('max_row', 100)), free - 26 - below, tall * PT_PER_PX)
    cell_w = lambda f: max(h * size[f][0] / tall, min(cap_width(f), share))
    while h >= 56 and sum(map(cell_w, files)) > room:
        h -= 1.0
    if h < 56:
        return None
    panel = soup.new_tag('div', id=pid); panel['class'] = ['endpanel', 'grouped']
    spare = free - h - below - 6
    panel['style'] = f'margin-top:{max(12.0, spare if spare < 70 else 20.0):.1f}pt'
    row = soup.new_tag('div'); row['class'] = 'prow'; at = 0
    for name, n in spec['groups']:
        grp = soup.new_tag('div'); grp['class'] = 'pgrp'; cells = soup.new_tag('div'); cells['class'] = 'prow'
        for f in files[at:at + n]:
            w, k = h * size[f][0] / tall, h * size[f][1] / tall
            cell = soup.new_tag('div'); cell['class'] = 'pf'
            im = soup.new_tag('img', src=f, alt=alt_for(f)); im['style'] = f'width:{w:.1f}pt;height:{k:.1f}pt'; cell.append(im)
            c = soup.new_tag('div'); c['class'] = 'pc'; c['style'] = f'width:{cell_w(f):.0f}pt'; c.string = hero_caption(f); cell.append(c)      # a long name takes two lines
            cells.append(cell)
        at += n
        lab = soup.new_tag('div'); lab['class'] = 'pgname'; lab.string = name
        grp.append(cells); grp.append(lab); row.append(grp)
    panel.append(row)
    return panel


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
            im = soup.new_tag('img', src=f, alt=alt_for(f)); im['style'] = f'width:{dw:.1f}pt;height:{dh:.1f}pt'
            turn = TUNING.get('gallery_rotate', {}).get(re.sub(r'^ast-\d+-', '', pathlib.Path(f).stem))
            if turn: im['style'] += f';transform:rotate({turn}deg)'      # a component photographed upside down
            cell.append(framed(soup, im, dw, dh) if '/art/' in f and not is_cutout(f) and not turn else im)
            if caps:
                c = soup.new_tag('div'); c['class'] = 'pc'; c['style'] = f'width:{cw:.0f}pt'; c.string = hero_caption(f) or '\u00a0'
                cell.append(c)
            row.append(cell)
        panel.append(row)
    if spec.get('caption') and not foot:
        c = soup.new_tag('div'); c['class'] = 'pgname'; c['style'] = f'width:{max(sum(d[3] + pad for d in r) for r in rows) - pad:.0f}pt'; c.string = spec['caption']; panel['class'] = panel['class'] + ['named']; panel.append(c)
    return panel, [d[0] for r in rows for d in r], total


LOOSE, TIGHT = set(), set()
SNUG = {}            # paragraph -> 1: set a hair closer, so that a word or two alone on the last line is taken in (0: tried in vain)
GLOSS = {}           # the terms of the glossary, by anchor


def take_in(stubs):
    """The paragraphs that end in a word or two alone, set once more by themselves at their width: as they are, and with
    the words so little closer that the eye does not see it. What saves the last line is kept in SNUG."""
    import copy
    from xml.etree import ElementTree as ET
    from weasyprint import HTML
    tests = []
    for key, (el, width, style) in stubs.items():
        q = copy.deepcopy(el); q.tag = 'p'; q.tail = None; own = [c.tag for c in q]
        cut = next((i for i, t in enumerate(own) if t in ('ul', 'ol')), None)
        if cut is not None:
            for c in list(q)[cut:]: q.remove(c)
        inner = ET.tostring(q, encoding='unicode', method='html'); inner = inner[inner.index('>') + 1:inner.rindex('<')]
        for n in (0, 1):
            tests.append(f'<p data-t="{key} {n}" class="{"snug%d" % n if n else ""}" style="width:{width:.4f}px;margin:0;font-size:{style["font_size"]:.4f}px;text-align:{style["text_align_all"]};hyphens:{style["hyphens"]};text-indent:0">{inner}</p>')
    html = '<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><link rel="stylesheet" href="layout/book.css"></head><body>' + ''.join(tests) + '</body></html>'
    count = {}
    def walk(b):
        el = getattr(b, 'element', None); t = el.get('data-t') if el is not None else None
        if t: count[t] = count.get(t, 0) + sum(type(c).__name__ == 'LineBox' for c in b.children); return
        for c in getattr(b, 'children', []): walk(c)
    for page in HTML(string=html, base_url=str(ROOT) + '/').render().pages: walk(page._page_box)
    for key in stubs:
        SNUG[key] = next((n for n in (1,) if count[f'{key} {n}'] < count[f'{key} 0']), 0)


def line_ends(doc):
    """Look at the last two lines of every paragraph, step and point (`data-k`) in a render, and settle its binding afresh:
    LOOSE if the two bound words leave the line above under 84 % of its measure (86 % where lines are set flush left, 78 % for two short words); TIGHT if a reference alone makes the last
    line and the line above can give it a word and stay as full as that. Each is settled once. True if any is new."""
    new = False; stubs = {}
    def text(b): return b.text if hasattr(b, 'text') else ''.join(text(c) for c in getattr(b, 'children', []))
    def reach(line):
        ends = []
        def go(b):
            if hasattr(b, 'text'): ends.append(b.position_x + b.width)
            elif not getattr(b, 'children', None) and isinstance(getattr(b, 'width', None), (int, float)): ends.append(b.position_x + b.width)
            for c in getattr(b, 'children', []): go(c)
        go(line); return max(ends, default=line.position_x)
    def walk(box, key):
        nonlocal new
        el = getattr(box, 'element', None)
        if el is not None and el.tag in ('p', 'li', 'td', 'figcaption', 'div', 'h2', 'h3'): key = el.get('data-k')
        kids = getattr(box, 'children', []) or []; lines = [c for c in kids if type(c).__name__ == 'LineBox']
        if key and key not in LOOSE and key not in TIGHT and len(lines) > 1 and getattr(lines[-1], 'resume_at', None) is None:
            above, last = lines[-2], lines[-1]; full = box.width; w = reach(above) - above.position_x; t = ' '.join(text(last).split())
            if key not in SNUG and reach(last) - last.position_x < .21 * full and len(t.split()) <= 3:
                stubs[key] = (el if el.get('data-k') == key else box.element, full, box.style)
            if key in stubs or SNUG.get(key): pass            # tried first, or settled
            elif re.fullmatch(r'\((?:see )?\u00a7[^()]*\)[.;:]?', t):
                word = text(above).split()[-1:] or ['']; share = len(word[0]) + 1
                if w - share * w / max(1, len(text(above).strip())) * 1.05 >= .8 * full and '\u00a7' not in word[0]: TIGHT.add(key); new = True
            elif w < (.84 if box.style['text_align_all'] == 'justify' else .86 if len(t) > 10 else .78 if len(t) > 6 else 0) * full and len(re.split(r'[ \u00a0]', t)) == 2 and len(t) <= 26 and '\u00a7' not in t:
                LOOSE.add(key); new = True
        for c in kids: walk(c, key)
    for page in doc.pages: walk(page._page_box, None)
    if stubs: take_in(stubs); return True
    return new


MARK_ALTS = {'starting': 'a black key', 'class': 'a treasure chest with a small white key at its lower left', 'transposed': 'a treasure chest with a small white key, and a blue light above',
             'common': 'a plain treasure chest', 'legendary': 'a treasure chest over an orange light', 'boss': 'the head of a wolf over an orange light'}


def icon_alt(slug):
    """What an icon shows, in words: its name in the Icon Reference, or the enemy, boss or phantom it stands for."""
    name = slug.split('-', 2)[2] if slug.count('-') >= 2 else slug
    if name.startswith('mark-'): return MARK_ALTS[name[5:]]
    if slug in ICON_NAMES or name in ICON_NAMES:
        name = re.sub(r'\s*\([^)]*\)|,.*', '', ICON_NAMES.get(slug) or ICON_NAMES[name])
        name = name[0].lower() + name[1:]
    else:
        name = re.sub(r'^(enemy|boss|mega-boss|phantom)-icon-((core|pwa|darkroot|summon|invader)-)?', '', name).replace('-', ' ')
    return name if name.endswith('icon') else name + ' icon'


def icon_tag(slug):
    p = ROOT / 'assets/icons' / f'{slug}.png'
    if not p.exists():
        MISSING_ICONS.add(slug); return ''
    if '-mark-' in slug: return f'<img class="icon cmark" src="assets/icons/{slug}.png" alt="{icon_alt(slug)}">'
    # a broad icon (the chest) is set lower than a square one, so that all weigh the same; each is centred on the
    # small letters of its line
    from PIL import Image
    q = ROOT / 'build/icons' / p.name
    with Image.open(q if q.exists() else p) as im: broad = im.width / im.height
    h = max(1.28 / broad ** .5, 0.62) if broad > 1.12 else 1.28        # the two level spears: as high as a small letter and a little more
    style = f' style="height:{h:.2f}em;vertical-align:{0.35 - h / 2:.2f}em"' if h < 1.27 else ''
    return f'<img class="icon" src="build/icons/{slug}.png" alt="{icon_alt(slug)}"{style}>'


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
        self.key = num if self.kind != 'appendix' else f'app-{self.label.lower()}'
        self.sections = []   # (id, number, title)
        self.entries = {}    # section id: [(id, name)] of its sub-headings, where the Contents lists them (`toc_entries`)
        self.ids = {self.id}

    def title_row(self, h1):
        """A title between its two knotted rules."""
        soup = self.soup; row = soup.new_tag('div'); row['class'] = 'trow'
        for side in ('l', 'r'):
            arm = soup.new_tag('div'); arm['class'] = ['tarm', side]
            knot = soup.new_tag('i'); knot['class'] = 'kn'; line = soup.new_tag('span')
            for part in ((knot, line) if side == 'l' else (line, knot)): arm.append(part)
            if side == 'l': row.append(arm); row.append(h1)
            else: row.append(arm)
        return row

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
        key = self.key
        if key == TUNING.get('quick_reference', {}).get('chapter'):
            return self.quick_reference(lead, secs, heads)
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
        cut = TUNING.get('title_breaks', {}).get(key)
        if cut and self.title.startswith(cut + ' '):           # a title of two lines is broken by hand
            nh1.clear(); nh1.append(cut); nh1.append(soup.new_tag('br')); nh1.append(self.title[len(cut) + 1:])
        nh1['data-running'] = f'{self.label}  ·  {self.title}' if self.kind == 'chapter' else f'{self.kicker}  ·  {self.title}'
        nh1['data-bookmark'] = f'{self.label}. {self.title}' if self.kind == 'chapter' else f'{self.kicker}. {self.title}'
        kt.append(kick); kt.append(self.title_row(nh1)); banner.append(kt); sec.append(banner)
        hdr = TUNING.get('heroes', {}).get(key, {}).get('header')
        # a short lead of plain paragraphs sits under the banner, before the flow; anything else joins the flow
        lead_text = ''.join(n.get_text() for n in lead if isinstance(n, Tag))
        # the chapter's in-voice opening (its first plain paragraph) is set as a centred lead under the banner;
        # definitions and rules that precede the first section join the two-column flow
        tags = [n for n in lead if isinstance(n, Tag)]
        first = tags[0] if tags else None
        # (an opening paragraph that introduces a list is body text at the head of its list, not an intro)
        is_intro = (not (len(tags) > 1 and tags[1].name in ('ol', 'ul')) and self.kind == 'chapter' and (secs or key not in TUNING.get('single_column', [])) and first is not None and first.name == 'p' and len(first.get_text()) <= 560
                    and not (first.contents and isinstance(first.contents[0], Tag) and first.contents[0].name == 'strong'))
        if is_intro:
            intro = soup.new_tag('div'); intro['class'] = 'intro'
            intro.append(first.extract())
            sec.append(intro); lead = [n for n in lead if n is not first and not (isinstance(n, NavigableString) and not n.strip())]
        for fig in figures_for(soup, key, 'top'):
            sec.append(fig)
        for t in [n for n in lead if isinstance(n, Tag) and n.name == 'table' and n.find('th') is not None and n.find('th').get_text(strip=True) == 'Campaign']:      # a table for the whole chapter stands across both columns
            lead = [n for n in lead if n is not t and not (isinstance(n, NavigableString) and not n.strip())]; sec.append(t.extract())
        flow = soup.new_tag('div', id='flow-' + self.id); flow['class'] = flow_cls
        if hdr:
            pic, wide = frontispiece(soup, self.id, hdr, hdr.get('span') == 'full' or 'single' in flow_cls or 'ref' in flow_cls)
            (sec if wide else flow).append(pic)
        shown, nflow = [], 1                 # pictures shown in this chapter's foot galleries; flows so far
        if lead:
            d = soup.new_tag('div'); d['class'] = ['sec', 'lead']
            for n in lead: d.append(n)
            flow.append(d)
            for fig in figures_for(soup, self.id, 'in'):       # in the text before the first section ("section": "ch-13")
                place_in_section(d, fig)
        for group in secs:
            h2 = group[0]
            text = h2.get_text(' ', strip=True)
            m = re.match(r'^(\d+\.\d+)\s+(.*)$', text)
            if m:
                sid = 'sec-' + m.group(1).replace('.', '-'); num, title = m.group(1), m.group(2)
                h2.clear(); sp = soup.new_tag('span'); sp['class'] = 'secnum'; sp.string = num; h2.append(sp); h2.append(' ' + title)
                if len(text) >= 37: h2['class'] = 'long'
                # the running head: the first section of a page names the span of sections the page holds; the
                # number resets it, so that a later page the section runs on to names that section alone
                h2['data-own'] = f'{num} {title}'; h2['data-run'] = RUN.get(sid, f'{num} {title}'); sp['data-own'] = f'{num} {title}'
            else:
                sid = f'{self.id}-{slugify(text)}'; num, title = '', text
            h2['id'] = sid; self.ids.add(sid); self.sections.append((sid, num, title))
            d = soup.new_tag('div', id='box-' + sid); d['class'] = ['sec'] + ({'page': ['newpage'], 'column': ['newcol']}.get(FORCE.get(sid) or SEC_BREAK.get(sid), []))
            for n in group: d.append(n)
            if (FORCE.get(sid) or SEC_BREAK.get(sid)) == 'page' and _SS.get('mode') == 'whole' and flow.contents:
                # A section moved to the next page ends the flow before it, so that the two columns above end
                # level and the room given up lies across the foot of the page. Where that room is deep (FOOT)
                # it holds a row of the chapter's components.
                spec_ = TUNING.get('heroes', {}).get(key, {})
                got = gallery(soup, 'foot-' + sid, [f for f in spec_.get('foot') or [] if f not in shown], FOOT[sid], spec_, foot=True) if sid in FOOT else None
                sec.append(flow)
                for fig in figures_for(soup, sid, 'foot'): sec.append(fig)      # a figure across the foot of the page before this section
                if got:
                    sec.append(got[0]); shown += got[1]
                nflow += 1
                flow = soup.new_tag('div', id=f'flow-{self.id}-{nflow}'); flow['class'] = flow_cls + ['cont']
                d['class'] = ['sec']
            pair = TUNING.get('wide_sections', {}).get(sid)
            if pair is not None or not any(isinstance(n, Tag) for n in group[1:]):
                # a section whose head stands across both columns: over its row of figures (`wide_sections`), or, where
                # it holds no text, over the figure that closes the chapter
                if flow.contents: sec.append(flow)
                head_ = soup.new_tag('div'); head_['class'] = 'widehead'; head_.append(h2.extract()); sec.append(head_); nflow += 1
                if pair == 'all':           # a section of a line or two over the figure that closes the chapter
                    for n in group[1:]: head_.append(n.extract())
                elif pair:
                    row_ = soup.new_tag('div'); row_['class'] = 'widerow'
                    for fig in sorted((g for g in figures_for(soup, sid, 'in') if g['id'] in pair), key=lambda g: pair.index(g['id'])):
                        fig.attrs.pop('data-after-text', None); row_.append(fig)
                    head_.append(row_)
                flow = soup.new_tag('div', id=f'flow-{self.id}-{nflow}'); flow['class'] = flow_cls + ['under']; d['class'] = ['sec']
                if not any(isinstance(n, Tag) for n in d.contents): head_['id'] = d['id']; continue
            plate = PLATES.get(sid)
            if plate and sid not in NO_PLATE and flow.contents:
                flow.contents[-1].append(plate_tag(soup, sid, plate))    # stands at the foot of the section before the break
            for h3 in d.find_all('h3'):
                h3['id'] = f'{sid}-{slugify(h3.get_text(" ", strip=True))}'; self.ids.add(h3['id'])
                if {key, sid} & set(TUNING.get('toc_entries', [])):          # a sub-heading is a boss, or a rule (`rule_heads`), which looks otherwise
                    if plain(h3.get_text()) in TUNING.get('rule_heads', []): h3['class'] = ['rule']
                    else:
                        self.entries.setdefault(sid, []).append((h3['id'], h3.get_text(' ', strip=True)))
                        if key == '17': h3['class'] = ['bossname']
            flow.append(d)
            for fig in figures_for(soup, sid, 'in'):
                if fig['id'] not in (pair or []): place_in_section(d, fig)
            for fig in figures_for(soup, sid, 'h3'):       # a figure set directly under a sub-heading of the section
                want = fig.attrs.pop('data-heading')
                h3 = next((h for h in d.find_all('h3') if plain(h.get_text()) == plain(want)), None)
                if h3 is not None:
                    h3.insert_after(fig)
                else:
                    UNPLACED.add(fig['id'])
            art = TUNING.get('foot_art', {}).get(sid)      # a painting that fills the foot of a column left short by a section kept whole
            if art:
                h = float(art['h']); im = soup.new_tag('img', src=band(art['file'], COL_W, h, art), alt=alt_for(art['file'], art)); im['style'] = f'width:{COL_W:.1f}pt;height:{h:.1f}pt'
                box = soup.new_tag('div', id=f'footart-{sid}'); box['class'] = ['endart', 'incol']; box['style'] = f"margin-top:{art.get('space', 14)}pt"; box.append(framed(soup, im, COL_W, h)); d.append(box)
            for want in TUNING.get('part_pages', {}).get(sid, []):
                # a sub-section that opens a page: what stands before it ends in two level columns
                h3 = next((h for h in d.find_all('h3') if plain(h.get_text()) == plain(want)), None)
                if h3 is None: UNPLACED.add(f'{sid}: {want}'); continue
                rest = [h3] + list(h3.next_siblings); sec.append(flow); nflow += 1
                flow = soup.new_tag('div', id=f'flow-{self.id}-{nflow}'); flow['class'] = flow_cls + ['cont']
                d = soup.new_tag('div', id=f'box-{sid}-{slugify(want)}'); d['class'] = ['sec']; flow.append(d)
                for n in rest: d.append(n.extract())
        if flow.contents: sec.append(flow)
        spec_h = TUNING.get('heroes', {}).get(key, {}); low = spec_h.get('end_art') or {}
        if low.get('column'):              # a wide, low painting that closes the last column, not the page
            pw, ph = img_size(low['file']); w = float(low.get('w', COL_W)); h = float(low.get('h', w * ph / pw))
            box = soup.new_tag('div', id=f'panel-{self.id}'); box['class'] = ['endart', 'incol']; box['style'] = f"margin-top:{low.get('space', 16)}pt" if not low.get('next') else 'margin-top:0;break-before:column'      # `next`: a column of its own beside a short text
            im = soup.new_tag('img', src=low['file'], alt=alt_for(low['file'], low)); im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt'
            if low.get('h'): im['src'] = band(low['file'], w, h, low)      # a set height: no more than a fifth is lost, as `band` says
            box.append(framed(soup, im, w, h)); d.append(box)
        last = d.find_all('p')
        for q in last:                     # rulings on single cards that close a chapter: one box across the measure, its list in two columns
            lst = q.find_next_sibling()
            if plain(q.get_text()) in TUNING.get('set_apart', []) and lst is not None and lst.name == 'ul' and lst.find_next_sibling() is None:
                box = soup.new_tag('div', id=f'rulings-{self.id}'); box['class'] = ['cardrules', 'across']; box.append(q.extract()); box.append(lst.extract()); sec.append(box); break
        for fig in figures_for(soup, key, 'end'):
            sec.append(fig)
        if self.id not in NO_ENDMARK:
            end = soup.new_tag('div', id=f'end-{self.id}'); end['class'] = 'endmark'
            end.append(soup.new_tag('i'))              # the ornament is a background of the stylesheet, not a picture to be read
            panel = end_panel(soup, self.id, key, shown) if not spec_h.get('end_page') else None
            if low.get('column'): end['class'] = ['endmark', 'gone']; sec.append(end)
            elif panel is None: sec.append(end)
            elif 'endart' in panel['class']: end['class'] = ['endmark', 'gone']; sec.append(end); sec.append(panel)      # a painting takes the place of the ornament
            else: sec.append(panel); sec.append(end)       # pictures of components belong to the chapter, which the ornament closes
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
        self.keep_parts()
        self.give_air()

    def quick_reference(self, lead, secs, heads):
        """The quick reference: pages of panels (`break_after`: the rows of the first page). The text is the manuscript's, word for word; the sections named in
        a heading ("see ...") stand at the right of its bar. `quick_reference` in the tuning file gives the rows, the
        share of each panel, and the widths of table columns."""
        soup = self.soup; spec = TUNING['quick_reference']
        sec = soup.new_tag('section', id=self.id); sec['class'] = ['chapter', 'quickref']
        kick = soup.new_tag('div'); kick['class'] = 'kicker'; kick.string = self.kicker
        h1 = soup.new_tag('h1'); h1.string = self.title
        h1['data-running'] = f'{self.kicker}  ·  {self.title}'; h1['data-bookmark'] = f'{self.kicker}. {self.title}'
        sec.append(kick); sec.append(self.title_row(h1))
        note = soup.new_tag('div'); note['class'] = 'qnote'
        for n in lead: note.append(n)
        sec.append(note)
        panels = {}
        for group in secs:
            text = group[0].get_text(' ', strip=True)
            m = re.match(r'^(.*?)\s*\(see (.*)\)$', text)
            title, ref = (m.group(1), m.group(2)) if m else (text, '')
            sid = f'{self.id}-{slugify(title)}'; self.ids.add(sid); self.sections.append((sid, '', title))
            p = soup.new_tag('div', id='box-' + sid); p['class'] = 'qpanel'
            bar = soup.new_tag('div'); bar['class'] = 'qbar'
            h2 = soup.new_tag('h2', id=sid); h2.string = title; bar.append(h2)
            if ref:
                r = soup.new_tag('span'); r['class'] = 'qref'; r.string = ref; bar.append(r)
            p.append(bar)
            body = soup.new_tag('div'); body['class'] = 'qbody'
            for n in group[1:]: body.append(n)
            p.append(body); panels[plain(title)] = p
        for k_, row in enumerate(spec['rows']):
            d = soup.new_tag('div'); d['class'] = ['qrow'] + (['qpage'] if k_ and k_ == spec.get('break_after') else [])
            for name, share in row:
                p = panels.pop(name); p['style'] = f'flex: {share} 1 0'; d.append(p)
                cols = spec.get('columns', {}).get(name)
                t = p.find('table')
                if t is not None:
                    if cols:
                        cg = soup.new_tag('colgroup')
                        for c in cols:
                            k = soup.new_tag('col')
                            if c: k['style'] = f'width:{c}pt'
                            cg.append(k)
                        t.insert(0, cg); t['class'] = 'fixed'
                    for tr in t.find_all('tr'):
                        cells = tr.find_all(['td', 'th'])
                        for c in cells:            # typed hyphens become the dash of an empty cell and the minus of a number
                            for x in list(c.find_all(string=re.compile(r'^\s*-\s*$|(?<!\w)-(?=\d)'))):
                                x.replace_with('\u2013' if x.strip() == '-' else re.sub(r'(?<!\w)-(?=\d)', '\u2212', str(x)))
                        for i, c in enumerate(cells):
                            c.attrs.pop('style', None)
                            if not cols: c['class'] = 'num' if i or name in spec.get('centred', []) else 'lab'
                        if cells[0].name == 'td': cells[0]['scope'] = 'row'
                        icon = spec.get('icons', {}).get(cells[0].get_text(strip=True)) if cells[0].name == 'td' else None
                        if icon:
                            b = soup.new_tag('i'); b['class'] = 'qic'; b['style'] = f'background-image: url(\'build/icons/{icon}.png\')'      # an ornament: the name stands beside it
                            cells[0].insert(0, b)
            sec.append(d)
        if panels:
            raise SystemExit(f'quick reference: panels without a row in the tuning file: {sorted(panels)}')
        soup.append(sec)
        self.plain_corners()
        self.bind()

    def give_air(self):
        """A long section that runs over a leaf (`air`: its id -> the words that open the next page): the leaf is turned
        there, and what stands before it is set with a little more room between its parts."""
        for sid, words in TUNING.get('air', {}).items():
            box = self.soup.find(id=f'box-{sid}')
            if box is None: continue
            p = next((p for p in box.find_all('p') if p.get_text().startswith(words)), None)
            if p is None: raise SystemExit(f'tuning.json, air: no paragraph of {sid} begins "{words}"')
            for e in p.find_previous_siblings(): e['class'] = ([e['class']] if isinstance(e.get('class'), str) else e.get('class') or []) + ['air']
            p['class'] = (p.get('class') or []) + ['newleaf']
        for sid, words in TUNING.get('column_at', {}).items():      # a list or sub-head that begins the second column, set by hand
            box = self.soup.find(id=f'box-{sid}')
            if box is None: continue
            lst = next((l for l in box.find_all(['ul', 'ol', 'h3']) if l.get_text().strip().startswith(words)), None)
            if lst is None: raise SystemExit(f'tuning.json, column_at: no list or sub-head of {sid} begins "{words}"')
            lst['class'] = (lst.get('class') or []) + ['newcolumn']

    def keep_parts(self):
        """In the sections named by `keep_parts` (the bosses) every sub-section, head to end, stays in one column."""
        for sid in TUNING.get('keep_parts', []):
            for h in [h for d in self.soup.find_all(id=re.compile(f'^box-{sid}(-[a-z].*)?$')) for h in d.find_all('h3')]:
                top = h
                while 'sec' not in (top.parent.get('class') or []): top = top.parent
                w = self.soup.new_tag('div'); w['class'] = ['keep', 'part']; top.wrap(w)
                while (n := w.find_next_sibling()) is not None and n.name != 'h3' and not n.find('h3'): w.append(n.extract())

    def keep_headings(self):
        """A heading and a short block that follows it travel together (WeasyPrint does not always honour
        break-after: avoid at a column foot)."""
        soup = self.soup
        for h in soup.find_all(['h3', 'h4']):
            nxt = h.find_next_sibling()
            if nxt is None or nxt.name in ('h2', 'h3', 'h4') or (h.parent and 'keep' in (h.parent.get('class') or [])):
                continue
            if nxt.name == 'figure':
                # a head, its picture and the first lines of its text: the picture never parts from either
                w = soup.new_tag('div'); w['class'] = ['keep', 'headfig']; h.wrap(w); w.append(nxt.extract())
                aft = w.find_next_sibling()
                if aft is not None and aft.name == 'p' and len(aft.get_text()) < 260:
                    # its text now stands inside it: only a sentence that leads into a list still holds on to what follows
                    w['class'] = ['keep', 'headfig', 'leadin'] if 'leadin' in (aft.get('class') or []) else ['keep']
                    w.append(aft.extract())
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
                box = soup.new_tag('div'); box['class'] = ['example'] + (['short'] if len(p.get_text()) < 640 else [])      # a short example is never divided
                lab = soup.new_tag('span'); lab['class'] = 'exlabel'; lab.string = 'Example'
                first.replace_with(lab); p.wrap(box)
            elif isinstance(first, Tag) and first.name == 'strong':
                label = first.get_text().strip()
                if is_faq and label in ('Q.', 'A.'):
                    p['class'] = 'faq-q' if label == 'Q.' else 'faq-a'
                    lab = soup.new_tag('span'); lab['class'] = 'ql'; lab.string = label[0]; first.replace_with(lab)
                elif is_gloss and label.endswith('.'):
                    p['class'] = 'gloss'; gid = heads.get(norm_term(label))
                    if gid:
                        p['id'] = gid; self.ids.add(gid); GLOSS[gid] = label.rstrip('.')
                        if gid in RUN: p['data-run'] = RUN[gid]
                elif label.endswith('.') and 'substep' not in (p.get('class') or []):
                    p['class'] = (p.get('class') or []) + ['defn']
        for p in soup.find_all('p'):                     # rulings on single cards (`set_apart`), their sentence and its list: smaller, between two rules
            lst = p.find_next_sibling()
            if plain(p.get_text()) in TUNING.get('set_apart', []) and lst is not None and lst.name == 'ul' and 'cardrules' not in (p.parent.get('class') or []):
                box = soup.new_tag('div'); box['class'] = 'cardrules'; p.wrap(box); box.append(lst.extract())
        if self.num == '02':                             # a list of enemies or phantoms: the icon stands in a column of its own before the name
            for img in soup.select('li > img.icon'):
                li = img.parent
                if not re.search(r'(enemy|phantom)-icon|skeleton|necromancer', img['src']) or li.find('img') is not img: continue
                prev, nxt = img.previous_sibling, img.next_sibling
                if isinstance(prev, NavigableString): prev.replace_with(str(prev).rstrip() + (' ' if nxt is not None and str(nxt).strip() else ''))
                if isinstance(nxt, NavigableString): nxt.replace_with(str(nxt).lstrip())
                li.insert(0, img.extract()); img['class'] = ['icon', 'li']; li['class'] = 'ico'; li.parent['class'] = 'icolist'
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
            for r in body: r[0]['scope'] = 'row'          # for the tags: the first cell is the head of its row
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
            if heads == ['Kind', 'Catalyst', 'Spells']: t['class'] = ([t['class']] if isinstance(t.get('class'), str) else (t.get('class') or [])) + ['spells']      # room for the lists
            if heads == ['Campaign', 'Sections', 'Expansions needed']:      # the finder: each name leads to its campaign
                t['class'] = ['finder']
                for i, r in enumerate(body, 1):
                    name = r[0].get_text(strip=True); r[0].clear(); r[0]['class'] = 'lab'; r[1]['class'] = 'num'
                    a = soup.new_tag('a', href=f'#sec-{self.label}-{i}'); a['class'] = 'xref'; a.string = f'{self.label}.{i}\u2002{name}'; r[0].append(a)
            if heads == ['Section', 'Encounters', 'Boss']:       # each campaign table has widths to suit its words
                # two grids serve all the campaign tables: one for those whose encounters name invaders (`camp_wide`), one for the rest
                wide_ = TUNING.get('camp_wide', []); long_ = lambda u: u.find_previous('h2').get('id') in wide_; mine = long_(t)
                if mine not in _CAMP:
                    sets = [[[c.get_text().strip() for c in r.find_all(['td', 'th'])] for r in u.find_all('tr')[1:]] for u in self.soup.find_all('table') if [h.get_text(strip=True) for h in u.find_all('th')[:3]] == heads and long_(u) == mine]
                    _CAMP[mine] = camp_widths([r for rows in sets for r in rows])
                need_ = _CAMP[mine]
                cg = soup.new_tag('colgroup')
                for w_ in need_: k_ = soup.new_tag('col'); k_['style'] = f'width:{w_:.1f}pt'; cg.append(k_)
                t.insert(0, cg)
                t['class'] = ([t['class']] if isinstance(t.get('class'), str) else (t.get('class') or [])) + ['camp']
                for r in body:                                   # the levels run on in one line; an entry with a name in it is kept whole where it can be
                    c = r[1]
                    if '(' not in c.get_text() or c.find(True): continue
                    items = camp_items(c.get_text()); c.clear()
                    for i, it in enumerate(items):
                        if i: c.append(' ')
                        if text_width(it) > need_[1] - 6.4: c.append(it.replace(' (', '\u00a0('))
                        else: sp = soup.new_tag('span'); sp['class'] = ['enc']; sp.string = it; c.append(sp)
                for c in t.find_all('td'):
                    if 'nw' in (c.get('class') or []): c['class'] = [k for k in c['class'] if k != 'nw']
                before = t.find_previous_sibling()               # a campaign of two or three lines goes with its table
                if before is not None and before.name == 'p' and getattr(before.find_previous_sibling(), 'name', 'h2') == 'h2' and len(before.get_text()) < 260:
                    before['class'] = (before.get('class') or []) + ['keepnext']
            for c in t.find_all('td'):
                if c.get_text().strip() == '-': c.string = '\u2013'      # an empty entry: a dash, as in the quick reference
            w = soup.new_tag('div'); w['class'] = 'tablewrap'; t.wrap(w)
        self.plain_corners()
        self.setup_entries()
        if self.num == '17': self.entry_index()
        self.bind()

    def plain_corners(self):
        """The empty head cell over a column of names heads nothing: it is tagged as a cell and looks as before."""
        for th in self.soup.find_all('th'):
            if not th.get_text(strip=True): th.name = 'td'; th['class'] = 'corner'

    def entry_index(self):
        """Chapter 17 opens with a list of its entries, two columns of names that lead to them."""
        heads = [(h.get('id'), h.find('span', class_='secnum'), h) for h in self.soup.find_all('h2')]; h = next(h for h in self.soup.find_all('h3') if h.get_text(strip=True) == 'Reading an Entry')
        rows = ''.join(f'<li><a class="xref" href="#sec-17-{i}"><span class="ixn">17.{i}</span> {re.sub(r"^[0-9.]+", "", x.get_text().strip()).strip()}</a></li>' for i, (_, _, x) in enumerate(heads, 1))
        h.find_next_sibling('p').insert_after(BeautifulSoup(f'<ul class="entryindex">{rows}</ul>', 'html.parser'))

    def setup_entries(self):
        """The boss entries of the set-up list (chapter 17): the name, then each deck and pile on a line of its own
        under its label. Words, colons, order and points stay as they are."""
        label = r'(Track deck|Movement deck|Attack deck|Deck|Beside it|Beside them|On the board):'
        for li in self.soup.find_all('li'):
            if not re.match(r'^[A-Z][\w ,\u2019]+\.\s+' + label, li.get_text()) or li.find(['p', 'ul', 'ol']):
                continue
            parts = re.split(r'(?:(?<=[.;>])|^)\s+(?=' + label + ')', li.decode_contents())
            parts = [parts[0]] + parts[2::2]                       # (the split also returns the label it looked ahead to)
            parts = [re.sub(r'(\S+) (\S+)$', '\\1\u00a0\\2', q) if i and len(q) > 40 and not re.search(r'<[^>]*$', q[:q.rfind(' ')]) else q for i, q in enumerate(parts)]      # no last word alone on a line
            html = parts[0] + ''.join(' <span class="su">' + re.sub('^' + label, r'<span class="sl">\1:</span>', p) + '</span>' for p in parts[1:])
            li.clear(); li.append(BeautifulSoup(html, 'html.parser')); li['class'] = 'setup'
            if parts[0].startswith('<strong>') and li.strong.get_text().rstrip('.') in TUNING.get('no_rule', []): li['class'] = ['setup', 'head']      # it stands at the head of a column

    def bind(self):
        """Small bindings a compositor makes by hand: a sentence that introduces a list stays with it; an icon is
        not parted from the word before it or the stop after it; and the last word of a paragraph, step or point does
        not stand on a line alone."""
        soup = self.soup
        for lst in soup.find_all(['ul', 'ol']):
            prev = lst.find_previous_sibling()
            if prev is not None and prev.name == 'p' and len(prev.get_text()) <= 220 and lst.parent.name != 'li':
                prev['class'] = (prev.get('class') or []) + ['leadin']
        for li in soup.find_all('li'):
            # a step or point of four lines or fewer is not parted over a column, nor a short one from the points under it
            sub = li.find(['ul', 'ol'], recursive=False); cls = li.get('class') or []
            if len(li.get_text()) <= (420 if sub else 190):
                li['class'] = (cls if isinstance(cls, list) else [cls]) + ['whole']
            if len(li.get_text()) > 110:             # three lines or more may stand first or last in a column on their own
                c = li.get('class') or []; li['class'] = (c if isinstance(c, list) else [c]) + ['deep']
        for t in list(soup.find_all(string=re.compile(r'\bLevels? \d'))):          # a level keeps its number
            if type(t) is NavigableString and not t.find_parent(['h1', 'h2', 'h3', 'h4']): t.replace_with(re.sub(r'\b(Levels?) (?=\d)', '\\1\u00a0', str(t)))
        for img in soup.find_all('img', class_='icon'):
            nxt, prev = img.next_sibling, img.previous_sibling
            m = re.match(r'[.,;:)\u2019]+', str(nxt)) if isinstance(nxt, NavigableString) else None
            if img.find_parent(['table', 'h1', 'h2', 'h3', 'h4']):
                continue
            if not m:                        # the word before a broad icon keeps it from the head of a line
                if isinstance(prev, NavigableString) and str(prev).endswith(' '):
                    prev.replace_with(str(prev)[:-1] + '\u00a0')
                continue
            span = soup.new_tag('span'); span['class'] = 'nb'; img.wrap(span)
            span.append(m.group(0)); nxt.replace_with(str(nxt)[m.end():])
            w = re.search(r'(\S+ )$', str(prev)) if isinstance(prev, NavigableString) else None
            if w:
                prev.replace_with(str(prev)[:w.start()]); span.insert(0, w.group(1))
            elif isinstance(prev, NavigableString) and str(prev) == ' ':      # the word before it is in italics
                prev.replace_with('\u00a0')
        for blk in soup.find_all(['p', 'li']):
            if blk.find_parent(['table', 'figure']) or len(blk.get_text()) < 30:
                continue
            if blk.name == 'li' and blk.find('p'):
                continue
            own = []                         # what stands before a list inside the point
            for c in blk.contents:
                if isinstance(c, Tag) and c.name in ('ul', 'ol'): break
                own.append(c)
            while own and isinstance(own[-1], NavigableString) and len(own) < len(blk.contents) and not str(own[-1]).strip(): own.pop()
            # the last word does not stand on a line alone: it is bound to the word before it. Where a render has shown that
            # this leaves the line above much too short (LOOSE) it is not; and where a reference stands alone on the
            # last line and the line above can spare a word (TIGHT), the word joins it
            full = ''.join(c.get_text() if isinstance(c, Tag) else str(c) for c in own); m = re.search(r'\S+\s\S+\s*$', full)
            k = hashlib.sha1(re.sub(r'\s+', ' ', full).strip().encode()).hexdigest()[:12]; blk['data-k'] = k
            if SNUG.get(k): blk['class'] = [c for c in [blk.get('class')] if isinstance(c, str)] + [c for c in blk.get('class') or [] if not isinstance(blk.get('class'), str)] + [f'snug{SNUG[k]}']
            tail = own[-1] if own and isinstance(own[-1], NavigableString) else None      # "it (see §5.5)": the short word keeps the one before it
            if tail is not None and re.search(r' \w{1,3}[ \u00a0]\((?:see )?\u00a7[^()]*\)[.;:]?\s*$', str(tail)):
                new = NavigableString(re.sub(r' (\w{1,3}[ \u00a0]\((?:see )?\u00a7[^()]*\)[.;:]?\s*)$', '\u00a0\\1', str(tail))); tail.replace_with(new); own[-1] = new
            if k in LOOSE: continue
            if k in TIGHT:
                tail = own[-1] if isinstance(own[-1], NavigableString) else None
                if tail is not None and re.search(r'\S \((?:see )?\u00a7[^()]*\)[.;:]?\s*$', str(tail)): tail.replace_with(re.sub(r' (\((?:see )?\u00a7[^()]*\)[.;:]?\s*)$', '\u00a0\\1', str(tail)))
                continue
            if not m or '\u00a7' in m.group(0) or len(m.group(0).strip()) > 24 or len(re.sub(r'\W', '', m.group(0).split()[-1])) >= 9:      # (references are bound in `link`; a long word may stand alone)
                continue
            need, take = len(m.group(0)), []
            for c in reversed(own):
                n = len(c.get_text()) if isinstance(c, Tag) else len(str(c))
                if isinstance(c, NavigableString) and n >= need:
                    take.append((c, str(c)[:n - need], str(c)[n - need:])); need = 0; break
                if n > need or isinstance(c, Tag) and c.name not in ('em', 'strong', 'span', 'img'):
                    break
                take.append((c, None, None)); need -= n
                if need <= 0 and n: break
            if need or not take:
                continue
            span = soup.new_tag('span'); span['class'] = 'nb'; c, head, rest = take[-1]
            if rest is None:
                c.insert_before(span); span.append(c.extract())
            else:
                c.replace_with(*[x for x in (head, span) if x != '']); span.append(rest)
            for c, _, _ in reversed(take[:-1]): span.append(c.extract())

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
                    target = {'C': 'icon-reference', 'D': 'enemy-icons'}.get(m.group(3), f'app-{m.group(3).lower()}')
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
                # "see §7.5" is not parted, nor two short references side by side ("§16.5, §18.3")
                merged, i = [], 0
                while i < len(parts):
                    if (i + 2 < len(parts) and isinstance(parts[i], Tag) and parts[i + 1] in (', ', '; ') and isinstance(parts[i + 2], Tag)
                            and len(parts[i].get_text()) + len(parts[i + 2].get_text()) <= 12):
                        sp = soup.new_tag('span'); sp['class'] = 'xl'
                        sp.append(parts[i]); sp.append(parts[i + 1]); sp.append(parts[i + 2]); merged.append(sp); i += 3
                    else:
                        merged.append(parts[i]); i += 1
                for i in range(1, len(merged)):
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
        # the italic f and p lean back over the space before them, which a compositor opens by a hair
        for em in soup.find_all('em'):
            if em.get_text()[:1] in ('f', 'p') and not em.find_parent(['table', 'h1', 'h2', 'h3', 'h4', 'figcaption']): em['class'] = 'lean'
        # the game's hyphened words are not broken at their hyphen
        whole = re.compile(r'\b([Hh]eat-ups?|[Mm]ini-boss(?:es)?|[Mm]ain-boss(?:es)?|[Mm]ega-boss(?:es)?|[Pp]ush-(?:attacks?|moves?)|[Bb]ack-up|[Mm]arked-node|[Pp]rint-and-play|one-handed|two-handed|face-(?:up|down))\b')
        for node in list(soup.find_all(string=True)):
            if not isinstance(node, NavigableString) or node.find_parent(['h1', 'h2', 'h3', 'h4', 'header', 'th', 'td', 'figcaption']):
                continue
            s = str(node)
            if not whole.search(s):
                continue
            parts, last = [], 0
            for m in whole.finditer(s):
                parts.append(s[last:m.start()])
                sp = soup.new_tag('span'); sp['class'] = 'xl'; sp.string = m.group(0); parts.append(sp); last = m.end()
            parts.append(s[last:])
            node.replace_with(*[x for x in parts if x != ''])


def plain(t):
    """Text as compared with the tuning file: no Markdown asterisks, straight apostrophes, single spaces."""
    return re.sub(r'\s+', ' ', t.replace('*', '').replace('\u2019', "'").replace('\u2018', "'").replace('\u00a0', ' ')).strip()


def figure_files(f):
    """The picture files of one figure entry: one file, or the files of a row."""
    return [r['file'] for r in f['row']] if f.get('row') else [f['file']]


@functools.lru_cache(None)
def text_width(s, size=8.7):
    from PIL import ImageFont
    return ImageFont.truetype(str(ROOT / 'assets/fonts/static/LibreCaslonText-Regular.ttf'), 1000).getlength(s) * size / 1000


def camp_items(t):
    """The encounters of a campaign section, in parts that are not broken: a line may end only after a name in brackets."""
    return re.split(r'(?<=\),) (?=\d)', t.strip())


@functools.lru_cache(None)
def _camp_lines(t, room, items=False):
    n, w = 1, 0
    for q in camp_items(t) if items and '(' in t else t.split():
        k = text_width(q)
        if k > room and items: n += _camp_lines(q, room) - (w == 0); w = 9999; continue      # a part too long for the line is broken between words
        if w and w + 2.1 + k > room: n += 1; w = k
        else: w += (2.1 if w else 0) + k
        if k > room: n += 9
    return n


_CAMP = {}             # named encounters or not -> the widths of the three columns of those campaign tables


def camp_widths(rows, full=252):
    """The widths of the three columns of the campaign tables that hold these rows: those that give the fewest lines and, of these, leave every
    column the most air. A name in brackets that is broken counts nearly as a line."""
    pad, best = (4.6, 6.6, 9.0), None
    for a in range(52, 132):
        for b in range(68, full - a - 40):
            w = (a - pad[0], b - pad[1], full - a - b - pad[2])
            lines = [max(_camp_lines(r[0], w[0]), _camp_lines(r[1], w[1], True), _camp_lines(r[2], w[2])) for r in rows]
            air = min(w[k] - max((text_width(r[k]) for r in rows if text_width(r[k]) <= w[k]), default=0) for k in range(3)); split = sum(text_width(q) > w[1] for r in rows if '(' in r[1] for q in camp_items(r[1])); key = (sum(lines) + .7 * split, -min(air, 9), abs(a - 92))
            if best is None or key < best[0]: best = (key, [a, b, full - a - b])
    return best[1]


def even_lines(html, width, size=8.5):
    """A caption set in a strip beside its figure: its lines are broken here, as few as the strip allows and as even as
    they can be, so that none ends on a word alone."""
    from PIL import ImageFont
    face = {k: ImageFont.truetype(str(ROOT / f'assets/fonts/static/LibreCaslonText-{k}.ttf'), 1000) for k in ('Italic', 'BoldItalic', 'Regular')}
    width -= 3                      # the renderer's letters run a hair wider than these
    words, bold, em = [], False, False                 # each word with its tags, and its width
    for word in html.replace('\u00a0', ' ').split(' '):
        w = 0
        for piece in re.split(r'(<[^>]+>)', word):
            if piece.startswith('<'): bold, em = {'<strong>': True, '</strong>': False}.get(piece, bold), {'<em>': True, '</em>': False}.get(piece, em)
            else: w += face['BoldItalic' if bold else 'Regular' if em else 'Italic'].getlength(piece) * size / 1000
        words.append((word, w))
    gap = face['Italic'].getlength(' ') * size / 1000

    def wrap(limit):
        out, room = [[]], limit
        for word, w in words:
            if out[-1] and w + gap > room: out.append([]); room = limit + gap
            out[-1].append(word); room -= w + gap
        return out
    n, limit = len(wrap(width)), width
    while limit > 30 and len(wrap(limit - 1)) == n and max(w for _, w in words) < limit - 1: limit -= 1
    return '<br/>'.join(' '.join(l) for l in wrap(limit))


def cut_round(im, file):
    """A printed card is shown as it is cut, with its corners rounded; a scan square at the corners is clipped."""
    if '-card-' in file and file.startswith('assets/frames/') and '-boss-card-' not in file:
        w, h = img_size(file); im['style'] = f"{im.get('style', '')};border-radius:5.4% / {5.4 * w / h:.2f}%".lstrip(';')


def figures_for(soup, key, where):
    """Figures placed by layout/tuning.json, each {"file" or "row", "at": "top|end|in|h3|foot", "chapter"/"section", ...}:
    after_text  the first words of the paragraph, step or point the figure follows (it is set after the whole list);
                without it the figure stands under the head of its section
    heading     for "h3": the sub-heading the figure stands under
    class       beside (caption to its right) | side (a plate at the right of the list that explains it, kept with the
                list and the sentence before it) | float (a small picture at the right of the text)
    row         several small pictures on one ground line: [{"file", "width", "label", "alt"}, ...]
    label       a name in small capitals under a small picture
    unit        the height of a boss unit, whose `row` is [model, board or card]; `cut` marks a model cut at the right
    caption, width, alt; the keys crop, upscale, badges, fade and rotate are for tools/make_layout_assets.py"""
    out = []
    for f in TUNING.get('figures', []):
        if f.get('at') != where:
            continue
        if (where in ('in', 'h3', 'foot') and f.get('section') != key) or (where not in ('in', 'h3', 'foot') and f.get('chapter') != key):
            continue
        files = figure_files(f)
        fig = soup.new_tag('figure'); fig['id'] = 'fig-' + slugify(f.get('name') or pathlib.Path(files[0]).stem)
        cls = f.get('class', '').split()
        if f.get('legend'): cls.append('legend')
        if f.get('boss'): cls.append('boss')
        if f.get('ground'): cls.append('ground')
        if cls: fig['class'] = cls
        if f.get('unit'):
            # a boss: its model on a tinted panel at the left, its game board or data card at the right, one height. A
            # model whose picture is cut at the right (`cut`) meets the frame there, as a figure leaves a painting
            m, b = (f['row'] + [None])[:2]; H = float(f['unit']); cut = m.get('cut')
            B = H * (lambda s: s[0] / s[1])(svg_size(b['file']) if b['file'].endswith('.svg') else img_size(b['file'])) if b else 0; P = COL_W - 8 - (B if b else H)      # (a model alone has the panel it would have beside a board)
            mw, mh = img_size(m['file']); w = min(P - (6 if cut else 12), (H - 12) * mw / mh, mw * PT_PER_PX) * m.get('scale', 1)
            row = soup.new_tag('div'); row['class'] = 'urow'
            pan = soup.new_tag('div'); pan['class'] = ['upan'] + (['cut'] if cut else []); pan['style'] = f'width:{P:.1f}pt;height:{H:.1f}pt'
            im = soup.new_tag('img', src='build/fig/' + pathlib.Path(m['file']).name, alt=alt_for(m['file'], m)); h = w * mh / mw
            im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt;margin-top:{H - h - 9:.1f}pt'; pan.append(im); row.append(pan)
            if b:
                im = soup.new_tag('img', src='build/fig/' + pathlib.Path(b['file']).name, alt=alt_for(b['file'], b)); im['style'] = f'width:{B:.1f}pt;height:{H:.1f}pt'; cut_round(im, b['file']); row.append(im)
                im['class'] = 'ubd' if not b['file'].endswith('.svg') else 'udr'
            if b:
                fig['class'] = cls + ['unit']; fig.append(row)
                if f.get('label'): lab = soup.new_tag('p'); lab['class'] = 'pc'; lab.string = f['label']; fig.append(lab)
            else: cls += ['unit', 'beside', 'solo']; fig['class'] = cls; fig.append(pan.extract())
        elif f.get('row'):
            row = soup.new_tag('div'); row['class'] = 'frow'; share = (520 if where in ('top', 'end', 'foot') else 252) / len(f['row']) - 4
            tight = 'float' not in cls and any(len(r.get('label') or '') * 5.1 > share for r in f['row'])      # some names take two lines: all keep the room of two
            for r in f['row']:
                cell = soup.new_tag('div'); cell['class'] = 'fc'
                im = soup.new_tag('img', src='build/fig/' + pathlib.Path(r['file']).name, alt=alt_for(r['file'], r))
                im['style'] = f'width: {r["width"]}'; cut_round(im, r['file']); cell.append(im)
                if r.get('label'):
                    c = soup.new_tag('div'); c['class'] = 'pc'; c.string = r['label']; cell.append(c)
                    if tight: c['style'] = f'width: {r.get("lw", round(share))}pt; height: 18pt'
                row.append(cell)
            fig.append(row)
        else:
            img = soup.new_tag('img', src='build/fig/' + pathlib.Path(f['file']).name, alt=alt_for(f['file'], f))
            if f.get('width'): img['style'] = f'width: {f["width"]}'
            cut_round(img, f['file'])
            if f.get('painting'):       # a painting in the column, in the frame of all paintings
                pw_, ph_ = img_size(f['file']); w_ = float(f.get('width', f'{COL_W}pt').rstrip('pt')); h_ = w_ * ph_ / pw_; img['src'] = f['file']; img['style'] = f'width:{w_:.1f}pt;height:{h_:.1f}pt'; img = framed(soup, img, w_, h_)
            if 'side' in cls and f.get('width'): fig['style'] = f'width: {f["width"]}'      # its caption keeps to the width of the plate
            fig.append(img)
            if f.get('label'):          # a small picture named in the capitals of the galleries
                c = soup.new_tag('div'); c['class'] = 'pc'; c.string = f['label']; fig.append(c)
        if f.get('caption'):
            # numbered parts: each on a line of its own, its number in the disc it has in the figure
            ctext = f['caption'].replace("'", '\u2019'); parts = re.split(r'(?<![\w.])(\d{1,2}) (?=[A-Z])', ctext)
            ctext = parts[0].rstrip() + ''.join(f' <span class="cstep"><b class="cdisc">{n}</b> {t.strip()}</span>' for n, t in zip(parts[1::2], parts[2::2]))
            ctext = re.sub(r' (\S+)$', lambda m: '\u00a0' + m.group(1) if len(m.group(1)) <= 12 and '<' not in m.group(1) else m.group(0), ctext.rstrip()) if len(parts) == 1 else re.sub(r' (\S{1,12})</span>', '\u00a0\\1</span>', ctext)      # no last word alone on a line
            if 'beside' in cls:
                room = COL_W - (P if 'solo' in cls else float(f['width'].rstrip('pt'))) - 10 - 1.5
                ctext = even_lines(parts[0].strip(), room) + ''.join(f' <span class="cstep"><b class="cdisc">{n}</b> {even_lines(t.strip(), room - 12.5)}</span>' for n, t in zip(parts[1::2], parts[2::2]))
            cap = soup.new_tag('figcaption'); cap.append(BeautifulSoup(ctext, 'html.parser')); fig.append(cap)
            if len(cap.get_text()) < 48 and 'beside' not in (fig.get('class') or []): cap['class'] = 'title'      # a name alone stands under the middle of its picture
        if where == 'in':
            if f.get('after_text'): fig['data-after-text'] = f['after_text']
            if f.get('between'): fig['data-between'] = '1'
            out.append(fig)
        elif where == 'h3':
            fig['data-heading'] = f.get('heading', ''); out.append(fig)
        else:
            w = soup.new_tag('div'); w['class'] = 'topfig' if where == 'top' else 'endfig'
            if f.get('title'): h = soup.new_tag('h3'); h['class'] = 'figtitle'; h['id'] = 'title-' + fig['id'][4:]; h.string = f['title']; w.append(h)
            w.append(fig); out.append(w)
    return out


def place_in_section(div, fig):
    """Put a figure after the block of its section that begins with, or holds the step or point that begins with,
    its `after_text`; without that key, under the head of the section."""
    want = plain(fig.attrs.pop('data-after-text', ''))
    if not want:
        at = div.find('h2')
    else:
        blocks = [c for c in div.children if isinstance(c, Tag) and c.name not in ('h2', 'h3', 'h4', 'figure')]
        hits = [b for b in blocks if any(plain(e.get_text()).startswith(want) for e in ([b] if b.name not in ('ul', 'ol') else b.find_all('li')))]
        if len(hits) != 1:
            UNPLACED.add(fig['id']); return
        at = hits[0]
    cls = fig.get('class') or []
    nxt = at.find_next_sibling() if want else None
    if 'side' in cls and nxt is not None and nxt.name in ('ul', 'ol'):
        # the sentence, the plate and the list it numbers are one thing and stay on one page
        box = fig_soup(div).new_tag('div'); box['class'] = ['keep', 'withplate']
        at.insert_before(box); box.append(at.extract()); box.append(fig); box.append(nxt.extract())
    elif fig.attrs.pop('data-between', None):
        at.insert_after(fig)              # a card shown whole between its sentence and the list of its numbers
    elif 'float' not in cls and at.name == 'p' and nxt is not None and nxt.name in ('ul', 'ol') and len(at.get_text()) <= 220:
        at.insert_before(fig)             # not between a sentence and the list it introduces
    else:
        at.insert_after(fig)


def fig_soup(node):
    while node.parent is not None: node = node.parent
    return node if isinstance(node, BeautifulSoup) else BeautifulSoup('', 'html.parser')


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
    nobreak = lambda h: re.sub(r'\b(non-commercial)\b', r'<span class="xl">\1</span>', h)
    cover = f'''<section class="cover"><div class="cscales"></div><div class="ctitle"><h1 class="c1">{main.strip()}: {rest.strip()}</h1>
<div class="crule"></div><div class="c3">{subtitle}</div></div><div class="cfoot">An unofficial, non-commercial fan work</div></section>'''
    rule = '<div class="ftrule"><i></i></div>'
    # The colophon has the page behind the cover to itself, as a copyright page does, and the Foreword opens on the
    # right-hand page after it. With an even number of pages in all, the back cover is then the outside of the last leaf.
    # Above the credits stands a painting, whole (tuning `frontispiece`).
    art, pic = TUNING.get('frontispiece'), ''
    if art:
        pw, ph = img_size(art['file']); h = min(float(art['height']), ph * PT_PER_PX); w = h * pw / ph; tmp = BeautifulSoup('', 'html.parser')
        im = tmp.new_tag('img', src=art['file'], alt=alt_for(art['file'], art)); im['style'] = f'width:{w:.1f}pt;height:{h:.1f}pt'; pic = str(framed(tmp, im, w, h))
    fore = f'''<section class="front colophon-page">{pic}<div class="colophon">{rule}{nobreak("".join(parts.get("Colophon", [])))}</div></section>
<section class="front" id="foreword"><div class="foreword"><h1 class="ft">Foreword</h1>{rule}{re.sub(r' (\w+\.)(?=</p>)', '&#160;\\1', "".join(parts.get("Foreword", [])))}</div></section>'''
    return cover, fore


NUMBERS = ('One', 'Two', 'Three', 'Four', 'Five', 'Six')


def part_page(i, part, chapters):
    """The page that opens a part of the book: a picture on black, the name of the part and its chapters. It holds no rules."""
    w = float(part.get('w', 612)); pw, ph = img_size(part['art']); alt = alt_for(part['art'], part)
    rows = [(c.id, c.label, c.title) for c in chapters if c.num in part['chapters'] and c.num != '23'] + ([(a, b, c) for a, b, c in back_matter(chapters)] if '23' in part['chapters'] else [])
    kids = ''.join(f'<li><a href="#{a}"><span class="tn">{b}</span>{c}</a></li>' for a, b, c in rows)
    return (f'<section class="part" id="part-{i + 1}"><img class="pa" src="{part["art"]}" alt="{alt}" style="width:{w}pt;height:{w * ph / pw:.1f}pt;left:{(612 - w) / 2:.1f}pt;top:{part.get("top", 0)}pt">'
            f'<div class="pshade" style="top:{part.get("shade", 430)}pt"></div><div class="pfoot"><p class="pk">Part {NUMBERS[i]}</p><h1 data-bookmark="Part {NUMBERS[i]}: {part["title"]}">{part["title"]}</h1><div class="crule"></div><ul class="plist{" two" if len(rows) > 5 else ""}">{kids}</ul></div></section>')


def back_matter(chapters):
    apps = [(c.id, c.label, c.title) for c in chapters if c.num == '23']
    return [('index', '', 'Index')] + apps[:-1] + [('icon-reference', 'C', 'Icon Reference'), ('enemy-icons', 'D', 'Enemy and Phantom Icons')] + apps[-1:]


def contents(chapters):
    rule = '<div class="ftrule"><i></i></div>'
    rows = []
    for c in chapters:
        label = c.label if c.kind == 'chapter' else c.label
        head = f'<a class="tch" href="#{c.id}"><span class="tn">{label}</span>{c.title}</a>'
        subs = ''.join(f'<a class="ts{"" if num else " nn"}" href="#{sid}">{f"""<span class="tn">{num}</span>""" if num else ""}{title}</a>'
                       + ''.join(f'<a class="tb" href="#{hid}">{name}</a>' for hid, name in c.entries.get(sid, [])) for sid, num, title in c.sections) \
            if not {c.num, c.id} & set(TUNING.get('toc_no_sections', [])) else ''
        n = len(c.sections) + sum(map(len, c.entries.values()))
        for i, part in enumerate(TUNING.get('parts', [])):
            if c.num == part['chapters'][0]: rows.append(f'<div class="tc tcpart"><a class="tpart" href="#part-{i + 1}">Part {NUMBERS[i]}: {part["title"]}</a></div>')
        if c.id == 'app-a': rows.append('<div class="tc"><a class="tch" href="#index">Index</a></div>')
        rows.append(f'<div class="tc{" long" if subs and n > 14 else ""}">{head}{subs}</div>')      # a long chapter may run over into the next column
    rows.insert(-1, '<div class="tc"><a class="tch" href="#icon-reference"><span class="tn">C</span>Icon Reference</a></div><div class="tc"><a class="tch" href="#enemy-icons"><span class="tn">D</span>Enemy and Phantom Icons</a></div>')
    return f'<section class="front" id="contents"><h1 class="ft">Contents</h1>{rule}<div class="toc">{"".join(rows)}</div></section>'


ICON_NAMES = {
    'primary-spawn-node': 'Spawn node', 'encounter-level-1': 'Level 1 encounter', 'encounter-level-2': 'Level 2 encounter',
    'encounter-level-3': 'Level 3 encounter', 'green-dice': 'Green die', 'aggro-target-skull': 'Character with the aggro token', 'leap': 'Leap',
    'boss-icon-mini-boss-standard-skull': 'Mini-boss', 'boss-icon-main-boss-advanced-crowned-skull': 'Main-boss',
    'treasure-chest': 'Chest', 'barrel': 'Barrel', 'gravestone': 'Gravestone', 'primary-terrain-node': 'Terrain node',
    'trapped-encounter-icon-2017': 'Trapped encounter', 'threat-level': 'Threat', 'taunt': 'Threat (dashboard)', 'behaviour-deck-size': 'Behaviour deck size',
    'block-resist-shield': 'Block and resist values', 'starting-health': 'Health', 'heat-up-point': 'Heat-up point',
    'push-with-damage-satellite-glyph': 'Push with a damage value', 'target-nearest-character': 'Nearest character',
    'enemy-movement-composite-symbol': 'Movement icon', 'turn-90-right': 'Turn 90\u00b0 right', 'turn-90-left': 'Turn 90\u00b0 left', 'turn-around': 'Rotate',
    'enemy-attack-composite-symbol': 'Attack icon', 'area-attack-icon': 'Area attack', 'neutral-boss-arc': 'Normal arc', 'attack-boss-arc': 'Attack arc',
    'weak-boss-arc': 'Weak arc', 'ast-0042-deal-magical-damage': 'Magical damage, enemy attacks', 'ast-0052-deal-magical-damage': 'Magical damage, equipment', 'one-handed-weapon': 'One-handed weapon', 'weapon-upgrade': 'Weapon upgrade',
    'two-handed-weapon': 'Two-handed weapon', 'armour-upgrade': 'Armour upgrade', 'armour': 'Armour', 'block': 'Block', 'upgrade-slots': 'Upgrade slots',
    'resist': 'Resist', 'black-dice': 'Black die', 'blue-dice': 'Blue die', 'node-attack': 'Node attack', 'orange-dice': 'Orange die',
    'shaft': 'Shaft', 'shift': 'Shift', 'push-affected-enemies': 'Push', 'attack-range': 'Range', 'repeat-behaviour-or-attack': 'Repeat', 'dodge': 'Dodge',
    'ast-0196-calamity-token': 'Calamity', 'ast-0197-corrosion': 'Corrosion', 'ast-0198-distract': 'Distract', 'ast-0200-discard': 'Discard (event cards)',
    'ast-0199-wind-up': 'Wind Up', 'ast-0199-raise-skeleton': 'Resurrect, Raise Skeleton', 'ast-0199-crawl': 'Crawl', 'ast-0199-inferno': 'Inferno',
    'ast-0199-bonus-behaviour': 'Bonus Behaviour', 'ast-0199-beam': 'Beam', 'ast-0199-strafe': 'Strafe',
    'bleed': 'Bleed', 'frostbite': 'Frostbite', 'poison': 'Poison', 'stagger': 'Stagger'}


# where an icon is explained, if not at its first use. One sign that is drawn in two ways is entered by its full file name
ICON_HOME = {'attack-range': '5.4', 'treasure-chest': '5.5', 'barrel': '5.5', 'gravestone': '5.5', 'trapped-encounter-icon-2017': '5.5', 'bleed': '8.5', 'poison': '8.5', 'frostbite': '8.5', 'stagger': '8.5', 'ast-0196-calamity-token': '8.5', 'ast-0197-corrosion': '8.5',
             'dodge': '9.5', 'block': '9.4', 'resist': '9.4', 'enemy-movement-composite-symbol': '9.2', 'enemy-attack-composite-symbol': '9.3', 'heat-up-point': '15.4',
             'behaviour-deck-size': '15.4', 'weak-boss-arc': '15.6', 'encounter-level-1': '6.5', 'encounter-level-2': '6.5', 'encounter-level-3': '6.5',
             'boss-icon-mini-boss-standard-skull': '15.4', 'boss-icon-main-boss-advanced-crowned-skull': '15.4', 'push-affected-enemies': '8.4',
             'ast-0042-deal-magical-damage': '9.3', 'ast-0052-deal-magical-damage': '10.3'}


# The Icon Reference is sorted by where a sign is met, as the player who looks it up has only the sign before them.
ICON_GROUPS = [
    ('Encounter cards and tiles', ['Level 1 encounter', 'Level 2 encounter', 'Level 3 encounter', 'Trapped encounter', 'Spawn node', 'Terrain node', 'Chest', 'Barrel', 'Gravestone', 'Discard (event cards)']),
    ('Dice', ['Black die', 'Blue die', 'Orange die', 'Green die']),
    ('Conditions', ['Bleed', 'Poison', 'Frostbite', 'Stagger', 'Calamity', 'Corrosion']),
    ('Equipment and dashboards', ['One-handed weapon', 'Two-handed weapon', 'Armour', 'Weapon upgrade', 'Armour upgrade', 'Upgrade slots', 'Range', 'Block', 'Resist', 'Dodge', 'Magical damage, equipment', 'Shaft', 'Shift', 'Threat (dashboard)']),
    ('Data cards', ['Threat', 'Health', 'Block and resist values', 'Mini-boss', 'Main-boss', 'Behaviour deck size', 'Heat-up point']),
    ('Movement and attacks', ['Movement icon', 'Attack icon', 'Character with the aggro token', 'Nearest character', 'Leap', 'Push', 'Push with a damage value', 'Node attack', 'Magical damage, enemy attacks', 'Repeat', 'Resurrect, Raise Skeleton']),
    ('Behaviour cards', ['Normal arc', 'Attack arc', 'Weak arc', 'Area attack', 'Turn 90\u00b0 left', 'Turn 90\u00b0 right', 'Rotate', 'Beam', 'Bonus Behaviour', 'Crawl', 'Inferno', 'Strafe', 'Wind Up', 'Distract'])]
ICON_COLUMNS = ('Equipment and dashboards', 'Movement and attacks')      # the groups that open the second and third columns


def lettered(ident, letter, title, body):
    """A page of signs at the back: an appendix like the others, made by the build and not by the manuscript."""
    arms = [f'<div class="tarm {k}">{"<i class=kn></i><span></span>" if k == "l" else "<span></span><i class=kn></i>"}</div>' for k in 'lr']
    return (f'<section class="chapter icons" id="{ident}"><div class="kicker">Appendix {letter}</div><div class="trow">{arms[0]}'
            f'<h1 data-running="Appendix {letter}  \u00b7  {title}" data-bookmark="Appendix {letter}. {title}">{title}</h1>{arms[1]}</div>{body}</section>')


def icon_reference(chapters):
    """Every sign of the rules with its name and the section that explains it. The signs that only name an enemy, a boss
    or a phantom are on the page that faces it (`enemy_icons`)."""
    first = {}
    for c in chapters:
        for img in c.soup.find_all('img', class_='icon'):
            slug = pathlib.Path(img['src']).stem
            sec = img.find_parent('div', class_='sec')
            h2 = sec.find('h2') if sec else None
            first.setdefault(slug, (h2.get('id') if h2 else c.id, (h2.find('span', class_='secnum').get_text() if h2 and h2.find('span', class_='secnum') else '')))
    rows = {}
    for slug, (tid, num) in first.items():
        key = slug if slug in ICON_NAMES else slug.split('-', 2)[2]
        if key not in ICON_NAMES: continue
        if key in ICON_HOME: num = ICON_HOME[key]; tid = 'sec-' + num.replace('.', '-')
        rows[ICON_NAMES[key]] = (slug, tid, num)
    placed = [n for _, names in ICON_GROUPS for n in names]
    if sorted(placed) != sorted(rows): raise SystemExit(f'icon_reference: in one list only: {sorted(set(placed) ^ set(rows))}')
    second = {'Spawn node': 'ast-0010-secondary-spawn-node', 'Terrain node': 'ast-0018-secondary-terrain-node'}      # two signs, one meaning
    also = {'Node attack': ['10.3'], 'Repeat': ['10.3', '16.3'], 'Resurrect, Raise Skeleton': ['17.14']}       # signs that equipment bears too

    def cell(name):
        slug, tid, num = rows[name]; pics = ((slug, 1), (second[name], 14.5)) if name in second else ((slug, None),)
        imgs = ''.join(f'<img{"" if x is None else " class=two"} src="build/icons/{q}.png" alt=""{"" if x is None else f""" style="left:{x}pt" """}>' for q, x in pics)
        ref = f' <a class="xref" href="#{tid}">\u00a7{num}</a>' if num else ''
        ref += ''.join(f', <a class="xref" href="#sec-{x.replace(".", "-")}">\u00a7{x}</a>' for x in also.get(name, ()))
        return f'<li class="ek">{imgs}<span>{name}{ref}</span></li>'
    body = ''.join(f'<div class="ekk{" nc" if t in ICON_COLUMNS else ""}"><h2 class="ekh">{t}</h2><ul class="ekl">{"".join(map(cell, names))}</ul></div>' for t, names in ICON_GROUPS)
    return lettered('icon-reference', 'C', 'Icon Reference', f'<div class="ekgrid signs">{body}</div>')


PAGES = {}      # anchor -> page, as the render before this one found it


def book_index(chapters):
    """The Index: every term of the glossary, every boss, every campaign, and the entries of
    layout/index.json, with the pages of the sections that hold their rules. A page is named once (PAGES)."""
    at = lambda r: r if r.startswith(('sec-', 'app-', 'enemy', 'icon-')) else ('sec-' + r.replace('.', '-') if '.' in r else f'ch-{r}')
    rows = {}
    def exact(name, r):
        """The place in section `r` (or 'section|words') where the term itself stands: its sub-heading, or the first
        paragraph, step or row that holds it. A section may run over several pages, and the reader wants the rule."""
        r, _, words = r.partition('|')
        sid = at(r)
        h2 = next((h for c in chapters for h in c.soup.find_all('h2', id=sid)), None)
        if h2 is None or h2.parent is None: return sid
        word = (words or name).lower(); stem = word[:-1] if word.endswith('s') and not words else word
        text = lambda e: re.sub(r'\s+', ' ', e.get_text(' ', strip=True)).lower()
        blocks = [e for e in h2.parent.find_all(['h3', 'h4', 'p', 'li', 'tr']) if not e.find_parent('figure') and not (e.name in ('p', 'li') and e.find('li'))]
        hit = next((e for e in blocks if e.name in ('h3', 'h4') and text(e).startswith(stem)), None) or next((e for e in blocks if re.search(r'\b' + re.escape(stem), text(e))), None)
        if hit is None:
            if words: raise SystemExit(f'index: "{words}" does not stand in {sid}')
            return sid
        if not hit.get('id'): hit['id'] = f'ix-{sid[4:]}-{slugify(word)}'
        owner = next(c for c in chapters if c.soup is h2 or h2 in c.soup.descendants); owner.ids.add(hit['id'])
        return hit['id']

    def add(name, refs):
        name = re.sub(r'^(A) (.+)$', r'\2, \1', re.sub(r'^The ', '', name)).strip().rstrip('.')
        name = next((n for n in rows if n.lower() == name.lower()), name)
        have = rows.setdefault(name, []); have += [r for r in (exact(name, x) if '.' in x or '|' in x else at(x) for x in refs) if r not in have]
    for m in re.finditer(r'(?m)^\*\*([^*]+)\*\*(.*)$', chapter_file('21').read_text(encoding='utf-8')):
        add(m.group(1), re.findall(r'\u00a7(\d+(?:\.\d+)?)', m.group(2)))
    for num in ('17', '19'):
        for a, b, name in re.findall(r'(?m)^## (\d+)\.(\d+) (.+)$', chapter_file(num).read_text(encoding='utf-8')):
            for part in {'Asylum Demon and Stray Demon': ['Asylum Demon', 'Stray Demon'], 'Twin Gargoyles': ['Gargoyle']}.get(name, [name]): add(part, [f'{a}.{b}'])
    two = chapter_file('02').read_text(encoding='utf-8')       # a boss with no rules of its own is found in the list of chapter 2
    for name in re.findall(r'(?m)^- ([^({:\n]+)', two[two.index('## 2.3 '):two.index('## 2.4 ')]):
        if re.sub(r'^The ', '', name.strip()) not in rows and ' and ' not in name: add(name, ['2.3'])
    for name, refs in json.loads((ROOT / 'layout/index.json').read_text(encoding='utf-8'))['extra'].items(): add(name, refs)
    ids = set().union(*[c.ids for c in chapters]) | {'enemy-icons', 'icon-reference'}
    lost = sorted({r for refs in rows.values() for r in refs} - ids - {c.id for c in chapters})
    if lost: raise SystemExit(f'index: no such place in the book: {lost}')
    out, letter = [], ''
    for name in sorted(rows, key=lambda n: re.sub(r'[^a-z0-9 ]', '', n.lower())):
        refs = rows[name]; seen = set(); keep = []
        for r in sorted(refs, key=lambda r: PAGES.get(r, 0)):
            if PAGES.get(r) in seen and r in PAGES: continue
            seen.add(PAGES.get(r)); keep.append(r)
        if name[0].upper() != letter:
            if letter: out.append('</ul>')
            letter = name[0].upper(); out.append(f'<h2 class="ixh{"" if out else " first"}">{letter}</h2><ul class="ixl">')
        name = name.replace("'", '\u2019')
        out.append(f'<li>{name}<span class="ixp">' + ', '.join(f'<a href="#{r}"></a>' for r in keep) + '</span></li>')
    arms = [f'<div class="tarm {k}">{"<i class=kn></i><span></span>" if k == "l" else "<span></span><i class=kn></i>"}</div>' for k in 'lr']
    return (f'<section class="chapter icons ix" id="index"><div class="trow">{arms[0]}<h1 data-running="Index" data-bookmark="Index">Index</h1>{arms[1]}</div>'
            f'<div class="ixg">{"".join(out)}</ul></div></section>')


def back_cover(intro_md, legal=''):
    """Closing page: the dark scales of the front cover carried round, a painting, the Introduction's last line and the
    fan-work notice of the colophon."""
    paras = [p.strip() for p in re.split(r'\n\s*\n', intro_md) if p.strip() and not p.startswith('#')]
    strip = lambda t: re.sub(r'\(see [^)]*\)', '', re.sub(r'[*_]', '', t)).replace('  ', ' ').replace(' .', '.').replace("'", '\u2019').strip()
    close = lambda t: re.sub(r'(\S+ \S+ \S+)$', r'<span class="xl">\1</span>', t)       # its last three words stay together
    art = TUNING['back_cover_art']
    foot = f'<div class="bcfoot">{close(strip(legal))}</div>' if legal else ''
    return (f'<section class="backcover"><div class="bcart"><img src="{back_page(art)}" alt="{alt_for(art)}"></div>'
            f'<p class="bc2">{close(strip(paras[-1]))}</p><p class="bc3">{TUNING["back_cover_text"]}</p>{foot}</section>')


# The book is set on the leaves of a tome (tools/make_layout_assets.py cuts them): a left-hand and a right-hand
# ground, the page edges on the outer side.
# One edition serves the screen and the printer: pictures at up to 300 ppi at their placed size.
IMAGE_PPI = 300
LEAVES = ("<style>@page :left{background:url('build/tex/leaf_left.jpg') -46pt -52pt/612pt 792pt no-repeat}"
          "@page :right{background:url('build/tex/leaf_right.jpg') -46pt -52pt/612pt 792pt no-repeat}"
          "@page cover{background:none}@page backcover{background:none}@page part{background:#0b0b0b}</style>")      # placed from the text block's corner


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
        im = soup.new_tag('img', src=it['file'], alt=alt_for(it['file']))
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
    box, seen = {}, {}
    wp_patch.MEASURING = True           # only heights count here (this is a worker process)

    def render():
        state = json.dumps([FRONT.get(cid), SEC_BREAK, FOOT], sort_keys=True)
        if state not in seen:            # an arrangement met before is not set again
            seen[state] = compose()
        return seen[state]

    def compose():
        ch = Chapter(num, part); ch.structure(_PLAN['heads']); ch.link(_PLAN['all_ids'], _PLAN['heads'], set())
        html = ('<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><link rel="stylesheet" href="layout/book.css"></head>'
                f'<body>{ch.soup}</body></html>')
        box['ch'] = ch
        return _measure(pagemap(HTML(string=html, base_url=str(ROOT) + '/').render()))

    probe = Chapter(num, part); probe.structure(_PLAN['heads']); cid = probe.id
    key = num if probe.kind != 'appendix' else f'app-{probe.label.lower()}'
    spec = TUNING.get('heroes', {}).get(key, {})
    hdr = spec.get('header')
    flow = probe.soup.find('div', class_='flow')
    if flow is None:
        return cid, (0, None, {}, {}, set()), []      # the quick reference: one page of panels, nothing to settle
    flow_cls = flow['class']
    choices = front_choices(hdr, hdr.get('span') == 'full' or 'single' in flow_cls or 'ref' in flow_cls) if hdr else [None]
    max_blank, max_band = float(_SS.get('max_blank', 140)), float(_SS.get('max_band', 300))
    blank_for = lambda sid: float(_SS.get('max_blank_for', {}).get(sid, max_blank))      # some sections are worth a little more room
    c_page, c_split = float(_SS.get('cost_page_for', {}).get(cid, _SS.get('cost_page', 110))), float(_SS.get('cost_split', 100))
    best, log = None, []
    mine = lambda d: {k: v for k, v in d.items() if k in order}
    # each shape is planned twice: moving every section that can be made whole, and moving only those that do
    # not add a page to the chapter
    for n, (pick, strict) in enumerate([(c, k) for c in choices for k in (False, True)]):
        if pick: FRONT[cid] = pick
        # a frontispiece smaller than preferred costs a little, a much smaller one more
        small = 0 if not pick else {1.0: 0, 0.86: 8}.get(round(pick['h'] / next(c['h'] for c in choices if c['wide'] == pick['wide']), 2), 30) + (10 if pick['wide'] != choices[0]['wide'] else 0)
        for d in (SEC_BREAK, FOOT):
            for k in [k for k in d if k in box.get('order', ())]: d.pop(k)
        fixed, white, shown, refused = set(), 0.0, [], []
        pages, frag, foot = render()
        order = list(frag); box['order'] = order
        for _ in range(40):
            cand = None
            for sid in order[1:]:
                fr = frag[sid]
                if sid in SEC_BREAK or sid in FORCE or sid in fixed or len({f['page'] for f in fr}) < 2:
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
            if keep and band > blank_for(cand):
                got = gallery(box['ch'].soup, 'x', [f for f in spec.get('foot') or [] if f not in shown], band, spec, foot=True) if band <= max_band else None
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


def _settle(job):
    """The endings of a chapter's paragraphs (`line_ends`), settled from the chapter set alone, for the planner to reckon with."""
    from weasyprint import HTML
    num, idx = job; part = split_h1(chapter_file(num).read_text(encoding='utf-8'))[idx]
    for _ in range(3):
        ch = Chapter(num, part); ch.structure(_PLAN['heads']); ch.link(_PLAN['all_ids'], _PLAN['heads'], set())
        html = ('<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><link rel="stylesheet" href="layout/book.css"></head>'
                f'<body>{ch.soup}</body></html>')
        if not line_ends(HTML(string=html, base_url=str(ROOT) + '/').render()): break
    return LOOSE, TIGHT, SNUG


def plan_whole(jobs, heads, all_ids, trace_file):
    import multiprocessing as mp, logging
    logging.getLogger('weasyprint').setLevel(logging.ERROR)
    _PLAN.update(heads=heads, all_ids=all_ids)
    trace = []
    if not jobs: return trace
    with mp.get_context('fork').Pool(min(len(jobs), mp.cpu_count() or 1), maxtasksperchild=1) as pool:
        for a, b, c in pool.map(_settle, jobs, chunksize=1): LOOSE.update(a); TIGHT.update(b); SNUG.update(c)
    with mp.get_context('fork').Pool(min(len(jobs), mp.cpu_count() or 1)) as pool:
        for cid, best, log in pool.map(_plan_whole, jobs, chunksize=1):
            _, pick, br, ft, fx = best
            if pick: FRONT[cid] = pick
            SEC_BREAK.update(br); FOOT.update(ft); SEC_FIXED.update(fx)
            trace.append({'chapter': cid, 'chosen': pick, 'tried': log})
    trace_file.parent.mkdir(parents=True, exist_ok=True)
    trace_file.write_text(json.dumps(trace, indent=1, default=list), encoding='utf-8')


def plan_breaks(jobs, heads, all_ids):
    import multiprocessing as mp, logging
    logging.getLogger('weasyprint').setLevel(logging.ERROR)
    _PLAN.update(heads=heads, all_ids=all_ids)
    with mp.get_context('fork').Pool(min(len(jobs), mp.cpu_count() or 1)) as pool:
        for br, fx in pool.map(_plan_one, jobs, chunksize=1):
            SEC_BREAK.update(br); SEC_FIXED.update(fx)


def spans(pm):
    """For the running heads: the first section head of a page -> the sections that stand on the page, from the one
    that runs on from the page before to the last."""
    num = lambda i: i[4:].replace('-', '.')
    on = {}
    for e in pm:
        if e['tag'] == 'div' and re.match(r'box-sec-\d+-\d+$', e['id']) and e['h'] > 1:
            on.setdefault(e['page'], []).append(e['id'][4:])
    first = {}
    for e in pm:
        if e['tag'] == 'h2' and re.match(r'sec-\d+-\d+$', e['id']): first.setdefault(e['page'], e['id'])
    out = {sid: f'{num(on[p][0])} to {num(on[p][-1])}' for p, sid in first.items() if len(set(on.get(p, []))) > 1}
    terms = {}                                           # a page of the glossary: its first and its last term
    for e in pm:
        if e['id'] in GLOSS: terms.setdefault(e['page'], []).append(e['id'])
    out.update({t[0]: f'{GLOSS[t[0]]} to {GLOSS[t[-1]]}' for t in terms.values()}); return out


def build(only=None, out=None, html_only=False, _phase='plan', _n=0, reuse=False, start_page=1):
    import make_layout_assets
    if not (ROOT / 'build/tex/lava_scales_clean.jpg').exists():
        make_layout_assets.lava()
    if make_layout_assets.icons_stale():
        make_layout_assets.icons()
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
    all_ids |= {'icon-reference', 'enemy-icons', 'index'}      # the two appendices made by this program
    if only:        # the references to chapters that are not built are known from the headings of the manuscript
        for num in ORDER:
            text = chapter_file(num).read_text(encoding='utf-8') if chapter_file(num) else ''
            all_ids |= {f'ch-{n}' for n in re.findall(r'^# (\d+)\. ', text, re.M)} | {f'sec-{a}-{b}' for a, b in re.findall(r'^## (\d+)\.(\d+) ', text, re.M)}
            all_ids |= {f'app-{x.lower()}' for x in re.findall(r'^# Appendix ([A-Z])\. ', text, re.M)}
    state = ROOT / 'build/layout_plan.json'
    if _phase == 'plan' and not html_only:
        if reuse and state.exists():
            # the plan of an earlier build of the same text
            st = json.loads(state.read_text(encoding='utf-8'))
            SEC_BREAK.update(st['breaks']); SEC_FIXED.update(st['fixed']); PLATES.update(st['plates']); NO_PLATE.update(st['no_plate'])
            LOOSE.update(st.get('loose', [])); TIGHT.update(st.get('tight', [])); SNUG.update(st.get('snug', {}))
            FRONT.update(st.get('front', {})); FOOT.update(st.get('foot', {})); END_FREE.update(st['end_free']); NO_ENDMARK.update(st['no_endmark']); NO_PANEL.update(st['no_panel']); ATTOP.update(st.get('attop', [])); ATTOP_FORCE.update(st.get('attop_force', [])); ATTOP_NEVER.update(st.get('attop_never', []))
            return build(only, out, html_only, start_page=start_page, _phase='verify', _n=_n + 1)
        if _SS.get('mode') == 'whole':
            plan_whole(jobs, heads, all_ids, ROOT / 'build/plan_trace.json' if not only else pathlib.Path(out or ROOT / 'build/part/part.pdf').with_suffix('.trace.json'))
        elif TUNING.get('section_starts', True):
            plan_breaks(jobs, heads, all_ids)
        return build(only, out, html_only, start_page=start_page, _phase='breaks', _n=_n + 1)
    missing = set()
    for c in chapters:
        c.link(all_ids, heads, missing)
    # the Foreword is not a chapter object: its section references are linked here
    def _fore_ref(m):
        target = f'app-{m.group(3).lower()}' if m.group(3) else f'sec-{m.group(1)}-{m.group(2)}' if m.group(2) else f'ch-{m.group(1)}'
        if target in all_ids:
            return f'<a class="xref" href="#{target}">{m.group(0)}</a>'
        if not only:
            missing.add(('Foreword', m.group(0)))
        return m.group(0)
    fore = re.sub(r'§(\d+)(?:\.(\d+))?|Appendix ([A-Z])\b', _fore_ref, fore)
    intro = chapter_file('01')
    for c in chapters: quiet_icons(c.soup)
    tail = (icon_reference(chapters) + enemy_icons(chapters), (back_cover(intro.read_text(encoding='utf-8'), next((p for p in re.split(r'\n\s*\n', chapter_file('00').read_text(encoding='utf-8')) if p.strip().startswith('Based on')), '')) if intro else '')) if not only else ''
    if not only:            # the icons come before the quick reference, whose two pages then face each other at the end of the book
        icons, tail = tail
    index = book_index(chapters) if not only else ''     # before the chapters are written out: it marks the places it names
    opens = {part['chapters'][0]: part_page(i, part, chapters) for i, part in enumerate(TUNING.get('parts', []))} if not only or os.environ.get('PARTS') else {}
    body = cover + fore + (contents(chapters) if not only else '') + ''.join((icons if not only and c is chapters[-1] else '') + (index if c.id == 'app-a' else '') + opens.pop(c.num, '') + str(c.soup) for c in chapters) + tail
    # "chapters 15 to 17": each number leads to its chapter
    body = re.sub(r'(?:(?<=[Cc]hapters )|(?<= chapter ))\d+(?:(?:, | to | and )(?:<span class="nb">)?\d+)*', lambda m: re.sub(r'\d+', lambda n: f'<a class="xref" href="#ch-{n.group(0)}">{n.group(0)}</a>' if f'ch-{n.group(0)}' in all_ids else n.group(0), m.group(0)), body)
    html = f'''<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{TITLE}</title>
<link rel="stylesheet" href="layout/book.css">{LEAVES}</head><body>{body}</body></html>'''
    if only and start_page != 1:        # a chapter proofed alone keeps its page number and its side of the spread
        side = 'left' if start_page % 2 == 0 else 'right'
        html = html.replace('</head>', f'<style>html{{break-before:{side}}}@page:first{{counter-reset:page {start_page}}}</style></head>', 1)
    (ROOT / 'build').mkdir(exist_ok=True)
    # The saved copy sits in build/, one level below the repository root that every asset URL is relative to.
    # Asset URLs are rewritten for it (fragment-only links are left alone, so the contents, cross-references
    # and glossary links still work in a browser). WeasyPrint is given the root as base_url instead.
    saved = re.sub(r'\b(src|href)="(?!#|[a-z]+:|/|\.\./)([^"]+)"', r'\1="../\2"', html)
    saved = re.sub(r"url\('((?:assets|build)/[^']+)'\)", r"url('../\1')", saved)
    work = ROOT / 'build'; stem = 'book'
    if only:                            # a partial build leaves the files of the book alone
        work = pathlib.Path(out).resolve().parent if out else ROOT / 'build/part'; stem = pathlib.Path(out).stem if out else 'part'
        work.mkdir(parents=True, exist_ok=True)
        saved = saved.replace('="../', f'="{os.path.relpath(ROOT, work)}/').replace("url('../", f"url('{os.path.relpath(ROOT, work)}/")
    hp = work / f'{stem}.html'; hp.write_text(saved, encoding='utf-8')
    report = {'chapters': len(chapters), 'unresolved_refs': sorted(missing), 'missing_icons': sorted(MISSING_ICONS),
              'unplaced_figures': sorted(UNPLACED), 'missing_alt': sorted(MISSING_ALT)}
    if html_only:
        print(json.dumps(report, ensure_ascii=False)); return report
    import wp_patch  # noqa: F401  (column-balancing patch; must precede rendering)
    from weasyprint import HTML
    # Images are embedded at no more than IMAGE_PPI at their placed size (none is enlarged).
    img_opts = dict(optimize_images=True, dpi=IMAGE_PPI, jpeg_quality=88)
    doc = HTML(string=lighter_images(html), base_url=str(ROOT) + '/').render(**img_opts)
    pm = pagemap(doc)
    ends = {e['id'][4:]: e for e in pm if e['id'].startswith('end-') and e['tag'] == 'div'}
    again = lambda phase: build(only, out, html_only, start_page=start_page, _phase=phase, _n=_n + 1)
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
        return again('verify')          # galleries, end paintings, and the headings that open a column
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
    if _n < 40 and line_ends(doc): return again('verify')
    # the running heads name the sections each page holds: known once the pages are settled (they move nothing)
    run = spans(pm)
    if run != RUN and _n < 42:
        RUN.clear(); RUN.update(run)
        return again('verify')
    if not only:
        # the pages of the Index, each named once: known now
        now_at = {}
        for e in pm: now_at.setdefault(e['id'], e['page'])
        if now_at != PAGES and _n < 44:
            PAGES.clear(); PAGES.update(now_at)
            return again('verify')
    if not only:
        state.write_text(json.dumps({'loose': sorted(LOOSE), 'tight': sorted(TIGHT), 'snug': dict(sorted(SNUG.items())), 'breaks': SEC_BREAK, 'fixed': sorted(SEC_FIXED), 'front': FRONT, 'foot': FOOT, 'plates': PLATES, 'no_plate': sorted(NO_PLATE),
                                     'end_free': END_FREE, 'no_endmark': sorted(NO_ENDMARK), 'no_panel': sorted(NO_PANEL), 'attop': sorted(ATTOP), 'attop_force': sorted(ATTOP_FORCE), 'attop_never': sorted(ATTOP_NEVER)}, indent=1), encoding='utf-8')
    doc.metadata.title = TITLE; doc.metadata.authors = ['PittedPanda']; doc.metadata.lang = 'en-GB'
    out = pathlib.Path(out).resolve() if out else work / f'{stem}.pdf'
    doc.metadata.description = SUBJECT; doc.metadata.keywords = ['board game', 'rulebook', 'Dark Souls', 'second edition']; doc.metadata.generator = 'WeasyPrint'
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); doc.metadata.created = doc.metadata.modified = now
    wp_patch.LINK_NAMES.update(link_names(chapters))
    # tagged: structure, reading order, language and the alternative texts; the file says it is PDF/UA-1, which veraPDF confirms
    doc.write_pdf(str(out), pdf_tags=True, finisher=finish, **img_opts)
    report['overruns'] = overruns(doc)
    report.update(foot_galleries=sorted(FOOT), frontispieces={k: ('wide ' if v['wide'] else '') + str(v['h']) for k, v in FRONT.items()})
    report.update(passes=_n + 1, section_breaks={k: sum(1 for v in SEC_BREAK.values() if v == k) for k in ('page', 'column')}, plates=len([s for s in PLATES if s not in NO_PLATE]), no_endmark=sorted(NO_ENDMARK), galleries=sorted(e['id'][6:] for e in pm if e['id'].startswith('panel-')), no_gallery=sorted(NO_PANEL), pages=len(doc.pages), out=str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out), patch=wp_patch.PATCH_APPLIED)
    (work / ('pagemap.json' if not only else f'{stem}.pagemap.json')).write_text(json.dumps(pagemap(doc), indent=0), encoding='utf-8')
    (work / ('report.json' if not only else f'{stem}.report.json')).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    return report


SUBJECT = 'The rules of Dark Souls: The Board Game, Second Edition'


def LEAF_SIZES():
    return {img_size(f'build/tex/leaf_{side}.jpg') for side in ('left', 'right')}


def finish(doc, pdf):
    """The file opens as a book, in spreads with the cover on the right, with its bookmarks beside it; and its title,
    author, subject and dates are given a second time in XMP, where newer programs look for them. The columns of the
    Contents are taken out of its tags: a table of contents may hold only its own entries (PDF/UA-1, clause 7.2)."""
    by_ref = {o.reference if isinstance(o.reference, bytes) else o.reference.encode(): o for o in pdf.objects if isinstance(o, dict)}
    for toc in [o for o in by_ref.values() if o.get('S') == '/TOC']:
        flat = []
        for r in toc['K']:
            kid = by_ref.get(r if isinstance(r, bytes) else str(r).encode())
            if kid is not None and kid.get('S') == '/NonStruct':
                for g in kid['K']:
                    by_ref[g if isinstance(g, bytes) else str(g).encode()]['P'] = toc.reference
                    flat.append(g)
                kid['K'] = type(toc['K'])([])
            else:
                flat.append(r)
        toc['K'][:] = flat
        # each chapter's entry holds a list of its own, one entry to a section
        for entry in [by_ref.get(r if isinstance(r, bytes) else str(r).encode()) for r in flat]:
            if entry is None or entry.get('S') != '/TOCI' or len(entry['K']) < 2: continue
            subs = list(entry['K'])[1:]; sub = pydyf.Dictionary({'Type': '/StructElem', 'S': '/TOC', 'K': pydyf.Array([]), 'P': entry.reference}); pdf.add_object(sub)
            for r in subs:
                link = by_ref[r if isinstance(r, bytes) else str(r).encode()]
                item = pydyf.Dictionary({'Type': '/StructElem', 'S': '/TOCI', 'K': pydyf.Array([link.reference]), 'P': sub.reference}); pdf.add_object(item); link['P'] = item.reference; sub['K'].append(item.reference)
            entry['K'][1:] = [sub.reference]
    # the bookmarks of the cover and the part pages lead to the top of the page, not to the title half-way down it
    for o in [o for o in by_ref.values() if 'Title' in o and 'Dest' in o]:
        title = getattr(o['Title'], 'string', '')
        if title == 'Cover' or title.startswith('Part '): o['Dest'][2:4] = [0, 792]
        else: o['Dest'][2] = 0      # a centred title stands half-way across: the view opens at the left edge
    # the painted ground of the leaves lies on a layer that a reader can hide, to read or print on white
    leaves = [o for o in pdf.objects if hasattr(o, 'extra') and o.extra.get('Subtype') == '/Image' and (o.extra.get('Width'), o.extra.get('Height')) in LEAF_SIZES()]
    if leaves:
        layer = pydyf.Dictionary({'Type': '/OCG', 'Name': pydyf.String('Parchment')}); pdf.add_object(layer)
        for o in leaves: o.extra['OC'] = layer.reference
        pdf.catalog['OCProperties'] = pydyf.Dictionary({'OCGs': pydyf.Array([layer.reference]), 'D': pydyf.Dictionary({'Name': pydyf.String('Layers'), 'Order': pydyf.Array([layer.reference]), 'ON': pydyf.Array([layer.reference])})})      # no automatic print state: PDF/UA-1 (7.10) forbids it
    pdf.catalog['PageLayout'] = '/TwoPageRight'; pdf.catalog['PageMode'] = '/UseOutlines'
    doc.metadata.include_in_pdf(pdf, 'ua', 1, None, True)


def link_names(chapters):
    """What a link leads to, in words: the description a screen reader gives, in place of the anchor's raw name."""
    names = {'icon-reference': 'Appendix C, Icon Reference', 'enemy-icons': 'Appendix D, Enemy and Phantom Icons', 'contents': 'Contents', 'index': 'Index'}
    for c in chapters:
        names[c.id] = f'{c.kicker}, {c.title}' if c.kicker else c.title
        for sid, num, title in c.sections: names[sid] = f'Section {num}, {title}' if num else title
    return {k: re.sub(r'<[^>]+>', '', v) for k, v in names.items()}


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


ENEMY_SETS = ['Core', 'Darkroot', 'Explorers', 'Iron Keep', "Executioner's Chariot", 'PWA', 'ToG']
SET_NAMES = {'Core': 'Core Set', 'PWA': 'Painted World of Ariamis', 'ToG': 'Tomb of Giants'}


def enemy_icons(chapters):
    """The page that faces the Icon Reference: the icon of every enemy and phantom of chapter 2, sorted by set, for the
    player who sees an icon on an encounter card and looks for its name. Names, icons and sets are read from the lists
    of §2.2 and §2.4, so that the page cannot differ from them."""
    two = next(c for c in chapters if c.num == '02').soup; sets = {k: [] for k in ENEMY_SETS}; groups = []

    def cell(img, name, slot='span'):
        return f'<li class="ek"><img src="{img["src"]}" alt=""><span>{name}</span></li>'
    for li in two.find(id='sec-2-2').find_parent('div', class_='sec').find_all('li'):
        words = ' '.join(li.get_text().replace('\u00a0', ' ').replace('\u2019', "'").split()); imgs = li.find_all('img')
        m = re.match(r'\d+x ([^(]+?) \(', words); box = next((k for k in ENEMY_SETS if f'({k})' in words), None)
        if not m or not imgs or not box: raise SystemExit(f'enemy_icons: not understood: {li.get_text()}')
        name = m.group(1)
        sets[box].append(cell(imgs[0], name.replace("'", '\u2019')))
        if len(imgs) > 1: sets[box].append(cell(imgs[1], 'Phalanx'))
    for k in ENEMY_SETS: groups.append((SET_NAMES.get(k, k).replace("'", '\u2019'), sets[k]))
    for h in two.find(id='sec-2-4').find_parent('div', class_='sec').find_all('h3'):
        ul = h.find_next('ul'); groups.append((h.get_text(), [cell(li.find('img'), ' '.join(li.get_text().split())) for li in ul.find_all('li')]))
    body = ''.join(f'<div class="ekk{" nc" if t in ("Iron Keep", "Standard Summons") else ""}"><h2 class="ekh">{t}</h2><ul class="ekl">{"".join(c)}</ul></div>' for t, c in groups)
    return lettered('enemy-icons', 'D', 'Enemy and Phantom Icons', f'<div class="ekgrid">{body}</div>')


def quiet_icons(soup):
    """An icon that stands beside its own name adds nothing for a reader who hears the page: "chest, chest icon". Such an
    icon is given no alternative text, and tools/wp_patch.py leaves it out of the tags."""
    said = lambda t: re.sub(r'[^a-z0-9 ]+', ' ', t.lower().replace('\u00a0', ' ').replace('\u2019', "'"))
    for img in soup.find_all('img', class_='icon'):
        block = img.find_parent(['p', 'li', 'td', 'th', 'h2', 'h3', 'div'])
        if block is None or not img.get('alt'): continue
        name = said(re.sub(r' icon$', '', img['alt'])).split()
        before = ''.join(str(t) for t in reversed([t for t in img.find_all_previous(string=True, limit=8) if block in t.parents or t.parent is block]))
        after = ''.join(str(t) for t in [t for t in img.find_all_next(string=True, limit=5) if block in t.parents or t.parent is block])
        near = said(before)[-46:] + ' | ' + said(after)[:30]
        if img.find_parent(id=re.compile('^box-sec-2-[24]')) is not None or all(re.search(r'\b' + re.escape(w[:5]), near) for w in name if w not in ('a', 'of', 'the', 'with', 'and')):
            img['alt'] = ''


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


def overruns(doc, slack=1.5):
    """Tables, pictures and lines of text that run out of their column, or, outside the columns, off the
    measure of the page. A layout engine reports none of these, and the next column hides them from a quick look."""
    out, col = [], 252.0
    def walk(box, pno, left, right):
        kind = type(box).__name__
        if getattr(box, 'style', None) is not None and box.style['position'] in ('absolute', 'fixed'):
            return
        w = getattr(box, 'width', None)
        if isinstance(w, (int, float)) and kind == 'BlockBox' and abs(w * .75 - col) < 0.6 and right - left > col + 2:
            left = box.content_box_x() * .75; right = left + w * .75
        if kind in ('TableBox', 'TextBox') or 'Replaced' in kind:
            x = box.position_x * .75; e = x + w * .75
            if x < left - slack or e > right + slack:
                el = box.element
                what = getattr(box, 'text', '') or (el.get('src') if el is not None else '') or (el.tag if el is not None else kind)
                out.append(f'p{pno} {kind} {what[-50:]}: {x:.0f} to {e:.0f}, room {left:.0f} to {right:.0f}')
        for c in getattr(box, 'children', []) or []:
            walk(c, pno, left, right)
    for i, page in enumerate(doc.pages, 1):
        pb = page._page_box
        for c in pb.children:
            if not type(c).__name__.startswith('Margin'):
                walk(c, i, pb.content_box_x() * .75, (pb.content_box_x() + pb.width) * .75)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only'); ap.add_argument('--out'); ap.add_argument('--html-only', action='store_true')
    ap.add_argument('--start-page', type=int, default=1, help='with --only: the number of the first page (even: a left-hand page)')
    ap.add_argument('--reuse', action='store_true', help='reuse the layout plan of the last full build (build/layout_plan.json)')
    a = ap.parse_args()
    if a.start_page != 1 and not a.only: ap.error('--start-page is for a partial build (--only)')
    r = build(set(a.only.split(',')) if a.only else None, a.out, a.html_only, reuse=a.reuse, start_page=a.start_page)
    # A full build with an unresolved cross-reference or a missing icon is a failed build: the reference would
    # print as plain text and the icon would be left out. (A partial build cannot resolve other chapters.)
    if not a.only and (r.get('unresolved_refs') or r.get('missing_icons') or r.get('unplaced_figures') or r.get('missing_alt') or r.get('overruns')):
        print('BUILD FAILED: unresolved references, missing icons, figures without a place, pictures without alternative text or tables, pictures and lines wider than their column (see the report above)', file=sys.stderr)
        sys.exit(1)
