#!/usr/bin/env python3
"""Word budget per manuscript file, against work/phase12/REWRITE_BRIEF.md.
A file more than 15% over its budget is reported and the script exits 1.
Usage: python3 tools/word_budget.py"""
import pathlib, re, sys, glob
ROOT = pathlib.Path(__file__).resolve().parent.parent
BUDGET = {'00': 260, '01': 260, '02': 1460, '03': 915, '04': 1110, '05': 1050, '06': 2005, '07': 1930, '08': 1235,
          '09': 1640, '10': 1040, '11': 815, '12': 910, '13': 575, '14': 230, '15': 1345, '16': 895, '17': 3625,
          '18': 1290, '19': 2100, '20': 535, '23': 1615, 'glossary': 2065}
def words(p): return len(re.sub(r'\{\{[^}]*\}\}', '', p.read_text(encoding='utf-8')).split())
total = over = 0
for f in sorted(glob.glob(str(ROOT / '10_manuscript_chapter_*.md'))) + [str(ROOT / '12_glossary.md')]:
    p = pathlib.Path(f); m = re.match(r'10_manuscript_chapter_(\d\d)_', p.name)
    key = m.group(1) if m else 'glossary'; n = words(p); b = BUDGET[key]; total += n
    flag = ''
    if n > b * 1.15: flag = '  OVER'; over += 1
    print(f'{p.name:55s} {n:6d} / {b:5d}{flag}')
print(f'total {total} / {sum(BUDGET.values())}')
sys.exit(1 if over else 0)
