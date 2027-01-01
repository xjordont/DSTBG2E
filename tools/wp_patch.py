"""WeasyPrint column-balancing patch (tested on WeasyPrint 70).

When balancing the last column set of a multi-column container, WeasyPrint grows the trial height by the
height of the first leftover block. Where sections are wrapped in block containers that is a whole section,
so the last page of a chapter ends with one column far longer than the other. This patch makes the step the
height of the first line or first unbreakable block instead, and then walks the last step again in smaller ones. Import this module before rendering."""
import inspect
import weasyprint.layout.block as wblock
import weasyprint.layout.column as wcol
from weasyprint.formatting_structure import boxes  # noqa: F401 (used by the injected helper)

OLD = """                        for child in next_box.children:
                            if child.is_in_normal_flow():
                                next_box_height = child.margin_height()
                                break"""
NEW = """                        next_box_height = _first_unit_height(next_box)"""
HELPER = '''

def _first_unit_height(box):
    """Distance from the top of box to the foot of its first line or first unbreakable block."""
    top = box.content_box_y()
    node = box
    while True:
        first = next((c for c in getattr(node, 'children', []) if c.is_in_normal_flow()), None)
        if first is None:
            return node.margin_height() + node.position_y - top if node is not box else 0
        breakable = (isinstance(first, boxes.BlockBox) and first.children
                     and first.style['break_inside'] not in ('avoid', 'avoid-page', 'avoid-column'))
        if isinstance(first, boxes.LineBox) or not breakable:
            return first.position_y + first.margin_height() - top
        node = first
'''
PATCH_APPLIED = False
if 'PATCHED' not in wcol.__dict__:
    src = inspect.getsource(wcol)
    step = "                add_height = 1 if lost_space == inf else lost_space"
    start = "                        balancing = True\n"
    done = """                if column_skip_stack is None:
                    # We rendered the whole content, stop
                    break
"""
    mean = "                        height = sum(consumed_heights) / count\n"
    if mean in src and OLD in src and step in src and start in src and done in src:
        src = src.replace(OLD, NEW) + HELPER
        src = src.replace(step, "                add_height = 1 if lost_space == inf else min(lost_space, 3 if fine else 12)")
        # The mean counts the space above and below whatever stands at the break, which the balanced columns lose
        src = src.replace(mean, mean.replace(" / count", " / count - 32"))
        # The last step of up to 12 px is taken back and walked again in steps of 3, so that the ornament under the
        # columns is not pushed to the next page by room the columns do not need
        src = src.replace(done, """                if column_skip_stack is None:
                    if fine or add_height <= 3:
                        break
                    height += 3 - add_height
                    fine = True
                    continue
""")
        src = src.replace(start, start + "                        lost_space = inf\n                        fine, add_height = False, 0\n")
        src = src.replace('from .absolute import absolute_layout',
                          'from .absolute import absolute_layout\nfrom ..formatting_structure import boxes')
        exec(compile(src, wcol.__file__, 'exec'), wcol.__dict__)
        wblock.columns_layout = wcol.columns_layout
        wcol.PATCHED = True
        PATCH_APPLIED = True
    else:  # WeasyPrint changed: render unpatched and say so, rather than fail the build
        print('wp_patch: WeasyPrint source differs from the tested version; column-balancing patch NOT applied')
else:
    PATCH_APPLIED = True


# Second patch: a first line that overflows by a rounding error.
# split_text_box can return a first line a fraction of a pixel wider than the room it was given (pango measures in
# whole units). WeasyPrint then treats the line as overflowing and, when the text follows an inline box that cannot
# be broken (an italic keyword), moves that box and everything after it to the next line: the line before is left
# with three or four words stretched across the column. A line that fits within a rounding error is taken as
# fitting.
import weasyprint.layout.inline as winline
from weasyprint.formatting_structure import boxes as wboxes

_split_text_box = winline.split_text_box


def _split_text_box_fitting(context, box, available_width, skip, is_line_start=True):
    result = _split_text_box(context, box, available_width, skip, is_line_start)
    line = result[0]
    if line is not None and available_width is not None and 0 < line.width - available_width < 0.75:
        line.width = available_width
    return result


