"""All director_v2 patches. Importing this module applies them (after ledger_director).

V-01  Layer.commit crops the 2x layer in CAMERA space (was scene space: any punch sliced
      the presenter in half - verified t=613-617, t=840).
V-02  camera v5: presenter keeps a 170 px clearance margin (was the 72 px legal minimum).
V-03  dashed sight-line clips against every claimed rect AND stops at the aimed point;
      claims containing the aim point count as the destination, not an obstacle.
V-04  balance scale: labels/values hang from the pans (never overlapped again); the hand
      follows the moving rim every frame.
V-05  bar labels fade in WITH their bar (never before it).
V-06  multi-bar scenes stagger reveals 0.9-1.6 s apart (no second bar at t+19 s).
V-07  bessemerTimeline anchors each era to its own beat (the 1907 card no longer waits 9 s).
V-08  no mid-sentence ellipses: kickers shrink/wrap to two lines, statement punch shrinks to
      56 px over up to three lines, presenter exhibit subs wrap to four lines.
V-09  the opening "grab the $20B" verb routes through Scene.interact (tap event + ripple +
      one re-count at contact).
V-10  staggered foot targets (the walk no longer lands both feet on one trailing point).
V-11  neutral rest stance (softened knee bend) + idle hands at natural hang height.
V-12  ghost structure reads at feed scale (brass dashes, alpha 0.34, 3 px).
V-13  light sweep halved + luma-gated so ivory cards keep their white.
V-14  range/compound values pop without re-counting (no fake "0.2% - 0.8%" tiers).
V-15  the row shiver actually uses its configured amplitude (10 px, was a hardcoded 6).
V-16  statement scenes: the figure traces the brass underline as it draws and reacts on the
      punch (the figure has a job in every statement).
V-17  beat-engine walks now stop ADJACENT to the active element (x0-220) so palms and fists
      make real contact instead of aiming at the stage edge.
V-18  data scenes show their first element within 2.2 s (no near-empty boards).
V-19  personnelBar no longer prints "60-70% personnel" twice (bar shows the raw value).
V-20  ring-fence: posts and rails draw UNDER the inside text; rails move outside the text
      band; the closing-corner fist logs its tap event and fires its ripple.
V-21  tradeoff rows render in neutral ink (tone is reserved for data semantics).
"""
from __future__ import annotations

import math
import os
import re as _re
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import numpy as np
from PIL import Image

import ledger.render as R
import ledger.adapter as AD
import ledger.style as S
import ledger.timeline as T
from ledger.style import (SS, clamp01, ease_in_out, ease_out_back, ease_out_cubic, font, lerp,
                          pulse, ramp, text_width, wrap)
from ledger.character import TAP_HIT, Archivist
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X,
                           STAGE_EDGE, fit_size, tone_col)
from ledger.scenes_a import BarsScene, RowsScene, StatScene, one_line
from ledger.scenes_b import (BalanceScene, RingScene, StatementScene, PresenterScene)
from ledger_premium.upgrades import ArchivistPlus
import ledger_premium.render_up as RU
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
import ledger_director.patches as DP

print('director_v2 layer applied')

DATA_KINDS = {'rows', 'grid', 'versus', 'stat', 'bars', 'timeline', 'network', 'scatter',
              'ring', 'balance', 'zones'}
_REACT_FACE = {'slam': 'stern', 'nod': 'happy', 'recoil': 'concerned', 'shrug': 'concerned'}


# ── V-01: camera-space layer crop (shapes) + the deferred 1x text pass ──────────
def _layer_commit(self):
    if self.bb is None:
        small = self.img.reduce(SS)
        self.canvas.frame.alpha_composite(small)
    else:
        s, dx, dy = self.canvas.cam_scale, self.canvas.cam_dx, self.canvas.cam_dy

        def cx(x):
            return 960 + (x - 960) * s + dx

        def cy(y):
            return 540 + (y - 540) * s + dy

        x0 = max(0, int(cx(self.bb[0])) - 2)
        y0 = max(0, int(cy(self.bb[1])) - 2)
        x1 = min(S.W, int(cx(self.bb[2])) + 3)
        y1 = min(S.H, int(cy(self.bb[3])) + 3)
        if x1 > x0 and y1 > y0:
            crop = self.img.crop((x0 * SS, y0 * SS, x1 * SS, y1 * SS)).reduce(SS)
            self.canvas.frame.alpha_composite(crop, dest=(x0, y0))
    if self.text_ops:                       # text ops are already in camera space (Layer.text)
        from PIL import ImageDraw
        d = ImageDraw.Draw(self.canvas.frame)
        for (x, y, s, f, color, anchor, a, shadow) in self.text_ops:
            if shadow:
                d.text((x - 1, y + 3), s, font=f, fill=S.alpha('paper_shadow', 0.28 * a), anchor=anchor)
            d.text((x, y), s, font=f,
                   fill=S.alpha(color, a) if not (isinstance(color, tuple) and len(color) == 4) else color,
                   anchor=anchor)
        self.text_ops = []


