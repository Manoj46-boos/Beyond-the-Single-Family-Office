"""ledger_market_p1.cards — S11 / U10: chapter cards stop repeating one layout.

Benchmark: report U10 — eight layouts cycling four grammars (numeral-right /
numeral-ghost-full-bleed / ladder-motif-left / hook-quote), each with a one-line
cold hook from the chapter's own script; the walk-in keeps the repaired rig and
lands one genuine touch. Numeral tints come from the shipped palette only (S13).
"""
from __future__ import annotations

from ledger.style import (background, clamp01, ease_in_out, ease_out_back, ease_out_cubic,
                          fit_size, font, grain_overlay, ramp, text_width)
from ledger.scenes import FPS, GROUND, BOARD_X0, BOARD_X1, KICK_Y, TITLE_Y
from ledger.scenes_a import one_line
from ledger.character import Archivist
from ledger.scenes_b import ChapterCard

HOOKS = {   # one-line cold hooks, typed from the repo's film_script.json chapter content
    'ch1': 'Two numbers decide everything — $2.0B and 29%.',
    'ch2': 'The J.P. Morgan table, engraved — read row one twice.',
    'ch3': '1974: the experiment already ran. The data is in.',
    'ch4': 'A set of functions you buy — not a status you unlock.',
    'ch5': 'Zero fees — and the trapdoor under the hatch.',
    'ch6': 'The 29% meets the data: 8% vs 18% vs 22%.',
    'ch7': 'One principal. Zero checks. Absolute authority.',
    'close': 'Which tier are you operating in — and what did you choose?',
}


def _ladder_glyph(L, x: float, y: float, w: float, h: float, a: float):
    rung = h / 3
    L.line([(x + 4, y), (x + 4, y + h)], 'brass', width=5, a=a)
    L.line([(x + w - 4, y + 5), (x + w - 4, y + h - 2)], 'brass', width=5, a=a)
    for i in range(3):
        yy = y + rung * (i + 1) - 3
        L.line([(x + 4, yy), (x + w - 4, yy)], 'brass_hi', width=6, a=a)


_prev_draw = ChapterCard.draw


