"""U-12 / G-19 / U7: the designed 1280x720 thumbnail, market-panel composition.

Composition (review U7, benchmark: feed-scale readability — 4 readable elements at 168 px):
the film's own hook 'THE $20B MISTAKE' with brass rule top-left; the opening hero number
in the upper-left third; the pull-quote 'WHAT $5M-$50M BUILDS' on the right half in brass
Playfair; the Archivist at the centre pointing INTO the quote; no grain and no sweep on
the static image. All text comes from the film script's own opening beats.
"""
from __future__ import annotations

import sys

_PKG = None


def build(tl, out_path: str) -> str:
    global _PKG
    import os
    _PKG = os.environ.get('LEDGER_PKG') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _PKG not in sys.path:
        sys.path.insert(0, _PKG)

    from ledger import render as R
    from ledger_premium.scenes_fix import plan_for_fixed
    from ledger_premium.upgrades import ArchivistPlus
    from ledger.style import Canvas, background, fit_size, font, text_width
    from ledger.scenes import GROUND as SC_GROUND

    run0 = tl.runs[0]
    plan = plan_for_fixed(run0)
    value = plan['hero']['value']
    label = plan['label']

    cv = Canvas(background('neutral', accent='down'))
    L = cv.layer()
    # 1 · hook with the brass rule (kept: it is the film's own thesis)
    hook = 'THE $20B MISTAKE'
    L.text(96, 170, hook, 'display', 700, 88, 'ivory')
    L.rrect(96, 196, 96 + text_width(hook, font('display', 700, 88)) + 8, 206, 5, fill='brass')
    # 2 · the hero number in the upper-left third, label under it
    size, _ = fit_size(value, 'display', 700, 128, 1000, floor=84)
    L.text(96, 360, value, 'display', 700, size, 'down_hi')
    L.text(96, 442, label, 'ui', 600, 48, 'ivory2')
    # 3 · the pull-quote fills the right half (was: empty navy)
    q1, q2 = 'WHAT $5M-$50M', 'BUILDS'
    L.text(1150, 420, q1, 'display', 700, 84, 'brass_hi')
    L.text(1150, 516, q2, 'display', 700, 84, 'brass_hi')
    L.rrect(1150, 544, 1150 + max(text_width(q1, font('display', 700, 84)),
                                  text_width(q2, font('display', 700, 84))) + 6, 553, 5, fill='brass')
    L.text(1150, 620, 'New films every week', 'ui', 700, 40, 'ivory3')
    # 4 · the Archivist between hook and quote, pointing INTO the quote
    ch = ArchivistPlus(700, SC_GROUND, 1.30, 1)
    for _ in range(45):
        ch.step(1 / 30, talking=0.0)
    ch.gesture(0, 'point', (1090.0, 430.0), ch.t, stop=26)
    ch.look_at(1150, 430)
    for _ in range(16):
        ch.step(1 / 30, talking=0.0)
    L.line([(560, SC_GROUND + 2), (900, SC_GROUND + 2)], 'rim', width=3, a=0.25)
    ch.draw(L)
    L.commit()
    img = cv.rgb()                      # U7: grain and sweep stay off the static image
    img.resize((1280, 720)).save(out_path, quality=92)
    return out_path