S.Layer.commit = _layer_commit


# ── V-02: camera v5 — presenter keeps a 170 px clearance ────────────────────────
def _cam_v5(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    t = t_abs - tl.runs[i].start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.4)
            v = clamp01((t1 - t) / 0.55)
            k = ease_in_out(min(u, v))
            best = (1.0 + 0.07 * k, cx, cy)
            break
    if best is None:
        return (1.0 + 0.006 * math.sin(t_abs * 2 * math.pi / 21.0), 0.0, 0.0)
    s, cx, _cy = best
    sc = R._G['scenes'].get(i)
    ch = getattr(sc, 'ch', None)
    ch_left = (ch.x - 109.0) if ch is not None else 331.0
    dx_hi = 888.0 - 824.0 * s
    dx_lo = 242.0 - 960.0 - (ch_left - 960.0) * s      # claim edge lands at x=242, not 72
    dx = max(dx_lo, min(960.0 - cx * s, dx_hi))
    return (s, dx, 0.0)


RU._cam_for = _cam_v5


# ── V-03: sight-line respects every element and stops at its point ───────────────
def _ray_blocked(hx, hy, ux, uy, claims, self_rect, through_pt):
    best = float('inf')
    for _key, (x0, y0, x1, y1) in claims:
        if self_rect is not None and (x0, y0, x1, y1) == tuple(self_rect):
            continue
        if through_pt is not None and x0 <= through_pt[0] <= x1 and y0 <= through_pt[1] <= y1:
            continue                                   # the destination claim, not an obstacle
        ts = []
        if abs(ux) > 1e-6:
            for xb in (x0, x1):
                tt = (xb - hx) / ux
                yy = hy + tt * uy
                if tt > 0 and y0 - 2 <= yy <= y1 + 2:
                    ts.append(tt)
        if abs(uy) > 1e-6:
            for yb in (y0, y1):
                tt = (yb - hy) / uy
                xx = hx + tt * ux
                if tt > 0 and x0 - 2 <= xx <= x1 + 2:
                    ts.append(tt)
        if x0 <= hx <= x1 and y0 <= hy <= y1:
            return 0.0
        if ts:
            best = min(best, min(ts))
    return best


def _plus_arm_v2(self, L, i: int, a: float):
    h = self.hands[i]
    if (getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm') and h.gesture_to is not None
            and not getattr(h, 'follow_hint', False)):
        s = self.scale
        _sh, _elbow, hand = self._arm_geo(i)
        dxx, dyy = h.dir
        rect = getattr(h, 'target_rect', None)
        aim = h.aim_at or h.gesture_to
        d_aim = math.hypot(aim[0] - hand[0], aim[1] - hand[1])
        far = 320 * s
        if rect and len(rect) == 4:
            ent = PR._ray_entry(hand[0], hand[1], dxx, dyy, rect)
            if ent < far:
                far = max(0.0, ent - 24 * s)
        far = min(far, max(12 * s, d_aim - 10 * s))     # never overshoot the aimed point
        cv = getattr(L, 'canvas', None)
        if cv is not None and far > 12 * s:
            blocked = _ray_blocked(hand[0], hand[1], dxx, dyy, cv.claims, rect, aim)
            if blocked < far:
                far = max(0.0, blocked - 10 * s)
        if far > 12 * s:
            seg = 9 * s
            d = 12 * s
            while d < far:
                e2 = min(d + seg, far)
                L.line([(hand[0] + dxx * d, hand[1] + dyy * d), (hand[0] + dxx * e2, hand[1] + dyy * e2)],
                       'brass_hi', width=3.2 * s, a=0.75 * a)
                d = e2 + 6 * s
    DP._arm_v4(self, L, i, a)