winline.split_text_box = _split_text_box_fitting


# Third patch: the space above a block that opens a column.
# WeasyPrint drops the margin above a block that opens a page after an unforced break only if the block is a child of
# the root; inside a section it keeps it, so that a column which begins with a new heading, paragraph or list starts
# lower than its neighbour. The block a column begins with is set flush, and so is the first block inside it. The
# trial heights of the balancing are measured in the same way, so a heading cannot go back and forth between columns.
_FLUSH = ('h2', 'h3', 'h4', 'p', 'ul', 'ol', 'li')
_block_box_layout = wblock.block_box_layout


def _column_layout(context, box, bottom_space, skip_stack, *args, **kwargs):
    if not skip_stack or not getattr(box, 'is_column', False):
        return _block_box_layout(context, box, bottom_space, skip_stack, *args, **kwargs)
    changed, node, stack = [], box, skip_stack
    while stack:                              # the block the column goes on with: a new one if nothing is left to skip
        (index, stack), = stack.items()
        if index >= len(getattr(node, 'children', ())):
            node = None; break
        node = node.children[index]
    while node is not None and getattr(node, 'element_tag', None) in _FLUSH + ('div',):
        margin = node.style['margin_top']
        if (node.element_tag != 'div' or 'example' in (node.element.get('class') or '').split()) and margin != 'auto' and margin.value > 0:
            changed.append((node, node.style)); node.style = node.style.copy(); node.style['margin_top'] = margin._replace(value=0)
        node = next((c for c in getattr(node, 'children', ()) if c.is_in_normal_flow()), None)
    try:
        return _block_box_layout(context, box, bottom_space, skip_stack, *args, **kwargs)
    finally:
        for node, style in changed:
            node.style = style


wblock.block_box_layout = _column_layout


# Fourth patch: the words of a justified line.
# To spread a line, WeasyPrint sets its text anew with wider spaces, and assumes that each piece grows by exactly
# that much. The new setting loses the kerning about the spaces, so the piece is a point or so wider than its box:
# it runs up against an italic word that follows it, or past the edge of the column. Here every piece is measured
# as it will be drawn, and the difference is taken out of all the spaces of the line.
# While pages are only being measured (MEASURING) lines are not spread at all: it changes nothing but the x of words.
MEASURING = False
from weasyprint.text.line_break import line_size as _line_size


def _drawn(context, box, spacing):
    layout = winline.create_layout(box.text, box.style, context, max_width=None, justification_spacing=spacing)
    layout.set_text(box.text, justify=True)       # as it is set when the page is drawn
    width = _line_size(layout.get_first_line()[0], box.style)[0]
    layout.deactivate()
    return layout, width


def _spaced_boxes(box):
    if isinstance(box, wboxes.TextBox):
        if winline.count_expandable_spaces(box):
            yield box
    elif isinstance(box, (wboxes.LineBox, wboxes.InlineBox)):
        for child in box.children:
            yield from _spaced_boxes(child)


def _justify_line(context, line, extra_width):
    spaces = winline.count_expandable_spaces(line)
    if not spaces or MEASURING:
        return
    spacing = extra_width / spaces
    grown = sum(_drawn(context, b, spacing)[1] - b.width for b in _spaced_boxes(line))
    _add_word_spacing(context, line, spacing - (grown - extra_width) / spaces, 0)


def _add_word_spacing(context, box, justification_spacing, x_advance):
    if isinstance(box, wboxes.TextBox):
        box.justification_spacing = justification_spacing
        box.position_x += x_advance
        if winline.count_expandable_spaces(box) > 0:
            box.pango_layout, width = _drawn(context, box, justification_spacing)
            x_advance += width - box.width
            box.width = width
        return x_advance
    return _word_spacing(context, box, justification_spacing, x_advance)


_word_spacing = winline.add_word_spacing
winline.add_word_spacing = _add_word_spacing       # the original walks the line and calls this one for each piece
winline.justify_line = _justify_line


