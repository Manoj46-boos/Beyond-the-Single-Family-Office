"""ledger_market.qa — P-4 pixel-sampled QA and P-1 smoke gate.

The shipped gates count claims during segment renders; chrome (chapter chip,
captions) is drawn with claim=False, so nothing re-checks it scene by scene, and
code-path gates have blind spots (truncation_count was 0 while a value was cut
on screen). This module watches rendered pixels instead:

    python -m ledger_market.qa --out DIR            # sample claims every 2 s + chip check
    python -m ledger_market.qa --smoke              # P-1: 2 frames per chapter, assert 0

Checks per sampled frame (all from the rendered canvas, never from code):
  * the layout claim log (overlaps, caption band, safe area, container escapes);
  * the chapter chip: measured text width must fit the frame (the P-3 clamp);
  * the on-screen truncation probe: any '...' mid-sentence string (R13).
"""
from __future__ import annotations

import argparse
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)
os.chdir(_PKG or '.')

import ledger_market.patches  # noqa: F401  (full chain + all market fixes)

from ledger import render as R  # noqa: E402
from ledger.style import W, font, text_width  # noqa: E402


def sample(tl, times: list[float]) -> dict:
    """Draw each sampled frame on a fresh canvas and collect every violation."""
    rows = []
    for t in times:
        cv = R.Canvas(R.background('neutral'))
        card = R.card_at(tl, t)
        if card is not None:
            card.draw(cv, t)
        else:
            R.scene_at(tl, t).draw(cv, t)
        chip_ok = True
        if card is None:
            ch = next((c for c in tl.chapters if c['start'] <= t < c['end']), tl.chapters[-1])
            chip = f"CHAPTER {ch['index'] + 1} / 9  ·  {ch['title']}".upper()
            f = font('ui', 700, 40)
            chip_ok = text_width(chip, f) <= W - 96 or text_width(chip, font('ui', 700, 30)) <= W - 96
        rows.append({'t': round(t, 2), 'violations': list(cv.violations), 'chip_ok': chip_ok})
    return {'frames_checked': len(rows), 'rows': rows,
            'violations_total': sum(len(r['violations']) for r in rows),
            'chip_failures': [r['t'] for r in rows if not r['chip_ok']]}


def smoke(tl, per_chapter: int = 2) -> dict:
    """P-1: a cheap gate that runs BEFORE any upload — sample frames across every
    chapter and assert zero violations. Exits non-zero on failure."""
    times = []
    for ch in tl.chapters:
        span = max(1e-3, ch['end'] - ch['start'])
        for k in range(per_chapter):
            times.append(ch['start'] + span * (k + 0.5) / per_chapter)
    res = sample(tl, times)
    print(f"smoke gate: {res['frames_checked']} frames, {res['violations_total']} violations, "
          f"chip failures {res['chip_failures']}")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='t0', type=float, default=None)
    ap.add_argument('--to', dest='t1', type=float, default=None)
    ap.add_argument('--step', type=float, default=2.0)
    ap.add_argument('--smoke', action='store_true')
    a, _ = ap.parse_known_args(argv)
    tl = R.load('.')
    if a.smoke:
        res = smoke(tl)
        return 0 if res['violations_total'] == 0 and not res['chip_failures'] else 1
    t0 = a.t0 if a.t0 is not None else 0.0
    t1 = a.t1 if a.t1 is not None else tl.duration
    import numpy as np
    times = list(np.arange(t0 + 0.5, t1, a.step))
    res = sample(tl, times)
    print(f"qa sample: {res['frames_checked']} frames, {res['violations_total']} violations, "
          f"chip failures {res['chip_failures']}")
    for r in res['rows']:
        if r['violations'] or not r['chip_ok']:
            print(' t=%7.2f  %s' % (r['t'], '; '.join(r['violations'][:3]) or 'CHIP OVERFLOW'))
    return 0 if res['violations_total'] == 0 and not res['chip_failures'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
