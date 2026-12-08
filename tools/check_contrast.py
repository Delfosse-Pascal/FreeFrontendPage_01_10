"""WCAG contrast check of the colour tokens in assets/style.css (light + dark). Exit 1 on failure.

Run: python -I site/tools/check_contrast.py
"""
import re, sys
from pathlib import Path

CSS = (Path(__file__).resolve().parent.parent / 'assets' / 'style.css').read_text(encoding='utf-8')
PAIRS = [  # (text, background, minimum ratio)
    ('text', 'bg', 4.5), ('text', 'surface', 4.5), ('text', 'surface-2', 4.5),
    ('muted', 'bg', 4.5), ('muted', 'surface', 4.5), ('muted', 'surface-2', 4.5),
    ('accent', 'bg', 4.5), ('accent', 'surface', 4.5), ('on-accent', 'accent', 4.5),
    ('code-text', 'code-bg', 4.5), ('warn-text', 'warn-bg', 4.5), ('info-text', 'info-bg', 4.5),
    ('lvl-beginner', 'surface', 3), ('lvl-intermediate', 'surface', 3), ('lvl-advanced', 'surface', 3),
]

def tokens(block):
    return dict(re.findall(r'--([\w-]+):\s*(#[0-9a-fA-F]{6})', block))

def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

light = tokens(re.search(r':root \{(.*?)\n\}', CSS, re.S).group(1))
dark = {**light, **tokens(re.search(r':root\[data-theme="dark"\] \{(.*?)\n\}', CSS, re.S).group(1))}
assert abs(ratio('#ffffff', '#000000') - 21) < 0.01  # self-check of the formula
bad = 0
for name, t in (('clair', light), ('sombre', dark)):
    for fg, bg, need in PAIRS:
        r = ratio(t[fg], t[bg])
        ok = r >= need
        bad += not ok
        print(f'{name:6} {fg:>16} sur {bg:<10} {t[fg]} / {t[bg]}  {r:5.2f}:1  {"OK" if ok else "ECHEC"} (min {need})')
sys.exit(1 if bad else 0)
