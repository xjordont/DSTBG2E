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
        if node.element_tag != 'div' and margin != 'auto' and margin.value > 0:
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