ArchivistPlus._arm = _plus_arm_v2
Archivist._arm = _plus_arm_v2


# ── V-04: balance scale — labels ride the pans, the hand rides the rim ───────────
def _balance_draw_v2(self, cv, L, t: float):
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
            L.text(ex, plate_y1 + 34, d['label'].upper(), 'ui', 700, 40, 'ivory', anchor='ms', a=a, max_w=208)
            size, _ = fit_size(d['value'], 'display', 700, 76, 216, floor=44)
            L.text(ex, plate_y1 + 106, d['value'], 'display', 700, size,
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
                    s1, _ = one_line(v['text'], 'ui', 800, 44, x1 - x0 - 48)
                    L.text((x0 + x1) / 2, 762, v['text'], 'ui', 800, s1, tone_col(v.get('tone'), 'wall'),
                           anchor='ms', a=a)
    if self.ch is not None and t >= self.els[0]['t'] - TAP_HIT - 0.2:
        self.follow('pan', 0, 'hold', (lx - 70, ly + 128), t)


BalanceScene.draw_content = _balance_draw_v2


# ── V-05 + V-06: bars — labels ride the reveal, staggered reveals ────────────────
_orig_bars_build_v2 = BarsScene.build


def _bars_build_v2(self):
    _orig_bars_build_v2(self)
    for i, e in enumerate(self.els[:len(self.plan['bars'])]):
        if i:
            e['t'] = max(self.els[i - 1]['t'] + 0.9, min(e['t'], self.els[i - 1]['t'] + 1.6))


BarsScene.build = _bars_build_v2


def _bars_draw_v2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(BOARD_X0, self.base_y, BOARD_X1, self.base_y + 4, 2, fill='ink_faint', a=0.6)
    act = self.active(t)
    for i, (e, b) in enumerate(zip(self.els[:len(p['bars'])], p['bars'])):
        x0, y0, x1, y1 = e['rect']
        h = self.bar_h(i, t)
        a = ramp(t, e['t'] - 0.2, 0.4)
        dim = 0.75 if (act != i and t > e['t'] + 3) else 1.0
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        vlab = p['bars'][i]['value'] * ease_out_cubic(u)
        unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
        lab = PR._fmt_val(vlab)[:-1] + unit if unit else PR._fmt_val(vlab)
        if a > 0 and h > 0:
            top = self.base_y - h
            cv.claim(e['key'], (x0, top, x1, self.base_y))
            L.rrect(x0, top, x1, self.base_y, 12, fill=tone_col(b.get('tone'), 'fill'), a=a)
            with cv.container(e['key'], (x0, top, x1, self.base_y)):
                if h >= 80:
                    vs = 60
                    while vs > 40 and text_width(lab, font('ui', 800, vs)) > x1 - x0 - 20:
                        vs -= 2
                    L.text((x0 + x1) / 2, top + 46, lab, 'ui', 800, vs, 'ivory', anchor='ms', a=a * dim)
            if h < 80:
                L.text((x0 + x1) / 2 + 130, top - 24, lab, 'ui', 800, 44,
                       tone_col(b.get('tone'), 'wall'), anchor='ms', a=a * dim)
            self.ripple(L, e, t)
        la = ramp(t, e['t'] - 0.2, 0.5)                    # V-05: the label fades with its bar
        if la > 0:
            ty = 678.0
            for ln in wrap(b['label'], font('ui', 600, 40), 250, 2):
                L.text((x0 + x1) / 2, ty, ln, 'ui', 600, 40, 'ivory' if dim > 0.9 else 'muted',
                       anchor='ms', a=la * dim)
                ty += 40
            if b.get('tag'):
                L.text((x0 + x1) / 2, 768.0, b['tag'], 'ui', 600, 40, 'brass_hi', anchor='ms',
                       a=ramp(t, e['t'] + 1.2, 0.5) * dim * la, max_w=300)
    if self.stat:
        e = self.els[-1]
        a = self.card(cv, L, e, t, fill='navy', radius=16, outline='brass')
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'], e['rect']):
                size, _ = fit_size(self.stat['big'], 'display', 700, 84, x1 - x0 - 60, floor=56)
                L.text(x0 + 30, y0 + 72, self.count_text(self.stat['big'], clamp01((t - e.get('pop_t', e['t'])) / 0.8)),
                       'display', 700, size, 'brass_hi', a=a)
                ssize, slines = PR.fit_stacked(self.stat['label'], 'ui', 600, 38, x1 - x0 - 60, y0 + 112, y1, floor=34)
                for j, ln in enumerate(slines):
                    L.text(x0 + 30, y0 + 112 + j * ssize * 1.15, ln, 'ui', 600, ssize, 'ivory', a=a)
    if p.get('footnote') and not self.stat:
        self.text_block(L, BOARD_X1, 268.0, p['footnote'], 'ui', 600, 40, 'muted', 480, 2, 44,
                        ramp(t, self.els[len(p['bars']) - 1]['t'] + 1.5, 0.6), anchor='rs')


BarsScene.draw_content = _bars_draw_v2


# ── V-07: bessemerTimeline anchors each era to its own beat ──────────────────────
def _bessemer_v2(run, p):
    st = AD._starts(run)
    bi = min(PR._beat_index(run), 1)
    n = bi + 2 if bi else 1
    eras = AD.BESSEMER[:n]
    items = []
    for j, (y, ti, ln, to) in enumerate(eras):
        ft = 0.5 + j * 0.4 if j < len(eras) - 1 else max(0.8, (st[0] if st else 1.2) - 0.35)
        items.append({'year': y, 'title': ti, 'lines': ln, 'tone': to, 'focus_t': ft})
    return {'kind': 'timeline', 'title': 'THE PHIPPS EXPERIMENT', 'items': items}


AD.HANDLERS['bessemerTimeline'] = _bessemer_v2


# ── V-08: no mid-sentence ellipses ───────────────────────────────────────────────
def _fit_kicker(text: str, max_w: float):
    for size in (40, 38, 36, 34):
        f = font('ui', 700, size)
        if text_width(text, f) <= max_w:
            return size, [text]
    return 34, wrap(text, font('ui', 700, 34), max_w, 2)


def _header_v2(self, cv, L, t: float, title: str | None, kicker: str | None, y: float = 178.0,
               size: int = 64, x: float = BOARD_X0, max_w: float | None = None, lines_max: int = 1):
    max_w = max_w or (BOARD_X1 - x)
    k = ramp(t, 0.0, 0.6)
    if kicker:
        cap = max(300.0, max_w - 360.0)
        ks = kicker.upper()
        fsize, kls = _fit_kicker(ks, cap)
        if len(kls) == 1:
            L.text(x, 114.0 + (1 - k) * 14, kls[0], 'ui', 700, fsize, 'brass_hi', a=k, key='kicker')
        else:
            for j, ln in enumerate(kls[:2]):
                L.text(x, 96.0 + j * 36 + (1 - k) * 14, ln, 'ui', 700, 34, 'brass_hi', a=k, key=f'kicker{j}')
    if title:
        size, lines = fit_size(title, 'display', 700, size, max_w, floor=48)
        lines = lines[:lines_max]
        for i, ln in enumerate(lines):
            L.text(x, 178.0 + i * (size + 16) + (1 - k) * 18, ln, 'display', 700, size, 'ivory', a=k,
                   key=f'title{i}')
    self._has_kicker = bool(kicker)


Scene.header = _header_v2


def _statement_draw_v2(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.35, 0.8)
    size, lines = fit_size(p['lines'][0], 'display', 700, 140, 1240, floor=96)
    for j, ln in enumerate(lines[:2]):
        L.text(150, 300 + j * (size + 16) + (1 - k) * 26, ln, 'display', 700, size, 'ivory', a=k)
    if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.4:
        px = self.ch.x
        for r in range(210, 20, -8):
            aa = 0.014 * (1.0 - r / 230.0)
            L.circle(px, GROUND + 4, r, fill='brass_hi', a=aa)
    e = self.punch
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a > 0:
        kk = ease_out_back(clamp01((t - e['t'] + 0.2) / 0.5), 1.2)
        psize, pls = 88, None
        for s_try in (88, 80, 72, 64, 56):
            ls_try = wrap(p['lines'][1], font('ui', 800, s_try), 1240, 3)
            if len(ls_try) <= 2 or s_try == 56:
                psize, pls = s_try, ls_try
                break
        step = int(psize * 1.18)
        with cv.container('punch', (128, 520, 1492, 832)):
            for j, ln in enumerate(pls[:3]):
                L.text(150 + (1 - kk) * -20, 620 + j * step, ln, 'ui', 800, psize, 'brass_hi', a=a)
            f = font('ui', 800, psize)
            uw = min(1330, max(text_width(x, f) for x in pls[:3])) * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7))
            uy = 630 + (len(pls[:3]) - 1) * step + 20
            L.rrect(150, uy, 150 + uw, uy + 10, 5, fill='brass', a=a)
        if self.reaction and not getattr(self, '_reacted', False) and t >= e['t'] - 0.1 and self.ch is not None:
            self._reacted = True
            self.ch.react(self.reaction, self.ch.t)
            self.ch.expression = _REACT_FACE.get(self.reaction, 'stern')
        if self.reaction == 'slam' and 0 <= (t - e['t']) <= 0.55:
            u2 = (t - e['t']) / 0.55
            L.circle(150 + min(1330, max(text_width(x, f) for x in pls[:3])) + 24, uy + 5,
                     12 + 44 * ease_out_cubic(u2), outline='brass_hi', width=5, a=(1 - u2) * 0.85)
        if self.ch is not None and t >= e['t'] + 0.35:   # V-16: the figure traces the rule
            self.follow('rule', 0, 'point', (min(150 + uw, 1480.0), uy + 4), t)
            self.ch.hands[0].follow_hint = True          # the hand rides the rule; no aim rod


