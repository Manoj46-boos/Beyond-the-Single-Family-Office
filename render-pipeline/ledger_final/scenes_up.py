"""ledger_final.scenes_up — scene/camera/compositor level fixes and upgrades.

Review Part 2: F-C4 (header band + camera guard), F-M1 (bessemer pacing),
F-M3 (card pop without grey mush), F-M5 (end card motion), F-L4 (ring rails).
Review Part 3: U-04 (viseme mouth clock), U-05 (density: exhibit strip, versus
content height, chapter cards), U-06 (sentence-anchored camera, mid-chapter
UP NEXT chip, animated end card), U-07 (caption pill), U-09 (per-chapter light).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from ledger.character import TAP_HIT
from ledger.scenes import Scene, FPS, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, GROUND, KICK_Y
from ledger.scenes_a import fit_size, one_line, VersusScene
from ledger.scenes_b import EndScene, PresenterScene, RingScene
from ledger.style import (PAL, W, H, clamp01, ease_in_out, ease_out_cubic, font, mix, pulse, ramp, text_width, wrap,
                          background)
from ledger_upgrade import fixes as FX
from ledger.scenes import pop_k as _pop_k
from ledger_premium import render_up as RU
from ledger import render as R
import ledger.adapter as AD
import ledger_upgrade.production as PR
import ledger_director_v2.patches as V2P

# ── U-04: viseme mouth clock (replaces the exponential-decay metronome) ───────
_OPEN_VOWELS = ('a', 'e', 'o')


def _step_presenter_final(self, t: float):
    ch = self.ch
    vis = 0.0
    for (w0, wd, w) in self.run.words:
        if w0 - 0.03 <= t <= w0 + min(wd, 0.42):
            u = clamp01((t - w0) / max(wd, 0.05))
            amp = 1.0 if any(c in w.lower() for c in _OPEN_VOWELS) else 0.55
            vis = (0.18 + 0.72 * math.sin(math.pi * min(1.0, u * 1.25))) * amp
            break
    ch._vis = vis
    ch.step(1 / FPS, talking=max(0.30 * vis, 0.0))
    if t - self.last_gesture > 2.8:
        for h in (0, 1):
            if ch.hands[h].gesture_to is not None:
                ch.release(h)


Scene.step_presenter = _step_presenter_final

# ── F-C4: header — 2-line kicker band raised so the title keeps a clear gap ───
def _header_final(self, cv, L, t: float, title: str | None, kicker: str | None, y: float = 178.0,
                  size: int = 64, x: float = BOARD_X0, max_w: float | None = None, lines_max: int = 1):
    max_w = max_w or (BOARD_X1 - x)
    k = ramp(t, 0.0, 0.6)
    if kicker:
        cap = max(300.0, max_w - 360.0)
        ks = kicker.upper()
        fsize, kls = V2P._fit_kicker(ks, cap)
        if len(kls) == 1:
            L.text(x, 114.0 + (1 - k) * 14, kls[0], 'ui', 700, fsize, 'brass_hi', a=k, key='kicker')
        else:
            for j, ln in enumerate(kls[:2]):
                L.text(x, 84.0 + j * 34 + (1 - k) * 14, ln, 'ui', 700, 34, 'brass_hi', a=k, key=f'kicker{j}')
    if title:
        size, lines = fit_size(title, 'display', 700, size, max_w, floor=48)
        lines = lines[:lines_max]
        for i, ln in enumerate(lines):
            L.text(x, 178.0 + i * (size + 16) + (1 - k) * 18, ln, 'display', 700, size, 'ivory', a=k,
                   key=f'title{i}')
    self._has_kicker = bool(kicker)


Scene.header = _header_final

# ── F-M3/U-07: card pop — fill lands fast (scale+color), text keeps its ramp ──
def _card_final(self, cv, L, e: dict, t: float, fill='ivory', radius=18, outline=None, accent=None,
                a_mul: float = 1.0) -> float:
    t_ref = e.get('pop_t', e['t'])
    a = ramp(t, t_ref - 0.2, 0.45) * a_mul
    x0, y0, x1, y1 = e['rect']
    if a > 0:
        k = _pop_k(t, t_ref)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = (x1 - x0) * k, (y1 - y0) * k
        r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        dim = clamp01(1.0 - a_mul)                       # focus dim passed by the caller
        fill_a = 1.0 if a > 0.3 else a / 0.3             # fill lands by 30% of the reveal
        fill_col = mix(fill, 'wall', 0.45 * dim)         # dimmed rows stay opaque but muted
        L.rrect(r[0] + 6, r[1] + 12, r[2] + 6, r[3] + 12, radius, fill='paper_shadow', a=0.22 * a)
        L.rrect(*r, radius, fill=fill_col, outline=outline, width=3, a=fill_a)
        if accent:
            L.rrect(r[0], r[1] + 12, r[0] + 8, r[3] - 12, 4, fill=accent, a=fill_a)
    if cv is not None:
        cv.claim(e['key'], e['rect'])
    self.ripple(L, e, t)
    return a


Scene.card = _card_final

# ── B-04: balance pan chips fit their claims (measured: 0 violations) ─────────
from ledger.style import text_width as _tw  # noqa: E402
from ledger.style import wrap as _wrap  # noqa: E402
from ledger.scenes import tone_col  # noqa: E402


def _balance_final(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    k = ramp(t, 0.3, 0.9)
    ang = self.ang(t)
    lx, ly = self.pan(-1, ang)
    rx, ry = self.pan(1, ang)
    L.line([(self.px, self.py + 30), (self.px, 500)], 'ivory3', width=16, a=k)
    L.poly([(self.px - 60, 510), (self.px + 60, 510), (self.px, 462)], fill='ivory3', a=k)
    L.line([(lx, ly), (rx, ry)], 'ivory', width=14, a=k)
    L.circle(self.px, self.py, 22, fill='brass', a=k)
    for (ex, ey), side, e in (((lx, ly), 'left', self.els[0]), ((rx, ry), 'right', self.els[1])):
        a = ramp(t, e['t'], 0.5)
        if a <= 0:
            continue
        L.line([(ex - 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
        L.line([(ex + 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
        plate_y1 = ey + 150
        L.rrect(ex - 110, ey + 120, ex + 110, plate_y1, 14, fill=tone_col(p[side].get('tone'), 'fill'), a=k)
        d = p[side]
        cv.claim(e['key'], (ex - 110, plate_y1 + 6, ex + 110, plate_y1 + 120))
        with cv.container(e['key'], (ex - 110, plate_y1 + 6, ex + 110, plate_y1 + 120)):
            size = 30
            ls = _wrap(d['label'].upper(), font('ui', 700, size), 204, 2)
            while size > 22 and (len(ls) > 2
                                 or max(_tw(x, font('ui', 700, size)) for x in ls) > 204):
                size -= 2
                ls = _wrap(d['label'].upper(), font('ui', 700, size), 204, 2)
            for j, ln in enumerate(ls[:2]):
                yb = plate_y1 + 32 + j * (size * 0.95) if len(ls) > 1 else plate_y1 + 40
                L.text(ex, yb, ln, 'ui', 700, size, 'ivory', anchor='ms', a=a)
            vsize, _ = fit_size(d['value'], 'display', 700, 44, 208, floor=40)
            L.text(ex, plate_y1 + 112, d['value'], 'display', 700, vsize,
                   tone_col(d.get('tone'), 'wall'), anchor='ms', a=a)
    if p.get('verdict'):
        for i, v in enumerate(p['verdict']):
            a = ramp(t, self.vt[i] - 0.2, 0.5)
            if a > 0:
                x0 = BOARD_X0 if i == 0 else 1220.0
                x1 = 1120.0 if i == 0 else BOARD_X1
                cv.claim(f'verdict{i}', (x0, 724.0, x1, 786.0))
                L.rrect(x0, 724, x1, 786, 16, fill='navy', outline=tone_col(v.get('tone'), 'fill'), width=4, a=a)
                with cv.container(f'verdict{i}', (x0, 724.0, x1, 786.0)):
                    sv, _ = one_line(v['text'], 'ui', 800, 44, x1 - x0 - 48)
                    L.text((x0 + x1) / 2, 762, v['text'], 'ui', 800, sv, tone_col(v.get('tone'), 'wall'),
                           anchor='ms', a=a)
    if self.ch is not None and t >= self.els[0]['t'] - TAP_HIT - 0.2:
        self.follow('pan', 0, 'hold', (lx - 70, ly + 128), t)


from ledger.scenes_b import BalanceScene  # noqa: E402

BalanceScene.draw_content = _balance_final

# ── U-05: presenter exhibit — the sub becomes a 2-item "why it matters" strip ─
def _presenter_final(self, cv, L, t: float):
    p = self.plan
    e = self.ex_el
    a = self.card(cv, L, e, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            L.text(x0 + 44, y0 + 66, p['kicker'].upper(), 'ui', 800, 40, 'brass_deep', a=a, max_w=x1 - x0 - 88)
            size, lines = fit_size(p['big'], 'display', 700, 76, x1 - x0 - 88, floor=48)
            for j, ln in enumerate(lines[:3]):
                L.text(x0 + 44, y0 + 170 + j * (size + 10), ln, 'display', 700, size, 'ink2', a=a)
            ty = y0 + 170 + len(lines[:3]) * (size + 10) + 10
            sub = p.get('sub') or ''
            parts = [s.strip() for s in sub.split('·') if s.strip()] if '·' in sub else []
            if len(parts) >= 2:                       # U-05: two-item strip fills the lower half
                for j, item in enumerate(parts[:2]):
                    yy = ty + 6 + j * 64
                    L.circle(x0 + 56, yy + 8, 7, fill='brass', a=a)
                    self.text_block(L, x0 + 82, yy, item, 'ui', 600, 44, 'ink_soft', x1 - x0 - 130, 2, 50, a)
            elif sub:
                self.text_block(L, x0 + 44, ty, sub, 'ui', 600, 44, 'ink_soft', x1 - x0 - 88, 3, 52, a)
            L.rrect(x0 + 44, y1 - 30, x0 + 44 + (x1 - x0 - 88) * ease_out_cubic(clamp01((t - e['t']) / 1.2)),
                    y1 - 22, 4, fill='brass', a=a)


PresenterScene.draw_content = _presenter_final

# ── U-05: versus panels sized from their content (no empty ivory bottoms) ─────
def _versus_build_final(self):
    VersusScene.build_prev(self)
    p = self.plan
    need = 300.0
    for side_key in ('left', 'right'):
        side = p.get(side_key, {})
        rows = min(4, len(side.get('items', [])))
        sub_lines = 2 if side.get('sub') else 0
        top_off = 240 if side.get('sub') else 160
        need = max(need, top_off + sub_lines * 46 + rows * 104 + 50)
    need = min(need, self.py1 - BOARD_Y0)
    self.py1 = BOARD_Y0 + need
    for e in self.els[:2]:
        x0, _y0, x1, _y1 = e['rect']
        e['rect'] = (x0, BOARD_Y0, x1, self.py1)


VersusScene.build_prev = VersusScene.build
VersusScene.build = _versus_build_final


def _versus_panel_final(self, cv, L, e: dict, side: dict, t: float):
    a = self.card(cv, L, e, t, fill='ivory', accent=tone_col(side.get('tone'), 'fill'))
    if a <= 0:
        return
    x0, y0, x1, y1 = e['rect']
    with cv.container(e['key'], e['rect']):
        title = side['title']
        hero = side.get('hero')
        hw = text_width(hero, font('ui', 800, 64)) + 40 if hero else 0
        s1, _ = one_line(title, 'display', 700, 56, x1 - x0 - 88 - hw)
        L.text(x0 + 44, y0 + 84, title, 'display', 700, s1, 'ink2', a=a)
        if hero:
            L.text(x1 - 44, y0 + 84, hero, 'ui', 800, 64, tone_col(side.get('tone')), anchor='rs', a=a)
        if side.get('sub'):
            self.text_block(L, x0 + 44, y0 + 136, side['sub'], 'ui', 600, 40, 'ink_soft', x1 - x0 - 88,
                            3 if not side.get('items') else 2, 46, a)
        ty = y0 + (240 if side.get('sub') else 160)
        for it in side.get('items', [])[:4]:
            L.circle(x0 + 56, ty - 14, 7, fill=tone_col(side.get('tone'), 'fill'), a=a)
            self.text_block(L, x0 + 82, ty, it, 'ui', 600, 44, 'ink_soft', x1 - x0 - 130, 2, 50, a)
            ty += 58 if text_width(it, font('ui', 600, 44)) <= x1 - x0 - 130 else 104
        if side.get('stat'):                          # footer stat line when the script carries one
            self.text_block(L, x0 + 44, y1 - 64, side['stat'], 'ui', 700, 44, tone_col(side.get('tone'), 'wall'),
                            x1 - x0 - 88, 1, 46, ramp(t, e['t'] + 1.4, 0.6))


VersusScene.panel = _versus_panel_final

# ── U-05/L2: chapter cards — bigger title, early strap, agenda dots, honest 0 ─
def _chapter_draw_final(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.start)
    u = clamp01(t / self.dur)
    cv.cam_scale = 1.0 + 0.03 * ease_out_cubic(u)
    cv.cam_dx = cv.cam_dy = 0.0
    L = cv.layer()
    k = ramp(t, 0.05, 0.7)
    kch = self.ch.scale
    x0 = max(40.0, self.ch.x - 150 * kch)
    x1 = min(self.ch.x + 130 * kch, 900.0)
    L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    # L2: the numeral uses the UI font — Manrope's zero is unambiguous at a glance
    L.text(BOARD_X1, 300, f"{self.card['index']:02d}", 'ui', 800, 220, 'navy', anchor='rs', a=k)
    L.text(660, 400, f"CHAPTER {self.card['index']} OF 9", 'ui', 800, 40, 'brass_hi', a=k)
    size, lines = FX.fit_lines(self.card['title'], 'display', 700, 108, BOARD_X1 - 660, max_lines=2, floor=84)
    k2 = ramp(t, 0.35, 0.7)
    for j, ln in enumerate(lines[:2]):
        L.text(660, 490 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
    ry = 490 + len(lines[:2]) * (size + 14) - 34
    L.rrect(660, ry, 660 + 260 * ease_out_cubic(clamp01((t - 0.7) / 0.6)), ry + 8, 4, fill='brass')
    for j in range(3):                               # U-05: 3-dot chapter agenda micro-strip
        da = ramp(t, 0.75 + j * 0.2, 0.4)
        L.circle(676 + j * 26, ry + 30, 7, fill='brass', a=da)
    n = int(round(t * FPS))
    if getattr(self, '_n', -1) != n:
        for i in range(max(0, getattr(self, '_n', -1) + 1), n + 1):
            ti = i / FPS
            self.ch.step(1 / FPS, talking=0.0)
            if not self.g and ti >= 0.5:
                self.g = True
                self.ch.gesture(0, 'point', (664, ry + 30), self.ch.t, stop=43)
                self.events.append((self.start + 0.5 + 0.42, 'touch'))
        self._n = n
    self.ch.look_at(900, 520)
    self.ch.draw(L, claim_key='presenter')
    strap = getattr(self, 'strap', None)
    if strap:
        ks = ramp(t, 0.5, 0.6)                       # U-05: strap lands with the card, not 1.3 s in
        if ks > 0:
            s1, _ = one_line(strap, 'ui', 700, 40, BOARD_X1 - 694, floor=26)
            L.rrect(660, 742, 676, 788, 3, fill='brass', a=ks)
            L.text(694, 776, strap, 'ui', 700, s1, 'ink_faint', a=ks, max_w=BOARD_X1 - 694)
    L.commit()
    cv.frame.alpha_composite(self.grain)


from ledger.scenes_b import ChapterCard  # noqa: E402

ChapterCard.draw = _chapter_draw_final

# ── F-M5/U-06: end card keeps moving through the hold ─────────────────────────
def _end_final(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.0, 0.7)
    L.text(96, 200, 'THE PRIVATE LEDGER', 'display', 700, 96, 'ivory', a=k, key='wm')
    e = self.sub
    press = pulse(t, e['t'] + 0.2, 0.35)
    a = self.card(cv, L, e, t, fill='brass', radius=18)
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        dy = 5 if press > 0 else 0
        with cv.container(e['key'], (x0, y0 + dy, x1, y1 + dy)):
            L.rrect(x0, y0 + dy, x1, y1 + dy, 18, fill='brass', a=a)
            L.text((x0 + x1) / 2, (y0 + y1) / 2 + 18 + dy, 'SUBSCRIBE', 'ui', 800, 56, 'navy3', anchor='ms', a=a)
        self.text_block(L, BOARD_X0, 570, 'New films on family capital, priced honestly.', 'ui', 600, 44,
                        'muted', 440, 2, 46, ramp(t, e['t'] + 0.8, 0.6))
    e = self.next
    if t >= 7.6 and e.get('pop_t', e['t']) < 7.0:    # re-pop pulse late in the hold
        e['pop_t'] = 7.6
    a = self.card(cv, L, e, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            L.text(x0 + 44, y0 + 66, 'WATCH NEXT', 'ui', 800, 40, 'brass_deep', a=a)
            L.rrect(x0 + 44, y0 + 80, x0 + 44 + 240 * ease_out_cubic(clamp01((t - 0.9) / 1.0)), y0 + 84, 3,
                    fill='brass', a=a)               # U-06: underline trace, same language as the film
            size, lines = fit_size(p['next'], 'display', 700, 68, x1 - x0 - 88, floor=48)
            for j, ln in enumerate(lines[:3]):
                L.text(x0 + 44, y0 + 160 + j * (size + 12), ln, 'display', 700, size, 'ink2', a=a)
            ty = y0 + 160 + len(lines[:3]) * (size + 12) + 6
            for j in range(3):
                yy = ty + j * 52
                aj = a * ramp(t, 3.9 + j * 0.4, 0.4)  # U-06: ticks land one by one
                L.rrect(x0 + 44, yy - 30, x0 + 76, yy + 2, 6, outline='brass', width=3, a=aj)
                L.line([(x0 + 51, yy - 14), (x0 + 60, yy - 5), (x0 + 74, yy - 24)], 'up_deep', width=5, a=aj)
                L.text(x0 + 96, yy, ('charter', 'committee', 'cadence')[j], 'ui', 600, 40, 'ink_soft', a=aj)
    L.text(BOARD_X0, BOARD_Y1 - 6, 'Every source in this film is linked in the description.', 'ui', 600, 40,
           'muted', a=ramp(t, 3.4, 0.6), max_w=BOARD_X1 - BOARD_X0)


EndScene.draw_content = _end_final

# ── F-L4: ring-fence inner structure reads as a frame, not graph paper ────────
def _ring_final(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    u = self.u(t)
    if u > 0:
        L.line([self.border_point(i / 160 * u) for i in range(161)], 'brass_hi', width=8)
    if u >= 1:
        L.rrect(*self.box, 18, fill='ivory', a=0.07)
    x0, y0, x1, y1 = self.box
    t0 = self.els[0]['t'] if self.els else self.t_draw
    sa = ramp(t, t0, 0.7)
    if sa > 0 and u >= 1:
        ix0, iy0, ix1, iy1 = x0 + 10, y0 + 10, x1 - 10, y1 - 10
        for i in range(6):
            px = ix0 + (ix1 - ix0) * i / 5
            L.line([(px, iy0 + 6), (px, iy1 - 6)], 'brass', width=3.2, a=0.28 * sa)
        for yy in (iy0 + (iy1 - iy0) * 0.10, iy0 + (iy1 - iy0) * 0.90):
            L.line([(ix0, yy), (ix1, yy)], 'brass', width=2.5, a=0.20 * sa)
    a = ramp(t, self.inside_t, 0.5)
    if a > 0:
        cv.claim('inside', self.ins_rect)
        with cv.container('inside', self.ins_rect):
            for j, ln in enumerate(wrap(p['inside'], font('ui', 800, 52),
                                        self.ins_rect[2] - self.ins_rect[0] - 80, 2)):
                L.text((self.ins_rect[0] + self.ins_rect[2]) / 2, self.ins_rect[1] + 90 + j * 62,
                       ln, 'ui', 800, 52, 'ivory', anchor='ms', a=a)
    a = ramp(t, self.outside_t, 0.5)
    if a > 0:
        cv.claim('outside', self.out_rect)
        with cv.container('outside', self.out_rect):
            self.text_block(L, self.out_rect[0], self.out_rect[1] + 60, p['outside'], 'ui', 700, 44,
                            'up_hi', self.out_rect[2] - self.out_rect[0], 4, 52, a)
    a = ramp(t, self.costs_t, 0.5)
    if a > 0:
        cv.claim('costs', self.cost_rect)
        with cv.container('costs', self.cost_rect):
            self.text_block(L, BOARD_X0, self.cost_rect[1] + 50, p['costs'], 'ui', 600, 44, 'muted',
                            BOARD_X1 - BOARD_X0, 2, 50, a)
            if p.get('kicker'):
                L.text(BOARD_X0, BOARD_Y1, p['kicker'], 'ui', 700, 44, 'brass_hi',
                       a=ramp(t, self.costs_t + 1.4, 0.6), max_w=BOARD_X1 - BOARD_X0)
    se = getattr(self, '_seam_el', None)
    if se is not None:
        self.ripple(L, se, t)


RingScene.draw_content = _ring_final

# ── F-M1: bessemer eras anchor to their sentences (monotonic, never pre-piled) ─
def _bessemer_final(run, p):
    st = AD._starts(run)
    bi = min(PR._beat_index(run), 1)
    n = bi + 2 if bi else 1
    eras = AD.BESSEMER[:n]
    items = []
    prev = 0.5
    for j, (y, ti, ln, to) in enumerate(eras):
        if j < len(eras) - 1:
            ft = max(prev + 1.2, (st[j] - 0.3) if j < len(st) else prev + 1.4)
        else:
            base = st[min(j, len(st) - 1)] if st else 1.4
            ft = max(prev + 1.2, base - 0.35)
        ft = max(ft, 0.8)
        prev = ft
        items.append({'year': y, 'title': ti, 'lines': ln, 'tone': to, 'focus_t': ft})
    return {'kind': 'timeline', 'title': 'THE PHIPPS EXPERIMENT', 'items': items}


AD.HANDLERS['bessemerTimeline'] = _bessemer_final

# ── U-06/F-C4a: camera v6 — sentence punches + top-band guard ────────────────
_CAM_EXCLUDE = RU.CAM_EMPHASIS_EXCLUDE
_prev_build_emphasis = RU._build_emphasis


def _build_emphasis_final(tl) -> dict:
    out = _prev_build_emphasis(tl)
    for i, run in enumerate(tl.runs):
        if run.kind in _CAM_EXCLUDE:
            continue
        wins = list(out.get(i, []))
        for (s0, sd, _txt, _words) in getattr(run, 'sentences', []):
            t0 = s0 - 0.25
            if t0 < 0.9:
                continue
            t1 = min(t0 + 3.0, run.dur - 1.0)
            if t1 <= t0 + 0.8:
                continue
            if any(not (t1 + 0.6 < w0 or t0 > w1 + 0.6) for (w0, w1, _cx, _cy, _s) in wins):
                continue
            wins.append((t0, t1, 960.0, 540.0, 1.04))
        wins.sort(key=lambda w: w[0])
        clean = []
        for w in wins:
            if clean and w[0] < clean[-1][1] - 0.2:
                continue
            clean.append(w)
        out[i] = clean
    return out


RU._build_emphasis = _build_emphasis_final


def _cam_for_final(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    run = tl.runs[i]
    t = t_abs - run.start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.5)
            v = clamp01((t1 - t) / 0.6)
            k = ease_out_cubic(min(u, v))
            best = (1.0 + (s - 1.0) * k, cx, cy)
            break
    if best is None:
        k = 0.006 * math.sin(t_abs * 2 * math.pi / 21.0)
        return (1.0 + k, 0.0, 0.0)
    s, cx, _cy = best
    dx = 960 - cx * s
    m = 40.0
    dx = max(770 * s - 920 + m, min(dx, 864 - 824 * s - m))
    dy = max(0.0, 444.0 * s - 464.0)               # F-C4a: the kicker band stays in the safe area
    return (s, dx, dy)


RU._cam_for = _cam_for_final

# ── U-07: caption pill — opaque navy pill behind the karaoke cue ──────────────
def _caption_final(img, t: float):
    cues, starts = R._G['cues'], R._G['cue_starts']
    from bisect import bisect_right
    k = bisect_right(starts, t) - 1
    if k < 0 or t >= cues[k][1] + 0.05:
        return
    _, _, text, words = cues[k]
    size, lines = 48, wrap(text, font('ui', 600, 48), R.CAP_W)
    if len(lines) > 2:
        size, lines = 44, wrap(text, font('ui', 600, 44), R.CAP_W)
    f, n = font('ui', 600, size), 0
    lead = size * 1.2
    y0 = R.CAP_Y - (len(lines) - 1) * lead / 2
    d = ImageDraw.Draw(img, 'RGBA')
    # pill behind the whole cue block
    pad_x, pad_y = 46, 26
    bl_w = 0.0
    for ln in lines[:3]:
        wln = sum(text_width(p, f) for p in ln.split()) + text_width(' ', f) * max(0, len(ln.split()) - 1)
        bl_w = max(bl_w, wln)
    px0, px1 = (W - bl_w) / 2 - pad_x, (W + bl_w) / 2 + pad_x
    py0 = y0 - size * 0.98 - pad_y
    py1 = y0 + (len(lines[:3]) - 1) * lead + size * 0.34 + pad_y
    d.rounded_rectangle([px0, py0, px1, py1], radius=16, fill=(29, 42, 61, 236))
    for li, ln in enumerate(lines[:3]):
        parts = ln.split()
        x = (W - (sum(text_width(p, f) for p in parts) + text_width(' ', f) * (len(parts) - 1))) / 2
        for p in parts:
            w = words[n] if n < len(words) else None
            n += 1
            live = w is not None and w[0] <= t < w[0] + w[1] + 0.06
            col = PAL['brass_hi'] if live else PAL['ivory']
            d.text((x, y0 + li * lead), p, font=f, fill=(*col, 255), anchor='ls')
            x += text_width(p, f) + text_width(' ', f)


RU._caption = _caption_final

# ── U-09: per-chapter light — lamp drifts + wall tint ±4% by chapter mood ─────
_BG_CACHE: dict = {}


def _chapter_bg(idx: int):
    key = ('neutral', idx)
    if key not in _BG_CACHE:
        base = background('neutral', spotlight=(W * 0.40 + idx * 90.0, H * 0.36))
        delta = (idx % 3) - 1
        arr = np.asarray(base).astype(np.float32)
        arr[..., 0] *= 1.0 + 0.04 * delta
        arr[..., 2] *= 1.0 - 0.04 * delta
        _BG_CACHE[key] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
    return _BG_CACHE[key]


_prev_scene_init = Scene.__init__


def _scene_init_final(self, run, plan: dict, chapter_label: str):
    _prev_scene_init(self, run, plan, chapter_label)
    idx = getattr(run.chapter, 'get', None) and run.chapter.get('index')
    if idx is not None:
        self.bg = _chapter_bg(idx)


Scene.__init__ = _scene_init_final

# ── U-06c: mid-chapter "UP NEXT" chip (a 3-second open loop) ──────────────────
_prev_scene_draw = Scene.draw


def _scene_draw_final(self, cv, t_abs: float):
    _prev_scene_draw(self, cv, t_abs)
    ch = getattr(self.run, 'chapter', None)
    tl = R._G.get('tl')
    if ch is None or tl is None:
        return
    cur = next((c for c in tl.chapters if c['id'] == ch['id']), None)
    if cur is None or 'start' not in cur or 'end' not in cur:
        return
    mid = (cur['start'] + cur['end']) / 2.0
    if not (mid <= t_abs < mid + 3.2):
        return
    nxt = next((c for c in tl.chapters if c['index'] == cur['index'] + 1), None)
    if nxt is None:
        return
    # E2 (ledger_elite review): same guard as the x2 chip — skip when the
    # composited top band already holds bright scene content.
    _band = np.asarray(cv.frame.crop((88, 36, 1060, 118)))
    if _band.shape[2] == 4:
        _busy = int(((_band[:, :, 3] > 160) & (_band[:, :, :3].min(axis=2) > 140)).sum())
    else:
        _busy = int((_band.min(axis=2) > 140).sum())
    if _busy > 500:
        return
    u = clamp01((t_abs - mid) / 0.4) * clamp01((mid + 3.2 - t_abs) / 0.4)
    L = cv.layer()
    label = 'UP NEXT  ·  ' + nxt['title'].upper()
    fsize = 40
    while fsize > 30 and text_width(label, font('ui', 800, fsize)) > 900:
        fsize -= 2
    w = min(920.0, text_width(label, font('ui', 800, fsize)) + 44)
    L.rrect(96, 48, 96 + w, 96, 10, fill='navy', outline='brass', width=3, a=0.9 * u)
    L.text(118, 79, label, 'ui', 800, fsize, 'brass_hi', a=u, claim=False, max_w=880)
    L.commit()


Scene.draw = _scene_draw_final

print('ledger_final.scenes_up applied')

# ── hotfix round 2 (found by the full-timeline audit) ─────────────────────────
# 1. U-08/V-08: text_block never ellipsises — shrink to fit instead
def _text_block_final(self, L, x: float, y: float, text: str, family: str, weight: int, size: int, color,
                      max_w: float, max_lines: int = 1, step: float | None = None, a: float = 1.0,
                      anchor: str = 'ls'):
    # V-08/U-08: never ellipsise — shrink against the UNCAPPED wrap (wrap() truncates the
    # last line with an ellipsis whenever max_lines is passed, so that comparison never fires)
    s2 = size
    f = font(family, weight, s2)
    while len(wrap(text, f, max_w)) > max_lines and s2 > 28:
        s2 -= 2
        f = font(family, weight, s2)
    lines = wrap(text, f, max_w)               # uncapped: no ellipsis, full text
    if len(lines) > max_lines and s2 <= 28:
        lines = lines[:max_lines + 1]          # last resort at the floor: one extra line, no loss
    step = step or s2 * 1.2
    for i, ln in enumerate(lines):
        L.text(x, y + i * step, ln, family, weight, s2, color, a=a, anchor=anchor)
    return y + len(lines) * step


Scene.text_block = _text_block_final

# 2. camera v7 — final owner of the compositor camera: window scale (capped 1.05),
#    top-band guard, presenter-safe left clamp with margin
import ledger_director.patches as DP  # noqa: E402
import ledger_upgrade.retention as RT  # noqa: E402
from .patches import _STAGED  # noqa: E402


def _cam_v7(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    t = t_abs - tl.runs[i].start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.4)
            v = clamp01((t1 - t) / 0.55)
            k = ease_in_out(min(u, v))
            best = (min(1.03, s), cx, cy)          # punch cap: header band AND caption band both fit
            break
    if best is None:
        s = 1.0 + 0.006 * math.sin(t_abs * 2 * math.pi / 21.0)
        # always return an override (never exactly (1, 0, 0)): the scene-internal slow
        # zoom has no dy compensation and pushed kicker claims above the safe area
        return (s, 0.0, max(0.001, 456.0 * s - 466.0))
    s, cx, _cy = best
    # worst-case presenter claim left (walk target floor 250 minus overshoot): 131 px
    dx_hi = 888.0 - 824.0 * s
    dx_lo = -884.0 + 829.0 * s                     # holds claim x0' >= 76 for ANY ch.x >= 242
    dx = 960.0 - cx * s
    dx = max(min(dx_lo, dx_hi), min(dx, dx_hi))
    dy = max(0.001, 456.0 * s - 466.0)             # claim-box top (draw y - 25) stays >= ~48
    return (s, dx, dy)


DP._cam_v4 = _cam_v7
RU._cam_for = _cam_v7

# 3. U-06: no walk starts while a punch window is active (walks mid-punch pushed
#    the presenter claim out of the safe area)
RU.run_index_cache = {}


def _run_index(self):
    tl = R._G.get('tl')
    if tl is None:
        return None
    key = id(self)
    if key not in RU.run_index_cache:
        try:
            RU.run_index_cache[key] = max(k for k, r in enumerate(tl.runs) if r.start == self.run.start)
        except ValueError:
            RU.run_index_cache[key] = None
    return RU.run_index_cache[key]


_prev_beats_v6 = RT._beats


def _beats_v6b(self, t: float):
    plan_kind = self.plan.get('kind')
    if plan_kind not in _STAGED:
        ri = _run_index(self)
        wins = RU._G.get('emphasis', {}).get(ri, []) if ri is not None else []
        if any(w[0] - 0.2 <= t <= w[1] for w in wins):
            return                                  # hold position during a camera punch
    _prev_beats_v6(self, t)


RT._beats = _beats_v6b

# 4. U-05: exhibit strip fits the card (rows spaced 74 px, 40 px text, skipped when tight)
def _presenter_final2(self, cv, L, t: float):
    p = self.plan
    e = self.ex_el
    # U-05: the card is height-matched to its content (no half-empty ivory)
    x0c, y0c, x1c, _y1c = e['rect']
    _bs, _bl = fit_size(p['big'], 'display', 700, 76, x1c - x0c - 88, floor=48)
    _bl = _bl[:3]
    _ss, _sl = FX.fit_lines(p.get('sub') or '', 'ui', 600, 44, x1c - x0c - 88, max_lines=3, floor=34)
    parts_c = [x.strip() for x in (p.get('sub') or '').split('·') if x.strip()]
    content_h = 66 + 40 + len(_bl) * (_bs + 10) + 24
    if len(parts_c) >= 2 and _y1c - y0c - content_h >= 150:
        content_h += 2 * 74 + 16
    elif p.get('sub'):
        content_h += len(_sl) * (_ss * 1.25) + 20
    new_y1 = min(_y1c, y0c + max(300.0, content_h + 46))
    if new_y1 < _y1c - 30:
        e['rect'] = (x0c, y0c, x1c, new_y1)
    a = self.card(cv, L, e, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            L.text(x0 + 44, y0 + 66, p['kicker'].upper(), 'ui', 800, 40, 'brass_deep', a=a, max_w=x1 - x0 - 88)
            size, lines = fit_size(p['big'], 'display', 700, 76, x1 - x0 - 88, floor=48)
            lines = lines[:3]
            for j, ln in enumerate(lines):
                L.text(x0 + 44, y0 + 170 + j * (size + 10), ln, 'display', 700, size, 'ink2', a=a)
            ty = y0 + 170 + len(lines) * (size + 10) + 10
            sub = p.get('sub') or ''
            parts = [s.strip() for s in sub.split('·') if s.strip()] if '·' in sub else []
            room = (y1 - 40) - ty
            if len(parts) >= 2 and room >= 150:     # 2-item strip only when it truly fits
                for j, item in enumerate(parts[:2]):
                    yy = ty + 4 + j * 74
                    L.circle(x0 + 56, yy + 10, 7, fill='brass', a=a)
                    self.text_block(L, x0 + 82, yy, item, 'ui', 600, 40, 'ink_soft', x1 - x0 - 130, 2, 46, a)
            elif sub:
                self.text_block(L, x0 + 44, ty, sub, 'ui', 600, 44, 'ink_soft', x1 - x0 - 88, 3, 52, a)
            L.rrect(x0 + 44, y1 - 30, x0 + 44 + (x1 - x0 - 88) * ease_out_cubic(clamp01((t - e['t']) / 1.2)),
                    y1 - 22, 4, fill='brass', a=a)


PresenterScene.draw_content = _presenter_final2
