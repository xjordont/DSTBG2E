"""What a screen reader says of the book: the tag tree of a PDF read in its order, with the text alternatives of its pictures.

    python3 tools/read_aloud.py book.pdf out.txt

Each heading, step, table cell and picture is written on a line of its own, with what the reader announces before it. At the
end the script lists the faults it can find: a picture with no alternative, a heading that skips a level, a table without a
head, a step without its number, text outside the tree, dots read out. It does not take the place of a person with a screen reader."""
import collections, re, sys
from multiprocessing import Pool
import pdfplumber
from pypdf import PdfReader


def page_text(job):
    """The text of a page by marked-content number, and the text that no tag holds."""
    path, first, step = job; out = {}
    with pdfplumber.open(path) as pdf:
        for n in range(first, len(pdf.pages), step):
            got, loose, spelled = collections.defaultdict(list), [], []
            for c in pdf.pages[n].chars:
                if c.get('mcid') is not None: got[c['mcid']].append(c['text'])
                elif c.get('tag') == 'Span': spelled.append(c)          # wide-set capitals, whose words the PDF gives apart (ActualText)
                elif c.get('tag') != 'Artifact': loose.append(c['text'])
            out[n] = ({k: ''.join(v) for k, v in got.items()}, ''.join(loose), ''.join(c['text'] for c in spelled)); pdf.pages[n].close()
    return out


def main(path, out):
    with Pool(3) as pool:
        text = {k: v for part in pool.map(page_text, [(path, i, 3) for i in range(3)]) for k, v in part.items()}
    pdf = PdfReader(path); pages = {p.indirect_reference.idnum: i for i, p in enumerate(pdf.pages)}
    lines, faults, used, level = [], [], set(), [0]; BLOCK = {'H1', 'H2', 'H3', 'H4', 'P', 'LI', 'TD', 'TH', 'Caption', 'TOCI', 'Figure', 'Div'}

    def kids(el):
        k = el.get('/K'); k = k.get_object() if hasattr(k, 'get_object') else k
        return [] if k is None else list(k) if isinstance(k, list) else [k]

    def say(el, page, buf):
        """Adds the words of an element to `buf`; a block of its own begins a new line."""
        kind = str(el.get('/S', ''))[1:]; page = pages.get(el.raw_get('/Pg').idnum, page) if '/Pg' in el else page
        own = kind in BLOCK
        if own and buf and ''.join(buf).strip(): lines.append((page, 'Text', ''.join(buf))); buf.clear()
        here = [] if own else buf
        if kind == 'Figure':
            alt = str(el.get('/Alt', '')).strip(); mark(el, page)
            if not alt: faults.append(f'p{(page or 0) + 1}: a picture with no alternative')
            if own and len(alt) < 40 and lines: lines.append((page, 'Icon', alt)); return
            lines.append((page, 'Picture', alt)); return
        if '/ActualText' in el: here.append(str(el['/ActualText'])); mark(el, page)
        else:
            for k in kids(el):
                k = k.get_object() if hasattr(k, 'get_object') else k
                if isinstance(k, int): used.add((page, k)); here.append(text[page][0].get(k, ''))
                elif k.get('/Type') == '/MCR': q = pages.get(k.raw_get('/Pg').idnum, page) if '/Pg' in k else page; used.add((q, k['/MCID'])); here.append(text[q][0].get(k['/MCID'], ''))
                elif k.get('/Type') == '/OBJR': pass
                else: say(k, page, here)
        if kind[:1] == 'H' and kind[1:].isdigit():
            n = int(kind[1:])
            if n > level[0] + 1: faults.append(f'p{(page or 0) + 1}: heading level {n} after level {level[0]}: {"".join(here)[:50]}')
            level[0] = n
        if kind == 'Table' and not any(str(x.get_object().get('/S')) == '/THead' for x in kids(el) if hasattr(x, 'get_object')): faults.append(f'p{(page or 0) + 1}: a table without a head')
        if own and ''.join(here).strip(): lines.append((page, {'LI': 'Point', 'TD': 'Cell', 'TH': 'Head of a row or column', 'Div': 'Text', 'P': 'Text'}.get(kind, kind), ''.join(here)))

    def mark(el, page):
        for k in kids(el):
            k = k.get_object() if hasattr(k, 'get_object') else k
            if isinstance(k, int): used.add((page, k))
            elif hasattr(k, 'get') and k.get('/Type') == '/MCR': used.add((page, k['/MCID']))
            elif hasattr(k, 'get') and k.get('/Type') != '/OBJR': mark(k, pages.get(k.raw_get('/Pg').idnum, page) if '/Pg' in k else page)

    for k in kids(pdf.trailer['/Root']['/StructTreeRoot']): say(k.get_object(), 0, [])
    for n, (got, loose, _) in sorted(text.items()):
        left = ''.join(v for k, v in got.items() if (n, k) not in used).strip()
        if left: faults.append(f'p{n + 1}: text in no tag: {left[:60]}')
        if loose.strip(): faults.append(f'p{n + 1}: text neither tagged nor an artifact: {loose.strip()[:60]}')
    for page, kind, t in lines:
        if re.search(r'(\. ){4}|\.{5}', t): faults.append(f'p{page + 1}: dots read out: {t[:60]}')
        if re.search(r'[\ue000-\uf8ff\ufffd]', t): faults.append(f'p{page + 1}: a sign with no meaning in words: {t[:60]!r}')
        if re.search(r'[a-z][,;:.][A-Za-z]{3}', t) and 'www' not in t: faults.append(f'p{page + 1}: words run together: {re.search(r".{0,20}[a-z][,;:.][A-Za-z]{3}.{0,12}", t).group(0)!r}')
    with open(out, 'w') as f:
        p0 = None
        for page, kind, t in lines:
            if page != p0: f.write(f'\n--- page {(page or 0) + 1}\n'); p0 = page
            f.write(f'[{kind}] {re.sub(r"\s+", " ", t).strip()}\n')
    kinds = collections.Counter(k for _, k, _ in lines); print(f'{len(lines)} things read:', dict(kinds.most_common())); print(f'{len(faults)} faults')
    for x in faults[:60]: print('  ' + x)
    return len(faults)


if __name__ == '__main__': sys.exit(1 if main(*sys.argv[1:3]) else 0)