def _card_draw_p1(self, cv, t_abs: float):
    card = self.card
    ci = card['index']
    variant = (ci - 2) % 4                     # chapters 2..9 -> v0..v3
    hook = HOOKS.get(['ch1', 'ch2', 'ch3', 'ch4', 'ch5', 'ch6', 'ch7', 'close'][ci - 2], '')
    t = max(0.0, t_abs - self.start)
    u = clamp01(t / self.dur)
    cv.cam_scale = 1.0 + 0.03 * ease_out_cubic(u)
    cv.cam_dx = cv.cam_dy = 0.0
    L = cv.layer()
    k = ramp(t, 0.05, 0.7)
    kch = self.ch.scale
    x0 = max(40.0, self.ch.x - 150 * kch)
    x1 = min(self.ch.x + 130 * kch, 900.0)
    if x0 < x1:
        L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)

    num_tint = {2: 'navy', 3: 'ink_soft', 4: 'navy3', 5: 'navy', 6: 'ink_soft',
                7: 'navy3', 8: 'navy', 9: 'ink_soft'}[ci]

    # ── the four grammars ────────────────────────────────────────────────────
    if variant == 0:                            # numeral-right (the shipped grammar)
        L.text(BOARD_X1, 300, f"{ci:02d}", 'ui', 800, 220, num_tint, anchor='rs', a=k)
        L.text(660, 400, f"CHAPTER {ci} OF 9", 'ui', 800, 44, 'brass_hi', a=k)
        size, lines = fit_size(card['title'], 'display', 700, 108, BOARD_X1 - 660, floor=84)
        k2 = ramp(t, 0.35, 0.7)
        for j, ln in enumerate(lines[:2]):
            L.text(660, 490 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
        ry = 490 + len(lines[:2]) * (size + 14) - 34
        gy = ry - 40
        tap = (664, gy + 40)
    elif variant == 1:                          # numeral-ghost-full-bleed
        L.text(1080, 430, f"{ci:02d}", 'display', 700, 330, num_tint, anchor='mm', a=0.22 * k, claim=False)
        L.text(660, 380, f"CHAPTER {ci} OF 9", 'ui', 800, 44, 'brass_hi', a=k)
        size, lines = fit_size(card['title'], 'display', 700, 100, 1010 - 660, floor=80)
        k2 = ramp(t, 0.35, 0.7)
        for j, ln in enumerate(lines[:2]):
            L.text(660, 470 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
        ry = 470 + len(lines[:2]) * (size + 14) - 30
        L.rrect(660, ry, 660 + 260 * ease_out_cubic(clamp01((t - 0.9) / 0.6)), ry + 8, 4, fill='brass', a=k2)
        gy = ry + 46
        tap = (664, ry + 30)
    elif variant == 2:                          # ladder-motif-left
        gw = 96 * ease_out_back(clamp01((t - 0.5) / 0.5), 0.8)
        gy = 300
        if gw > 4:
            _ladder_glyph(L, 560, gy, gw, 300, k)
        L.text(700, 360, f"CHAPTER {ci} OF 9", 'ui', 800, 44, 'brass_hi', a=k)
        size, lines = fit_size(card['title'], 'display', 700, 96, BOARD_X1 - 700, floor=80)
        k2 = ramp(t, 0.35, 0.7)
        for j, ln in enumerate(lines[:2]):
            L.text(700, 450 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
        ry = 450 + len(lines[:2]) * (size + 14) - 30
        L.text(BOARD_X1, 300, f"{ci:02d}", 'ui', 800, 150, num_tint, anchor='rs', a=0.8 * k)
        tap = (600, gy + 300)
    else:                                       # hook-quote
        L.text(BOARD_X1, 300, f"{ci:02d}", 'ui', 800, 180, num_tint, anchor='rs', a=0.85 * k)
        k2 = ramp(t, 0.30, 0.7)
        L.text(660, 330, '\u201c', 'display', 700, 96, 'brass', a=k2)
        hs, _hl = one_line(hook or card['title'], 'display', 600, 56, BOARD_X1 - 760, floor=40)
        L.text(724, 372, hook or card['title'], 'display', 600, hs, 'brass_hi', a=k2,
               max_w=BOARD_X1 - 760, claim=False)
        size, lines = fit_size(card['title'], 'display', 700, 92, BOARD_X1 - 660, floor=78)
        for j, ln in enumerate(lines[:2]):
            L.text(660, 520 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
        ry = 520 + len(lines[:2]) * (size + 14) - 30
        L.rrect(660, ry, 660 + 260 * ease_out_cubic(clamp01((t - 0.9) / 0.6)), ry + 8, 4, fill='brass', a=k2)
        gy = ry - 40
        tap = (664, ry + 30)

    # the ladder glyph between title and strap (variants 0 and 2 tap it)
    if variant in (0, 2):
        gw = 104 * ease_out_back(clamp01((t - 0.55) / 0.5), 0.8)
        gy2 = gy if variant == 2 else ry - 40
        if variant == 2:
            pass
        else:
            if gw > 4:
                _ladder_glyph(L, 660, gy2, gw, 44, k2 if variant != 0 else k)
            tap = (664, gy2 + 40)

    # walk-in + one genuine touch (the repaired rig: clamped hands, tie, stride)
    n = int(round(t * FPS))
    if getattr(self, '_n', -1) != n:
        for i in range(max(0, getattr(self, '_n', -1) + 1), n + 1):
            ti = i / FPS
            self.ch.step(1 / FPS, talking=0.0)
            if not self.g and ti >= 0.5:
                self.g = True
                self.ch.gesture(0, 'point', tap, self.ch.t, stop=43)
                self.events.append((self.start + 0.5 + 0.42, 'touch'))
        self._n = n
    self.ch.look_at(900, 520)
    self.ch.draw(L, claim_key='presenter')

    strap = getattr(self, 'strap', None)
    if strap:
        ks = ramp(t, 0.5, 0.6)
        if ks > 0:
            s1, _ = one_line(strap, 'ui', 700, 44, BOARD_X1 - 694, floor=30)
            L.rrect(660, 736, 676, 792, 3, fill='brass', a=ks)
            L.text(694, 778, strap, 'ui', 700, s1, 'muted', a=ks, max_w=BOARD_X1 - 694)
    L.commit()
    cv.frame.alpha_composite(self.grain)


def install():
    ChapterCard.draw = _card_draw_p1
    print('ledger_market_p1.cards applied (S11/U10: 4 chapter-card grammars + cold hooks)')

install()