StatementScene.draw_content = _statement_draw_v2


def _presenter_draw_v2(self, cv, L, t: float):
    p = self.plan
    e = self.ex_el
    # S-18: the exhibit card sizes itself to its content (boost U-02 grammar C rule)
    x0, y0, x1, y1 = e['rect']
    bsize, blines = fit_size(p['big'], 'display', 700, 76, x1 - x0 - 88, floor=48)
    blines = blines[:3]
    sub_n = 0
    if p.get('sub'):
        sub_n = len(wrap(p['sub'], font('ui', 600, 44), x1 - x0 - 88, 4)[:4])
    content_h = 66 + 40 + len(blines) * (bsize + 10) + (16 + sub_n * 52 if sub_n else 0) + 40
    e['rect'] = (x0, min(y0, max(240.0, y1 - max(320.0, content_h))), x1, y1)
    a = self.card(cv, L, e, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            L.text(x0 + 44, y0 + 66, p['kicker'].upper(), 'ui', 800, 40, 'brass_deep', a=a, max_w=x1 - x0 - 88)
            size, lines = fit_size(p['big'], 'display', 700, 76, x1 - x0 - 88, floor=48)
            for j, ln in enumerate(lines[:3]):
                L.text(x0 + 44, y0 + 170 + j * (size + 10), ln, 'display', 700, size, 'ink2', a=a)
            ty = y0 + 170 + len(lines[:3]) * (size + 10) + 10
            if p.get('sub'):
                sub_size = 44
                slines = wrap(p['sub'], font('ui', 600, sub_size), x1 - x0 - 88, 4)
                while len(slines) > 4 and sub_size > 34:
                    sub_size -= 2
                    slines = wrap(p['sub'], font('ui', 600, sub_size), x1 - x0 - 88, 4)
                for j, ln in enumerate(slines[:4]):
                    L.text(x0 + 44, ty + j * int(sub_size * 1.18), ln, 'ui', 600, sub_size, 'ink_soft', a=a)
                ty += len(slines[:4]) * int(sub_size * 1.18)
            ry = min(ty + 6, y1 - 18)
            L.rrect(x0 + 44, ry, x0 + 44 + (x1 - x0 - 88) * ease_out_cubic(clamp01((t - e['t']) / 1.2)),
                    ry + 6, 3, fill='brass', a=a)


PresenterScene.draw_content = _presenter_draw_v2


# ── V-09: the opening grab fires the tap + ripple + one re-count ─────────────────
_orig_stat_tick_v2 = StatScene.tick


def _stat_tick_v2(self, t: float):
    _orig_stat_tick_v2(self, t)
    if self.run.beats[0]['id'] == 'open-0' and not getattr(self, '_grabbed_v2', False) and t >= 3.4:
        self._grabbed_v2 = True
        self.ch.walk_to(330.0, self.ch.t, 1.1)
        hero = self.els[0]
        again = dict(hero, t=self.ch.t + 1.0 + TAP_HIT, g=False, pose='hold')
        self.interact(again, pose='hold', target=(564.0, 400.0), stop=24)
        hero['pop_t'] = self.ch.t + 1.0 + TAP_HIT
        self.ch.look_at(700, 380)


StatScene.tick = _stat_tick_v2


# ── V-14: no fake range values mid-count ─────────────────────────────────────────
_RANGEY = _re.compile(r'\d\s*%?[a-zA-Z]{0,3}\s*[–—-]\s*[\d$]')

_orig_count_text = Scene.count_text


def _count_text_v2(self, s: str, u: float) -> str:
    if u >= 1 or _RANGEY.search(s):
        return s
    return _orig_count_text(self, s, u)


Scene.count_text = _count_text_v2


# ── V-10 + V-11: walk stride, rest stance, idle hands ────────────────────────────
def _leg_ik(s, t, l1: float, l2: float, bend: float):
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = math.hypot(dx, dy)
    dmax = l1 + l2 - 0.5
    d = max(1e-3, min(d, dmax))
    ux, uy = dx / max(1e-3, math.hypot(dx, dy)), dy / max(1e-3, math.hypot(dx, dy))
    cos_a = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a = math.acos(max(-1.0, min(1.0, cos_a)))
    c, sn = math.cos(a * bend * 0.55), math.sin(a * bend * 0.55)
    return (s[0] + ux * l1 * c - uy * l1 * sn, s[1] + ux * l1 * sn + uy * l1 * c), (s[0] + ux * d, s[1] + uy * d)


def _leg_geo_v2(self, i: int):
    s, f = self.scale, self.facing
    hx, hy = self.hip()
    hip = (hx + (-15 if i else 15) * s, hy)
    ft = self.feet[i]
    ax = ft['plant']
    if abs(self.speed) < 6:
        ax += (7 if i == 0 else -7) * f * s
    ankle = (ax, self.ground - 9 * s - ft['lift'])
    l1, l2 = 92 * s, 84 * s
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    raw = math.hypot(dx, dy) or 1e-6
    d = min(raw, l1 + l2 - 1.0)
    knee, foot = _leg_ik(hip, (hip[0] + dx / raw * d, hip[1] + dy / raw * d), l1, l2,
                         (-f) if i == 0 else f)
    toe_off = (34 if i == 0 else 14) * s
    toe = (foot[0] + f * toe_off, foot[1] + 2 * s)
    return hip, knee, foot, toe


Archivist._leg_geo = _leg_geo_v2

_plus_step_chain_v2 = ArchivistPlus.step


def _plus_step_v2(self, dt: float, talking: float = 0.0):
    _plus_step_chain_v2(self, dt, talking=talking)
    v = abs(self.speed)
    if v > 6:
        period = 2 * math.pi / max(1e-6, (v / (92.0 * self.scale)) * math.pi)
        stride = 0.5 * period * v * 0.92
        sgn = 1 if self.move_to >= self.move_from else -1
        for idx, ft in enumerate(self.feet):
            u = ((self.phase / (2 * math.pi)) + idx * 0.5) % 1.0
            if u < self.prev_u[idx]:
                ft['from'] = ft['plant']
                ft['to'] = self.x + sgn * (stride * 0.55 if idx == 0 else -stride * 0.45)
    else:
        for h in self.hands:
            if h.gesture_to is None:
                h.sy.target = self.ground - 175.0 * self.scale   # natural hang, slight bend


ArchivistPlus.step = _plus_step_v2


# ── V-12: ghosts that read at feed scale ─────────────────────────────────────────
def _ghosts_v2(self, cv, L, t: float):
    if self.plan.get('kind') not in DP._GHOST_KINDS:
        return
    card_only = self.plan.get('kind') in DP._GHOST_CARD_KINDS
    for e in self.els:
        if e['t'] <= t:
            continue
        if card_only and not e['key'].startswith('card'):
            continue
        x0, y0, x1, y1 = e['rect']
        if x1 - x0 < 60 or y1 - y0 < 40:
            continue
        a = 0.34 + 0.05 * math.sin(t * 2.0 + x0)
        seg = 16.0
        x = x0 + 10
        while x < x1 - 10:
            L.line([(x, y0 + 4), (min(x + seg, x1 - 10), y0 + 4)], 'brass', width=3, a=a)
            L.line([(x, y1 - 4), (min(x + seg, x1 - 10), y1 - 4)], 'brass', width=3, a=a)
            x += seg + 12
        y = y0 + 10
        while y < y1 - 10:
            L.line([(x0 + 4, y), (x0 + 4, min(y + seg, y1 - 10))], 'brass', width=3, a=a)
            L.line([(x1 - 4, y), (x1 - 4, min(y + seg, y1 - 10))], 'brass', width=3, a=a)
            y += seg + 12


_orig_scene_draw_v2 = Scene.draw


def _scene_draw_v2(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = clamp01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u)
        cv.cam_dx, cv.cam_dy = 0.0, 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        x0 = max(40.0, self.ch.x - 150 * k)
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)
        L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    _ghosts_v2(self, cv, L, t)
    if self.ch is not None:
        self.ch.draw(L, claim_key='presenter')
    self.source(L, t)
    L.commit()