# Fifth patch: pictures.
# With optimize_images every JPEG is encoded a second time, and one finer than the wanted dpi is written at Pillow's
# default quality: the even parchment of the pages then shows the 8-dot squares of the codec. A JPEG is passed on as
# it is, a reduced one is written finely, and a large picture with a clear ground (a model, a card) goes in as a JPEG
# with its mask beside it, a tenth of its size as plain dots.
import io
import numpy as _np
import pydyf
import weasyprint.images as wimages
from PIL import Image as _Image

_raster_init, _raster_x = wimages.RasterImage.__init__, wimages.RasterImage.get_x_object


def _raster(self, pillow_image, image_id, image_data, filename=None, cache=None, orientation='none', options=wimages.DEFAULT_OPTIONS):
    if pillow_image.format in ('JPEG', 'MPO'):
        options = {**options, 'optimize_images': False, 'jpeg_quality': None}
    _raster_init(self, pillow_image, image_id, image_data, filename, cache, orientation, options)


def _jpeg(im, extra, interpolate):
    f = io.BytesIO(); im.save(f, 'JPEG', quality=92, subsampling=0, optimize=True)
    d = pydyf.Dictionary({'Type': '/XObject', 'Subtype': '/Image', 'Width': im.width, 'Height': im.height, 'ColorSpace': '/DeviceRGB', 'BitsPerComponent': 8,
                          'Interpolate': 'true' if interpolate else 'false', 'Filter': '/DCTDecode'})
    d.update(extra); return pydyf.Stream([f.getvalue()], d)


def _x_object(self, interpolate, dpi_ratio):
    photo = self.mode == 'RGBA' and self.width * self.height * min(1, dpi_ratio) ** 2 >= 40000
    if self.format == 'JPEG' and self.mode == 'RGB' and dpi_ratio < 1 or photo:
        im = _Image.open(io.BytesIO(self.image_data.data)); im.load()
        if photo:                                  # colour runs on under the clear parts, so that no edge rings
            a = _np.asarray(im.convert('RGBA')).astype(_np.float32); k = a[..., 3:] / 255; mean = (a[..., :3] * k).sum(axis=(0, 1)) / max(k.sum(), 1)
            rgb = _np.where(k > .02, a[..., :3], mean); im = _Image.fromarray(rgb.astype('uint8')); mask = _Image.fromarray(a[..., 3].astype('uint8'))
        size = (max(1, round(self.width * min(1, dpi_ratio))), max(1, round(self.height * min(1, dpi_ratio))))
        if size != im.size: im = im.resize(size, _Image.LANCZOS)
        if not photo: return _jpeg(im, {}, interpolate)
        if size != mask.size: mask = mask.resize(size, _Image.LANCZOS)
        if mask.getextrema()[0] == 255: return _jpeg(im, {}, interpolate)
        return _jpeg(im, {'SMask': pydyf.Stream([mask.tobytes()], {'Type': '/XObject', 'Subtype': '/Image', 'Width': size[0], 'Height': size[1], 'ColorSpace': '/DeviceGray',
                                                                   'BitsPerComponent': 8, 'Interpolate': 'true' if interpolate else 'false'}, compress=True)}, interpolate)
    return _raster_x(self, interpolate, dpi_ratio)


wimages.RasterImage.__init__ = _raster
wimages.RasterImage.get_x_object = _x_object


# Sixth patch: links. WeasyPrint lays a link over every box inside a linked block, one upon another, and describes it by
# the raw name of its anchor. A link lying within one to the same place is left out, and so is one without a height;
# the description is the name of the place (LINK_NAMES, set by the build) or the words of the link.
import weasyprint.pdf as wpdf
LINK_NAMES = {}
_add_links = wpdf.add_links


def _links_once(links_and_anchors, matrix, pdf, page, names, tags):
    links, anchors = links_and_anchors; kept = []
    for kind, target, r, box in links:
        if abs(r[2] - r[0]) < 1 or abs(r[3] - r[1]) < 1: continue
        if any(t == target and q[0] - 4 <= r[0] and q[1] - 6 <= r[1] and r[2] <= q[2] + 4 and r[3] <= q[3] + 6 for _, t, q, _ in kept): continue
        kept.append((kind, target, r, box))
    _add_links((kept, anchors), matrix, pdf, page, names, tags)
    for kind, target, r, box in kept:
        note = getattr(box, 'link_annotation', None)
        if note is not None and 'Contents' in note:
            words = ' '.join(''.join(box.element.itertext()).split()) if box.element is not None else ''
            note['Contents'] = pydyf.String(LINK_NAMES.get(target.lstrip('#')) or words or target)


