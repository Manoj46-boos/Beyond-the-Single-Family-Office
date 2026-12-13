"""ledger_market_p1.captions_keyline — S14: the caption pill gets its brass keyline.

Benchmark: report U8/S14 — port textfx.ts drawCaptions' navy pill WITH the gold
keyline. The shipped chain already draws the navy pill (boost F16); the missing
piece is the 3 px brass outline, drawn here on the exact recomputed pill rect.
"""
from __future__ import annotations

from bisect import bisect_right

from PIL import ImageDraw

import ledger.style as S
from ledger import render as R
import ledger_premium.render_up as RU

_prev_caption = RU._caption

_BRASS = (201, 162, 39)


def _pill_rect(t: float):
    """Recompute the caption pill rect exactly like the shipped _caption_boost."""
    cues, starts = R._G['cues'], R._G['cue_starts']
    k = bisect_right(starts, t) - 1
    if k < 0 or t >= cues[k][1] + 0.05:
        return None
    text = cues[k][2]
    size, lines = 48, S.wrap(text, S.font('ui', 600, 48), R.CAP_W)
    if len(lines) > 2:
        size, lines = 44, S.wrap(text, S.font('ui', 600, 44), R.CAP_W)
    if len(lines) > 2:
        l40 = S.wrap(text, S.font('ui', 600, 40), R.CAP_W)
        if len(l40) <= 2:
            size, lines = 40, l40
    f = S.font('ui', 600, size)
    lead = size * 1.2
    y0 = R.CAP_Y - (len(lines) - 1) * lead / 2
    bl_w = 0.0
    from ledger.style import W as _W
    for ln in lines[:3]:
        wln = sum(S.text_width(p, f) for p in ln.split()) + S.text_width(' ', f) * max(0, len(ln.split()) - 1)
        bl_w = max(bl_w, wln)
    from ledger.style import W as _W2
    pad_x, pad_y = 46, 26
    px0 = (_W2 - bl_w) / 2 - pad_x
    px1 = (_W2 + bl_w) / 2 + pad_x
    py0 = max(y0 - size * 0.98 - pad_y, 842.0)
    py1 = y0 + (len(lines[:3]) - 1) * lead + size * 0.34 + pad_y
    return px0, py0, px1, py1


def _caption_p1(img, t: float):
    _prev_caption(img, t)
    rect = _pill_rect(t)
    if rect is None:
        return
    d = ImageDraw.Draw(img, 'RGBA')
    d.rounded_rectangle(list(rect), radius=16, outline=(*_BRASS, 200), width=3)


def install():
    RU._caption = _caption_p1
    print('ledger_market_p1.captions_keyline applied (S14: brass keyline on the caption pill)')

install()
