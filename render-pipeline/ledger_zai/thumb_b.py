"""ledger_zai.thumb_b — R-16: thumbnail variant B for the A/B pair.

Same data discipline as ledger_upgrade.thumbnail: every word and number comes from
the film's own script (open-1 stats, close-0 title question).  Variant A (the
existing designed thumbnail) leads with the $20B ruin; variant B leads with the
title question and the two numbers that frame it — built to A/B the click-through
before committing.  Free libs only; deterministic.
"""
from __future__ import annotations

import os
import sys


def build_b(tl, out_path: str) -> str:
    pkg = os.environ.get('LEDGER_PKG') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if pkg not in sys.path:
        sys.path.insert(0, pkg)
    from ledger import render as R
    from ledger.scenes import GROUND as SC_GROUND
    from ledger_premium.scenes_fix import plan_for_fixed
    from ledger_premium.upgrades import ArchivistPlus, apply_grain, light_sweep
    from ledger.style import Canvas, background, fit_size, font, text_width

    open1 = next(r for r in tl.runs if r.beats[0]['id'] == 'open-1')
    plan = plan_for_fixed(open1)
    stats = plan.get('stats') or []
    big_a = stats[0]['big'] if stats else '$2.0B'
    lab_a = stats[0]['label'] if stats else 'average NA family office'
    big_b = stats[1]['big'] if len(stats) > 1 else '29%'
    lab_b = stats[1]['label'] if len(stats) > 1 else 'private markets'

    cv = Canvas(background('neutral'))
    L = cv.layer()
    # the title question, large, with the brass rule (close-0's own wording)
    q = 'WHAT IS ENOUGH?'
    size, _ = fit_size(q, 'display', 700, 132, 1210, floor=96)
    L.text(110, 240, q, 'display', 700, size, 'ivory')
    wq = text_width(q, font('display', 700, size))
    L.rrect(110, 268, 110 + wq + 8, 278, 5, fill='brass')
    L.text(110, 352, 'for a family office?', 'ui', 700, 54, 'brass_hi')
    # the two framing numbers as chips (open-1 props, verbatim)
    for i, (big, lab) in enumerate(((big_a, lab_a), (big_b, lab_b))):
        x0 = 110 + i * 560
        L.rrect(x0, 430, x0 + 520, 620, 18, fill='ivory')
        L.rrect(x0, 430, x0 + 8, 620, 4, fill='brass' if i else 'up')
        s1, _ = fit_size(big, 'display', 700, 84, 440, floor=56)
        L.text(x0 + 44, 510, big, 'display', 700, s1, 'ink2')
        L.text(x0 + 44, 560, lab, 'ui', 600, 30, 'ink_soft', max_w=440)
    L.text(110, 700, 'the question this film answers', 'ui', 700, 40, 'brass_hi')
    # the Archivist in the free right zone, pointing at the framing numbers
    ch = ArchivistPlus(1420, SC_GROUND, 1.3, -1)
    for _ in range(45):
        ch.step(1 / 30, talking=0.0)
    ch.gesture(0, 'point', (1200.0, 500.0), ch.t, stop=26)
    ch.hands[0].mode = 'touch'                             # solid pointing finger; no dashed rod
    ch.look_at(1180, 480)
    for _ in range(16):
        ch.step(1 / 30, talking=0.0)
    L.line([(1300, SC_GROUND + 2), (1560, SC_GROUND + 2)], 'rim', width=3, a=0.25)
    ch.draw(L)
    L.commit()
    img = cv.rgb()
    img = apply_grain(light_sweep(img, 4.0), 7)
    img.resize((1280, 720)).save(out_path, quality=92)
    return out_path