wpdf.add_links = _links_once


# Seventh patch: the tags. A block that WeasyPrint makes inside an element for its own ends (round the words of a flex
# or inline block) took the tag of the element again: a heading within the heading, a link within the link. The box of a
# figure was given in CSS pixels from the top of the page; PDF counts points from its foot. A header cell says of
# what it is the head. The rows of the Contents are tagged as such.
import weasyprint.pdf.tags as wtags
PAGE_HEIGHT = 792
_src = inspect.getsource(wtags)
_subs = [
    # the first cell of a body row (scope="row", set by the build) is the head of its row, and is linked to its cells
    ("        # Ignore anonymous blocks created for table cells.\n", "        # Ignore anonymous blocks created for table cells.\n        if tag == 'TD' and box.element.get('scope') == 'row':\n            tag = 'TH'\n"),
    ("cell.element_tag == 'th'", "(cell.element_tag == 'th' or cell.element.get('scope') == 'row')"),
    ("cell.element_tag == 'td'", "cell.element_tag == 'td' and cell.element.get('scope') != 'row'"),
    ("    tag = _get_pdf_tag(element_tag)\n", "    tag = _get_pdf_tag(element_tag)\n    if tag == 'Div' and box.element.get('class') in ('toc', 'tc', 'tc long', 'tc tcpart'):\n        tag = {'toc': 'TOC', 'tc': 'TOCI', 'tc long': 'TOCI', 'tc tcpart': 'TOCI'}[box.element.get('class')]\n"
     "    if tag in _ONCE and box.element is not None and _OWNER.get(id(parent)) is box.element:\n        tag = 'NonStruct'\n"),
    ("        'P': parent.reference,\n    })\n    pdf.add_object(element)\n", "        'P': parent.reference,\n    })\n    pdf.add_object(element)\n    if box.element is not None:\n        _OWNER[id(element)] = box.element; _KEEP.append(element)\n"),
    ("            'BBox': pydyf.Array((x1, y1, x2, y2)),\n", "            'BBox': pydyf.Array((round(x1 * .75, 2), round(PAGE_HEIGHT - y2 * .75, 2), round(x2 * .75, 2), round(PAGE_HEIGHT - y1 * .75, 2))),\n"),
    ("        element['A'] = pydyf.Dictionary({'O': '/Table'})\n", "        element['A'] = pydyf.Dictionary({'O': '/Table'})\n        if tag == 'TH':\n            element['A']['Scope'] = '/Row' if box.element is not None and box.element.get('scope') == 'row' else '/Column'\n"),
    # the running heads and folios are drawn as artifacts (below), so that nothing of them is left to tag
    ("        for child in box.children:\n            tuple(_build_box_tree(\n                child, parent, pdf, page_number, nums, annotations, tags))\n        return\n", "        return\n"),
]
if all(a in _src for a, _ in _subs):
    for a, b in _subs: _src = _src.replace(a, b)
    wtags.__dict__.update(PAGE_HEIGHT=PAGE_HEIGHT, _OWNER={}, _KEEP=[], _ONCE=('H1', 'H2', 'H3', 'H4', 'Link', 'Caption', 'P', 'TOC', 'TOCI', 'Div', 'Figure'))
    exec(compile(_src, wtags.__file__, 'exec'), wtags.__dict__)
    wpdf.add_tags = wtags.add_tags
    import weasyprint.document as _wdoc, weasyprint.pdf.stream as _wstream
    _draw_page, _marked_flow = _wdoc.draw_page, _wstream.Stream.marked

    _handle_leader = winline.handle_leader

    def _handle_leader_unread(context, line, containing_block):
        _handle_leader(context, line, containing_block)
        for box in line.descendants():                     # the dots of the Contents are drawn, and not read
            if getattr(box, 'is_leader', False):
                box.in_margin = True
                for b in box.descendants(): b.in_margin = True
    winline.handle_leader = _handle_leader_unread

    def _draw_page_marked(page, stream):
        for box in page.children:
            if isinstance(box, wboxes.MarginBox):
                for b in box.descendants(): b.in_margin = True
        _draw_page(page, stream)
    _wdoc.draw_page = _draw_page_marked
    _wstream.Stream.marked = lambda self, box, tag: self.artifact() if getattr(box, 'in_margin', False) else _marked_flow(self, box, tag)