Scene.draw = _scene_draw_v2


# ── V-13: light sweep — half tint, narrower band, luma gate ──────────────────────
_YY2, _XX2 = np.mgrid[0:RU.H:2, 0:RU.W:2].astype(np.float32)
_TINT2 = np.array([233, 200, 120], dtype=np.float32) * 0.028


def _light_sweep_v2(img: Image.Image, t: float, period: float = 13.0) -> Image.Image:
    phase = (t % period) / period
    x0 = -400 + phase * (RU.W + 800) * 0.62
    band = np.exp(-((_XX2 - x0 + _YY2 * 0.35) / 240.0) ** 2)[..., None]
    band = np.repeat(np.repeat(band, 2, axis=0), 2, axis=1)
    arr = np.asarray(img).astype(np.float32)
    luma = arr.mean(axis=2, keepdims=True)
    gate = np.clip((200.0 - luma) / 60.0, 0.0, 1.0)
    arr += band * _TINT2[None, None, :] * gate
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


RU.light_sweep = _light_sweep_v2


# ── V-15: the row shiver uses its configured amplitude ───────────────────────────
def _rows_draw_shake_v2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    act = self.active(t)
    for i, (e, it) in enumerate(zip(self.els, p['items'])):
        lit = self.has_focus and i == act and t > 1.2
        shake = pulse(t, e.get('shake_t', -1.0), 0.5) * e.get('shake_amp', 6) if e.get('knock') else 0.0
        if shake:
            e = dict(e)
            r = e['rect']
            e['rect'] = (r[0] + shake, r[1], r[2] + shake, r[3])
        a = self.card(cv, L, e, t, fill='ivory', accent=tone_col(it.get('tone'), 'fill') if lit else None)
        if a <= 0:
            continue
        dim = 0.75 if (self.has_focus and i != act and t > 1.2) else 1.0
        with cv.container(e['key'], e['rect']):
            self.row(L, e, it, t, a * dim)
    if p.get('kicker_line'):
        k = ramp(t, self.els[-1]['t'] + 1.2, 0.6)
        if k > 0:
            self.text_block(L, BOARD_X0, BOARD_Y1, p['kicker_line'], 'ui', 600, 44, 'brass_hi',
                            BOARD_X1 - BOARD_X0, 1, 48, k)


