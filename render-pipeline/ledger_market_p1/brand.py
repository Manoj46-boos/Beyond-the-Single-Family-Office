"""ledger_market_p1.brand — S15 (brand system) + S8 (ghost previews) + S13 (chapter accent).

Benchmark: report U9 — the notary seal returns as a 72 px watermark (alpha 0.16,
top-left next to the chapter chrome) and is stamped large on chapter cards and the
end screen; per-chapter accents stay inside the shipped palette so the visual
identity holds (S13). S8: the dim ghost-preview system is removed entirely — at
feed scale it read as artifacts; anticipation is carried by the reveal pop and the
presenter's gesture instead (benchmark: legibility floor at 320 px).
"""
from __future__ import annotations

import math

from PIL import ImageDraw

import ledger.style as S
from ledger import render as R
from ledger.scenes import Scene
import ledger_premium.render_up as RU
import ledger_x.patches as X1

# ── S8: ghost previews off ───────────────────────────────────────────────────────
def _no_ghosts(self, cv, L, t: float):
    return


# ── S15: the notary seal (pure PIL, applied to the finished frame) ───────────────
_BRASS = (201, 162, 39)


def _seal(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, a: float):
    col = (*_BRASS, int(255 * a))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=3)
    d.ellipse([cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62], outline=col, width=2)
    for j in range(8):                                   # notary ticks
        ang = j * math.pi / 4
        x0, y0 = cx + math.cos(ang) * r * 0.80, cy + math.sin(ang) * r * 0.80
        x1, y1 = cx + math.cos(ang) * r * 0.95, cy + math.sin(ang) * r * 0.95
        d.line([x0, y0, x1, y1], fill=col, width=2)
    # the four-tier ladder mark at the centre
    lw, step = r * 0.44, r * 0.16
    top = cy - step * 1.5
    for i in range(4):
        y = top + step * i
        w = lw * (0.55 + 0.15 * i)
        d.line([cx - w / 2, y, cx + w / 2, y], fill=col, width=2)


def _stamp_seal(img, big: bool):
    d = ImageDraw.Draw(img, 'RGBA')
    if big:
        _seal(d, 1660, 900, 66, 0.45)
    else:
        _seal(d, 118, 66, 26, 0.16)


# ── S15/S13 wrappers ─────────────────────────────────────────────────────────────
_prev_frame_up = RU.frame_up


def _frame_up_p1(tl, t: float, chrome: bool = True):
    img = _prev_frame_up(tl, t, chrome)
    if not chrome:
        return img
    card = R.card_at(tl, t)
    if card is not None:
        _stamp_seal(img, big=True)
        return img
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
    if tl.runs[i].kind == 'endScreen':
        _stamp_seal(img, big=True)
        return img
    _stamp_seal(img, big=False)
    return img


# ── S13: per-chapter accent (kicker + contact ripple), palette-only ──────────────
ACCENT = {   # chapter id -> palette accent for the kicker and the contact ripple
    'open': 'down_hi', 'ch1': 'brass_hi', 'ch2': 'down_hi', 'ch3': 'up_hi',
    'ch4': 'brass_hi', 'ch5': 'down_hi', 'ch6': 'up_hi', 'ch7': 'brass_hi', 'close': 'up_hi',
}
NUMERAL = {  # chapter-card numeral tints, cycling in-family
    2: 'navy', 3: 'ink_soft', 4: 'navy3', 5: 'navy', 6: 'ink_soft', 7: 'navy3', 8: 'navy', 9: 'ink_soft',
}


def chapter_of(self) -> str:
    ch = getattr(getattr(self, 'run', None), 'chapter', None)
    return ch['id'] if ch else 'ch1'


def accent_of(self) -> str:
    return ACCENT.get(chapter_of(self), 'brass_hi')


_prev_header = Scene.header


def _header_p1(self, cv, L, t, title, kicker, y=None, size=64, x=None, max_w=None, lines_max=1, **kw):
    """Re-draws the kicker over the shipped one in the chapter accent (same box, no reflow)."""
    from ledger.scenes import KICK_Y, BOARD_X0, BOARD_X1, TITLE_Y
    _prev_header(self, cv, L, t, title, kicker, y=TITLE_Y if y is None else y,
                 size=size, x=BOARD_X0 if x is None else x,
                 max_w=max_w, lines_max=lines_max, **kw)
    if not kicker:
        return
    try:
        acc = accent_of(self)
        if acc == 'brass_hi':
            return                                  # shipped look: no redraw needed
        from ledger.style import font as _font, text_width as _tw, ramp as _ramp
        xx = BOARD_X0 if x is None else x
        mw = max_w or (BOARD_X1 - xx)
        k = _ramp(t, 0.0, 0.6)
        f = _font('ui', 700, 40)
        ks = kicker.upper()
        while _tw(ks, f) > mw - 360 and f.size > S.LABEL_FLOOR:
            f = _font('ui', 700, f.size - 2)
        L.text(xx, KICK_Y + (1 - k) * 14, ks, 'ui', 700, f.size, acc, a=k, max_w=mw - 360, claim=False)
    except Exception:
        pass


_prev_ripple = Scene.ripple


def _ripple_p1(self, L, e, t, color='brass_hi'):
    if e.get('mode') != 'touch' or 'tip' not in e:
        return
    u = (t - e['t']) / 0.5
    if 0 <= u <= 1:
        acc = accent_of(self)
        L.circle(e['tip'][0], e['tip'][1], 10 + 46 * S.ease_out_cubic(u), outline=acc, width=5, a=1 - u)


# ── S9: the myth origin citation draws in the source slot, never squeezed inside the card
from ledger.scenes import SOURCE_Y, BOARD_X0, BOARD_X1
from ledger.style import ramp as _ramp


def _install_myth_origin():
    from ledger.scenes_b import MythScene
    _prev = MythScene.draw_content

    def _myth_origin_p1(self, cv, L, t):
        p = self.plan
        origin = p.get('origin')
        if origin:
            p['origin'] = ''
        try:
            _prev(self, cv, L, t)
        finally:
            if origin:
                p['origin'] = origin
        a = _ramp(t, 1.8, 0.6)
        if origin and a > 0:
            L.text(BOARD_X0, SOURCE_Y, 'SOURCE  ' + origin, 'ui', 600, 40, 'ink_faint',
                   a=a, max_w=BOARD_X1 - BOARD_X0, claim=False)
    MythScene.draw_content = _myth_origin_p1


def install():
    _install_myth_origin()
    X1._ghosts_x = _no_ghosts
    RU.frame_up = _frame_up_p1
    Scene.header = _header_p1
    Scene.ripple = _ripple_p1
    print('ledger_market_p1.brand applied (S15 seal watermark + stamps, S8 ghosts removed, '
          'S13 per-chapter accent)')

install()