else:
    print('wp_patch: WeasyPrint source differs from the tested version; tag patch NOT applied'); PATCH_APPLIED = False


# Eighth patch: the space at the end of a line. It is dropped from the drawn text, so that a program reading the tagged text
# joins the last word of a line to the first of the next. It is drawn again here: it has no ink and moves nothing.
# Capitals set far apart (a chapter's kicker, the title on the cover) are read by such a program as single letters: the
# words are given with them, as the ActualText of a span.
import weasyprint.draw as wdraw
import weasyprint.draw.text as wtext
_src = inspect.getsource(wtext)
_old = "    # Draw text.\n    stream.show_text(string)\n"
if _old in _src:
    _src = _src.replace(_old, """    if getattr(textbox, 'goes_on', False) and '>' in string:
        space = next((g for g, u in font.to_unicode.items() if u == ' '), None)
        if space is not None:
            string += f'<{space:04x}>'
""" + _old)
    _begin, _end = "    stream.begin_text()\n", "    stream.end_text()\n"
    assert _src.count(_begin) == _src.count(_end) == 1
    _src = _src.replace(_begin, "    spelled = _open_words(stream, textbox)\n" + _begin).replace(_end, _end + "    if spelled: pydyf.Stream.end_marked_content(stream)\n")

    def _open_words(stream, textbox):
        spacing = textbox.style['letter_spacing']
        if getattr(stream, '_tags', None) is None or spacing == 'normal' or spacing < 0.1 * textbox.style['font_size'] or not textbox.text.strip(): return False
        words = textbox.text + (' ' if getattr(textbox, 'goes_on', False) else '')
        pydyf.Stream.begin_marked_content(stream, 'Span', pydyf.Dictionary({'ActualText': pydyf.String(words)})); return True
    wtext.__dict__.update(pydyf=pydyf, _open_words=_open_words)
    exec(compile(_src, wtext.__file__, 'exec'), wtext.__dict__)
    _inline_level = wdraw.draw_inline_level

    def _with_line_ends(stream, page, box, *args, **kwargs):
        if isinstance(box, wboxes.LineBox):
            # the last word of the line, whatever empty boxes a break or a collapsed space leaves after it; the last line of a
            # block too, for the parts of a caption are blocks of one element and would be joined as lines are
            words = [b for b in box.descendants() if isinstance(b, wboxes.TextBox) and b.text]; last = words[-1] if words else None
            for one, two in zip(words, words[1:]):         # a box that holds nothing but a space (before an icon) is not drawn at all
                if not two.text.strip() and one.text[-1] != ' ': one.goes_on = True
            if last is not None and last.text[-1] not in ' -\u2010\u2011\u2013\u2014/': last.goes_on = True
        return _inline_level(stream, page, box, *args, **kwargs)
    wdraw.draw_inline_level = _with_line_ends
    wdraw.draw_text = wtext.draw_text
else:
    print('wp_patch: WeasyPrint source differs from the tested version; line-end patch NOT applied'); PATCH_APPLIED = False

