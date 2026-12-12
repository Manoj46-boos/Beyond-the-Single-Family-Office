"""U-12 / G-19: a designed 1280x720 thumbnail instead of a random film frame.

Composition (from the report's spec): the opening hero number large, the Archivist in
the grab pose at its edge, a 3-word display overlay with the brass underline.  All text
comes from the film script's own opening beat - nothing invented.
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
    from ledger_premium.upgrades import ArchivistPlus, apply_grain, light_sweep
    from ledger.style import Canvas, background, fit_size, font, text_width
    from ledger.scenes import GROUND as SC_GROUND

    run0 = tl.runs[0]
    plan = plan_for_fixed(run0)
    value = plan['hero']['value']
    label = plan['label']

    cv = Canvas(background('neutral'))
    L = cv.layer()
    # the hero number, big, with the grab point at its left edge
    size, _ = fit_size(value, 'display', 700, 200, 1210, floor=96)
    L.text(680, 470, value, 'display', 700, size, 'down_hi')
    L.text(680, 560, label, 'ui', 600, 54, 'ivory')
    # the overlay: the film's own hook as the title, Playfair with the brass rule
    hook = (label.split('·')[0].strip().upper() if label else 'GONE IN 48 HOURS')
    L.text(110, 190, hook or 'GONE IN 48 HOURS', 'display', 700, 96, 'ivory')
    L.rrect(110, 216, 110 + text_width(hook, font('display', 700, 96)) + 8, 226, 5, fill='brass')
    L.text(110, 640, 'A private-wealth film', 'ui', 700, 44, 'brass_hi')
    # the Archivist, larger than in the film, gripping the number's edge
    ch = ArchivistPlus(300, SC_GROUND, 1.62, 1)
    for _ in range(45):
        ch.step(1 / 30, talking=0.0)
    ch.gesture(0, 'hold', (652.0, 420.0), ch.t, stop=26)
    ch.look_at(760, 400)
    for _ in range(16):
        ch.step(1 / 30, talking=0.0)
    L.line([(140, SC_GROUND + 2), (475, SC_GROUND + 2)], 'rim', width=3, a=0.25)
    ch.draw(L)
    L.commit()
    img = cv.rgb()
    from ledger_premium.upgrades import apply_grain as ag, light_sweep
    img = ag(light_sweep(img, 4.0), 7)
    img.resize((1280, 720)).save(out_path, quality=92)
    return out_path