RowsScene.draw_content = _rows_draw_shake_v2


# ── V-17: beat-engine walks stop ADJACENT to the active element ──────────────────
# The stock engine seeded _last_beat at 1.2, so the first fire landed at ~4.4 s and the
# walk slot landed at ~20.5 s — beyond most scene runs (walks almost never happened).
# v2 seeds at -2.0 (first fire at 1.2 s) and moves the walk slot to third and sixth:
# the figure stands beside the data from ~9 s, so palms and fists make contact.
_CYCLE_V2 = ('repulse', 'gesture', 'walk', 'look', 'gesture', 'walk')


def _beats_v4(self, t: float):
    ch = self.ch
    if ch is None or not self.els:
        return
    if t < 1.2:
        self._beat_i = 0
        self._last_beat = -2.0
        return
    if t - getattr(self, '_last_beat', -2.0) < RT.BEAT_GAP:
        return
    self._last_beat = float(t)
    act = self.els[self.active(t)]
    kind = _CYCLE_V2[getattr(self, '_beat_i', 0) % len(_CYCLE_V2)]
    self._beat_i = getattr(self, '_beat_i', 0) + 1
    if kind == 'repulse':
        if act['t'] <= t:
            act.setdefault('repulses', []).append(t)
            act['pop_t'] = t
    elif kind == 'gesture':
        if t - self.last_gesture > 2.3:
            again = dict(act, t=t + TAP_HIT, g=False)
            again['pop_t'] = act.get('pop_t', act['t'])
            self.interact(again)
    elif kind == 'look':
        others = [e for e in self.els if e is not act and e['t'] <= t]
        if others:
            e2 = others[(self._beat_i // 2) % len(others)]
            x0, y0, x1, y1 = e2['rect']
            ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
    elif kind == 'walk':
        x0 = act['rect'][0]
        # stand within reaching distance: shoulder (x0-173) can touch the element edge
        target = max(250.0, min(460.0, x0 - 220.0))
        if abs(ch.x - target) > 40:
            ch.walk_to(target, ch.t, 1.15)


RT._beats = _beats_v4


# ── V-18: data scenes show their first element within 2.2 s ──────────────────────
_scene_init_v2_prev = Scene.__init__


def _scene_init_v2(self, run, plan, label):
    _scene_init_v2_prev(self, run, plan, label)
    if plan.get('kind') in DATA_KINDS and self.els and self.els[0]['t'] > 2.4:
        self.els[0]['t'] = 2.2


Scene.__init__ = _scene_init_v2


# ── V-19: personnelBar prints its hero once ──────────────────────────────────────
def _personnel_bar_v2(run, p):
    return {'kind': 'stat', 'title': p.get('title'), 'source': p.get('source'),
            'hero': {'value': p['pctLabel'], 'tone': 'gold'},
            'label': 'of the operating budget is people', 'kicker_line': None,
            'bar': {'pct': p['pct'], 'label': '  ·  '.join(p['items']), 'pct_label': f"{p['pct']}%",
                    'tone': 'gold'}}


AD.HANDLERS['personnelBar'] = _personnel_bar_v2


# ── V-20: ring-fence — structure under text, rails outside the text band ─────────
def _ring_draw_v2(self, cv, L, t: float):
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
            L.line([(px, iy0 + 6), (px, iy1 - 6)], 'brass', width=5, a=0.5 * sa)
        for yy in (iy0 + (iy1 - iy0) * 0.16, iy0 + (iy1 - iy0) * 0.84):
            L.line([(ix0, yy), (ix1, yy)], 'brass', width=3, a=0.35 * sa)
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


RingScene.draw_content = _ring_draw_v2

_prev_ring_tick_v2 = RingScene.tick


def _ring_tick_v2(self, t: float):
    had = getattr(self, '_seam', False)
    _prev_ring_tick_v2(self, t)
    if getattr(self, '_seam', False) and not had:      # route the seam fist through the event log
        self.events.append((self.run.start + t, 'tap'))
        x0, y0, x1, y1 = self.box
        self._seam_el = {'key': 'seam', 'rect': (x1 - 40, y1 - 40, x1 + 40, y1 + 40), 't': t,
                         'pop_t': t, 'mode': 'touch', 'tip': (x1, y1), 'g': True, 'hand': 0}


RingScene.tick = _ring_tick_v2


# ── V-21: tradeoff rows in neutral ink ───────────────────────────────────────────
def _tradeoffs_v2(run, p):
    items = [dict(it, tone=None) for it in p['items']]
    return {'kind': 'rows', 'title': p.get('title'), 'kicker_line': p.get('kicker'), 'items': items}


AD.HANDLERS['tradeoffList'] = _tradeoffs_v2