# The tag tree: what a screen reader is told beyond the names of the boxes. Nothing here changes how a page looks.
import pydyf
import weasyprint.pdf.tags as wtags
import weasyprint.pdf.stream as wstream
from weasyprint.layout.absolute import AbsolutePlaceholder
if not hasattr(wtags, '_plain_box_tree'):
    wtags._plain_box_tree = wtags._build_box_tree
    _seen, _open = {}, {'kicker': None, 'h1': None, 'h2': False}

    def _words(box):
        return box.text if hasattr(box, 'text') else ''.join(_words(c) for c in getattr(box, 'children', []))

    def _silent(box):                                          # a picture without alternative text is decoration: an artifact
        return isinstance(box, wboxes.ReplacedBox) and box.element is not None and box.element.get('alt') == ''

    _marked = wstream.Stream.marked

    def _marked_or_not(self, box, tag):
        return self.artifact() if _silent(box) else _marked(self, box, tag)
    wstream.Stream.marked = _marked_or_not

    def _richer_box_tree(box, parent, *args):
        real = box._box if isinstance(box, AbsolutePlaceholder) else box
        name = None if real.element is None else getattr(real, 'element_tag', None)
        if _silent(real) or getattr(real, 'is_leader', False): return
        for el in wtags._plain_box_tree(box, parent, *args):
            _seen[el.reference] = el; kind = el['S']
            if name in ('ul', 'ol') and kind == '/L':          # a list says how it is numbered
                el['A'] = pydyf.Dictionary({'O': '/List', 'ListNumbering': '/Decimal' if name == 'ol' else '/Disc'})
            elif name == 'li::before' and el['K']:             # the number of a step is its label ...
                el['S'] = '/Lbl'
            elif name == 'a::after':                           # a line of dots in the Contents is read as its page number alone
                el['ActualText'] = pydyf.String(' ' + _words(real).split('\u00a0')[-1].strip())
            elif name == 'div' and real.element.get('class') == 'kicker':
                _open['kicker'] = el
            elif kind == '/H1':
                _open.update(h1=el, h2=False)
            elif kind == '/H2':
                _open['h2'] = True
            elif kind == '/H3' and not _open['h2']:            # a chapter without numbered sections goes from its title to its sub-heads
                el['S'] = '/H2'
            if kind == '/LI':                                  # ... and stands beside the text of the step, not in it
                for ref in el['K'][:1]:
                    body = _seen.get(ref)
                    lab = _seen.get(next(iter(body['K']), None)) if body is not None and body['S'] == '/LBody' else None
                    if lab is not None and lab['S'] == '/Lbl':
                        body['K'].remove(lab.reference); el['K'].insert(0, lab.reference); lab['P'] = el.reference
            kick, head = _open['kicker'], _open['h1']
            if kick is not None and head is not None and kick.reference in el['K']:      # "Chapter 7" is part of the title
                el['K'].remove(kick.reference); kick['S'] = '/Span'; kick['P'] = head.reference; head['K'].insert(0, kick.reference); _open['kicker'] = None
            yield el
    wtags._build_box_tree = _richer_box_tree


# Text is painted in the order in which it is read.
# A box with `position: relative` (a heading with its knot, a point of a list with its number) is painted after all the
# plain text of its page, as CSS 2.1 asks, and so a reader who copies a page got its headings at the end. Such a box, if it
# is not moved and has no z-index, covers nothing: it is painted here in its place among the blocks, its number first.
import weasyprint.stacking as wstack
import weasyprint.draw as wdraw

_dispatch_box, _block_level = wstack._dispatch, wdraw.draw_block_level


def _dispatch_in_place(box, page, child_contexts, blocks, floats, blocks_and_cells):
    st = getattr(box, 'style', None)
    if (type(box) is wboxes.BlockBox and st['position'] == 'relative' and st['z_index'] == 'auto' and st['opacity'] == 1 and not st['transform'] and st['overflow'] == 'visible'
            and all(st[k] == 'auto' for k in ('left', 'right', 'top', 'bottom')) and not box.is_floated() and (box.element_tag or '') in ('h2', 'li', 'p', 'div')):
        here = wstack.StackingContext.from_box(box, page)
        marks = [c for c in here.zero_z_contexts if str(c.box.element_tag or '').endswith('::before')]
        here.zero_z_contexts = [c for c in here.zero_z_contexts if c not in marks]; here.negative_z_contexts += marks
        blocks_and_cells[here] = {}
        return None
    return _dispatch_box(box, page, child_contexts, blocks, floats, blocks_and_cells)


def _draw_block_level(page, stream, blocks_and_cells):
    for block, inner in blocks_and_cells.items():
        if isinstance(block, wstack.StackingContext): wdraw.draw_stacking_context(stream, block)
        else: _block_level(page, stream, {block: inner})


wstack._dispatch, wdraw.draw_block_level = _dispatch_in_place, _draw_block_level
