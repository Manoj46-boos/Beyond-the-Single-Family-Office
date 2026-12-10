"""Premium render v2: repo timeline + ledger_premium layer + retention/fix layer.

    python -m ledger_upgrade.render_up2 [--from S] [--to S] [--workers N] --out DIR --name FILE

Same CLI and outputs as ledger_premium.render_up (mp4, srt, thumbnail, report),
so the Kaggle notebook needs one line changed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

# 1) the repo's premium layer first (its scene patches must be in place)
import ledger.render as R                      # noqa: E402
import ledger_premium.render_up as RU          # noqa: E402

# 2) our three patch layers, in order (fixes first, retention on top, production last)
from . import fixes                             # noqa: E402
from . import retention                         # noqa: E402
from .retention import post_load_hook           # noqa: E402

# 3) camera v2: wider eligibility, slightly stronger punch, idle drift
import math                                     # noqa: E402

from ledger.style import clamp01, ease_in_out   # noqa: E402

_CAM_EXCLUDE = RU.CAM_EMPHASIS_EXCLUDE


def _build_emphasis_v2(tl) -> dict:
    out: dict = {}
    for i, run in enumerate(tl.runs):
        if run.kind in _CAM_EXCLUDE:
            continue
        sc = RU.R._G['scenes'].get(i)
        wins = []
        last_end = -9.0
        for e in getattr(sc, 'els', []):
            x0, y0, x1, y1 = e['rect']
            w, h = x1 - x0, y1 - y0
            if w > 1300 or h > 620 or h < 36:
                continue
            dur = min(4.2, max(2.4, run.dur / max(1, len(sc.els)) - 0.8))
            t0 = e['t'] - 0.25
            if t0 < last_end + 0.8:
                continue
            s = 1.10 if w < 800 else 1.07
            wins.append((t0, min(t0 + dur, run.dur - 1.0), (x0 + x1) / 2, (y0 + y1) / 2, s))
            last_end = wins[-1][1]
        out[i] = wins
    return out


def _cam_for_v2(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    run = tl.runs[i]
    t = t_abs - run.start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.5)
            v = clamp01((t1 - t) / 0.6)
            k = ease_in_out(min(u, v))
            best = (1.0 + (s - 1.0) * k, cx, cy)
            break
    if best is None:
        # idle drift: the frame is never mathematically frozen
        k = 0.006 * math.sin(t_abs * 2 * math.pi / 21.0)
        return (1.0 + k, 0.0, 0.0)
    s, cx, _cy = best
    dx = 960 - cx * s
    dy = 0.0
    m = 40.0
    dx = max(770 * s - 920 + m, min(dx, 864 - 824 * s - m))
    return (s, dx, dy)


RU._build_emphasis = _build_emphasis_v2
RU._cam_for = _cam_for_v2

# 4) wrap load so the hook patch applies wherever load() runs (main or workers)
_orig_load = RU.load


def _load2(pkg: str):
    tl = _orig_load(pkg)
    post_load_hook(tl)
    return tl


RU.load = _load2

# 5) chapter-card re-hook straps (R-10): label each card with the next chapter
_orig_card_at = R.card_at


def _card_at2(tl, t: float):
    card = _orig_card_at(tl, t)
    if card is not None and not getattr(card, 'strap_set', False):
        card.strap_set = True
        nxt = next((c for c in tl.chapters if c['index'] == card.card['index']), None)
        card.strap = f"COMING UP · {nxt['title'].upper()}" if nxt else None
    return card


R.card_at = _card_at2


# 6) the production layer LAST - it wins every patch above
from . import production                        # noqa: E402  (Part 2 fixes + Part 3 upgrades)


def main(argv=None) -> int:
    code = RU.main(argv)
    if fixes.TRUNCATIONS:
        uniq = sorted(set(fixes.TRUNCATIONS))
        print('texts that still do not fit at the floor size:', len(uniq))
        for t in uniq[:20]:
            print('  -', t)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
