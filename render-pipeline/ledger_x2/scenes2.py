"""ledger_x2.scenes2 — the remaining per-scene fixes (density, physics, props, cards)."""
from __future__ import annotations

import math

from ledger.style import clamp01, ease_in_out, ease_out_back, ease_out_cubic, fit_size, font, ramp, text_width, wrap
from ledger.character import TAP_HIT
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, pop_k, tone_col)
from ledger.scenes_a import (BarsScene, GridScene, RowsScene, StatScene, TimelineScene, VersusScene,
                             ZonesScene, one_line)
from ledger.scenes_b import (BalanceScene, ChapterCard, EndScene, MythScene, NetworkScene, RingScene,
                             ScatterScene)
from ledger_premium.upgrades import ArchivistPlus
from ledger import render as R
import ledger_upgrade.production as PR
from ledger_upgrade.fixes import fit_lines

REACT_FACE = {'slam': 'stern', 'nod': 'happy', 'recoil': 'concerned', 'shrug': 'concerned'}

# ── F09/U12: versus — one shared plate, VS lands with weight ────────────────────
def _versus_draw_x2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    py1 = self.py1
    pa = ramp(t, self.els[0]['t'] - 0.15, 0.5)
    if pa > 0:                                    # U12: one plate ties the pair together
        L.rrect(BOARD_X0 - 26, BOARD_Y0 - 18, BOARD_X1 + 10, py1 + 18, 22, fill='ink', a=0.32 * pa)
        L.rrect(BOARD_X0 - 26, BOARD_Y0 - 18, BOARD_X1 + 10, BOARD_Y0 - 12, 22, fill='brass', a=0.5 * pa)
    u = clamp01((t - self.els[1]['t']) / 0.5)
    vs_k = 72 * (0.86 + 0.14 * ease_out_back(u, 1.3)) if u > 0 else 0.0
    if vs_k > 0:
        L.text(1182, 420, 'VS', 'display', 700, int(vs_k), 'brass', anchor='mm',
               a=ramp(t, self.els[1]['t'], 0.4), key='vs')
    for e, side in zip(self.els[:2], (p['left'], p['right'])):
        self.panel(cv, L, e, side, t)
    if p.get('verdict'):
        e = self.els[2]
        a = ramp(t, e['t'] - 0.2, 0.5)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            cv.claim(e['key'], e['rect'])
            L.rrect(x0, y0, x1, y1, 16, fill='brass', a=a)
            self.ripple(L, e, t, color='ivory')
            with cv.container(e['key'], e['rect']):
                lines = p['verdict'] if isinstance(p['verdict'], list) else [p['verdict']]
                for j, ln in enumerate(lines[:2]):
                    yb = (y0 + y1) / 2 + 14 if len(lines) == 1 else y0 + 34 + j * 42
                    self.text_block(L, x0 + 40, yb, ln, 'ui', 800, 40, 'navy3', x1 - x0 - 80, 1, 44, a)


VersusScene.draw_content = _versus_draw_x2

# ── F10/U12: zones — bigger cards, readable active state ────────────────────────
_prev_zones_build = ZonesScene.build


def _zones_build_x2(self):
    _prev_zones_build(self)
    for e in self.els:
        x0, _y0, x1, _y1 = e['rect']
        e['rect'] = (x0, 366.0, x1, 508.0)


ZonesScene.build = _zones_build_x2


def _zones_draw_x2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    act = self.active(t)
    for i, (e, z) in enumerate(zip(self.els, p['items'])):
        on = i == act and t > 1.0
        a = self.card(cv, L, e, t, fill='ivory', radius=14,
                      accent=tone_col(z.get('tone'), 'fill') if on else None)
        if a <= 0:
            continue
        x0, y0, x1, y1 = e['rect']
        L.rrect(x0, y0, x1, y1, 14, fill=tone_col(z.get('tone'), 'fill') if on else 'navy',
                a=a * (1.0 if on else 0.62))
        if on:
            L.rrect(x0, y0, x1, y1, 14, outline='brass_hi', width=4, a=a)
        L.text(x0 + 28, y0 - 20, z['label'].upper(), 'ui', 800, 44, 'ivory' if on else 'muted',
               a=a, max_w=(x1 - x0) - 56)
        with cv.container(e['key'], e['rect']):
            size, _ = fit_size(z['range'], 'display', 700, 72, (x1 - x0) - 40, floor=48)
            L.text((x0 + x1) / 2, y1 - 34, z['range'], 'display', 700, size, 'ivory', anchor='ms', a=a)
    ty = 578
    for i, (e, z) in enumerate(zip(self.els, p['items'])):
        a = ramp(t, e['t'] - 0.2, 0.45)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'] + ':note', (x0, 528, x1, BOARD_Y1)):
                self.text_block(L, (x0 + x1) / 2, ty, z.get('note', ''), 'ui', 600, 40,
                                'ivory' if i == act else 'muted', (x1 - x0) - 16, 3, 46, a, anchor='ms')
    L.rrect(BOARD_X0, 520, BOARD_X1, 524, 2, fill='ink_faint', a=0.7)


ZonesScene.draw_content = _zones_draw_x2

# ── F11/U12: bessemer — one era never spans the full board ──────────────────────
_prev_timeline_build = TimelineScene.build


def _timeline_build_x2(self):
    _prev_timeline_build(self)
    items = self.plan.get('items', [])
    if len(items) == 1 and self.els:
        x0, y0, x1, y1 = self.els[0]['rect']
        w = min(620.0, x1 - x0)
        self.els[0]['rect'] = (BOARD_X0, y0, BOARD_X0 + w, y1)


TimelineScene.build = _timeline_build_x2

# ── S10: hands that ride data (bar tops) never tow the aim rod; other follows
#        keep the landing-arc grammar by clearing the hint on every follow ──────
_prev_follow_x2 = Scene.follow


def _follow_x2(self, key, hand, pose, target, t):
    _prev_follow_x2(self, key, hand, pose, target, t)
    if self.ch is not None:
        self.ch.hands[hand].follow_hint = key.startswith('bar')


Scene.follow = _follow_x2

# ── F12: network — hub breathes, the hand rides the rim ─────────────────────────
_prev_network_build = NetworkScene.build


def _network_build_x2(self):
    _prev_network_build(self)

    def rim(t, sc=self):
        if t < sc.els[0]['t'] - TAP_HIT - 0.2:
            return None
        hx, hy, hr = sc.hub
        ang = -0.62 + 0.30 * math.sin(t * 0.85)
        return (hx + math.cos(ang) * (hr + 2), hy + math.sin(ang) * (hr + 2))

    self.followers.append(('hubrim', 0, 'hold', rim))


NetworkScene.build = _network_build_x2

_prev_network_draw = NetworkScene.draw_content


def _network_draw_x2(self, cv, L, t: float):
    _prev_network_draw(self, cv, L, t)
    hx, hy, hr = self.hub
    hub = self.els[0]
    if t >= hub['t']:
        r = hr * (1.0 + 0.03 * math.sin(t * 2.1))    # F12: the hub breathes under the palm
        L.circle(hx, hy, r + 7, outline='brass_hi', width=6, a=0.62)


NetworkScene.draw_content = _network_draw_x2

# ── F14: balance — final tilt matches the narration, verdicts in brass ──────────
def _ang_x2(self, t: float) -> float:
    ts = [e['t'] for e in self.els]
    a = -0.18 * ease_out_back(clamp01((t - ts[0] - 0.4) / 1.2))     # the office cost lands heavy
    if len(self.vt) > 1:
        a += 0.10 * ease_out_back(clamp01((t - self.vt[1] - 0.2) / 1.2))   # the tax chip dips in
        a -= 0.26 * ease_out_back(clamp01((t - self.vt[1] - 1.3) / 1.2))   # at $50M the cost wins
    return max(-0.36, min(0.20, a))


BalanceScene.ang = _ang_x2


def _balance_draw_x2(self, cv, L, t: float):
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
        a2 = ramp(t, e['t'], 0.5)
        if a2 <= 0:
            continue
        L.line([(ex - 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
        L.line([(ex + 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
        plate_y1 = ey + 150
        L.rrect(ex - 110, ey + 120, ex + 110, plate_y1, 14, fill=tone_col(p[side].get('tone'), 'fill'), a=k)
        d = p[side]
        cv.claim(e['key'], (ex - 110, plate_y1 + 6, ex + 110, plate_y1 + 152))
        with cv.container(e['key'], (ex - 110, plate_y1 + 6, ex + 110, plate_y1 + 152)):
            lsize = 30                                 # wrapped pan labels (final-layer logic)
            ls = wrap(d['label'].upper(), font('ui', 700, lsize), 204, 2)
            while lsize > 22 and (len(ls) > 2 or max(text_width(x, font('ui', 700, lsize)) for x in ls) > 204):
                lsize -= 2
                ls = wrap(d['label'].upper(), font('ui', 700, lsize), 204, 2)
            for j, ln in enumerate(ls[:2]):
                yb = plate_y1 + 32 + j * (lsize * 0.95) if len(ls) > 1 else plate_y1 + 40
                L.text(ex, yb, ln, 'ui', 700, lsize, 'ivory', anchor='ms', a=a2)
            size, _ = fit_size(d['value'], 'display', 700, 68, 216, floor=40)
            L.text(ex, plate_y1 + 128, d['value'], 'display', 700, size,
                   tone_col(d.get('tone'), 'wall'), anchor='ms', a=a2)
    if p.get('verdict'):
        for i, v in enumerate(p['verdict']):
            a3 = ramp(t, self.vt[i] - 0.2, 0.5)
            if a3 > 0:
                x0 = BOARD_X0 if i == 0 else 1220.0
                x1 = 1120.0 if i == 0 else BOARD_X1
                cv.claim(f'verdict{i}', (x0, 724.0, x1, 786.0))
                L.rrect(x0, 724, x1, 786, 16, fill='navy', outline='brass', width=5, a=a3)
                with cv.container(f'verdict{i}', (x0, 724.0, x1, 786.0)):
                    s1, _ = one_line(v['text'], 'ui', 800, 44, x1 - x0 - 48)
                    L.text((x0 + x1) / 2, 762, v['text'], 'ui', 800, s1, 'ivory', anchor='ms', a=a3)
    if self.ch is not None and t >= self.els[0]['t'] - TAP_HIT - 0.2:
        self.follow('pan', 0, 'hold', (lx - 70, ly + 128), t)


BalanceScene.draw_content = _balance_draw_x2

# ── S11/F13: scatter — connectors only to the landed centre ─────────────────────
def _scatter_draw_x2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    n = len(p['items'])
    cx, cy = 1172, 460
    centre_a = ramp(t, self.els[n]['t'], 0.5)
    bx0, by0, bx1, by1 = self.els[n]['rect']
    bcx, bcy = (bx0 + bx1) / 2, (by0 + by1) / 2
    for e, s in zip(self.els[:n], p['items']):
        a = self.card(cv, L, e, t, fill='ivory', radius=16)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            dx, dy = bcx - mx, bcy - my
            dd = math.hypot(dx, dy) or 1e-6
            ts = []
            if abs(dx) > 1e-6:
                ts.append((x1 - mx) / dx if dx > 0 else (x0 - mx) / dx)
            if abs(dy) > 1e-6:
                ts.append((y1 - my) / dy if dy > 0 else (y0 - my) / dy)
            tt = max(0.0, min(ts)) if ts else 0.0
            ex, ey = mx + dx * tt, my + dy * tt
            if centre_a > 0:                      # S11: wires land WITH the centre
                L.line([(ex, ey), (bcx - dx / dd * 12, bcy - dy / dd * 12)],
                       'down_hi', width=4, a=0.55 * min(a, centre_a))
            with cv.container(e['key'], e['rect']):
                L.text(mx, my + 16, s['title'], 'ui', 800, 44, 'ink2', anchor='mm', a=a)
    e = self.els[n]
    a = ramp(t, e['t'], 0.5)
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        cv.claim(e['key'], e['rect'])
        L.rrect(x0, y0, x1, y1, 18, fill='navy3', outline='brass', width=5, a=a)
        with cv.container(e['key'], e['rect']):
            _cs = 48
            while len(wrap(p['centre'], font('ui', 800, _cs), x1 - x0 - 60)) > 2 and _cs > 28:
                _cs -= 2
            _clines = wrap(p['centre'], font('ui', 800, _cs), x1 - x0 - 60)
            for j, ln in enumerate(_clines[:3]):
                L.text(cx, cy + 17 - 26 + j * (_cs + 10), ln, 'ui', 800, _cs, 'ivory', anchor='mm', a=a)
    e = self.els[n + 1]
    a = self.card(cv, L, e, t, fill='down', radius=16)
    if a > 0:
        with cv.container(e['key'], e['rect']):
            s1, _ = one_line(p['drag'], 'ui', 800, 56, BOARD_X1 - BOARD_X0 - 60)
            L.text(BOARD_X0 + 40, 760, p['drag'], 'ui', 800, s1, 'ivory', a=a)


ScatterScene.draw_content = _scatter_draw_x2

# ── F06: grid — connectors only to landed tiles ─────────────────────────────────
def _grid_draw_x2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    tiles = self.els[1:] if self.root else self.els
    if self.root is not None:
        e = self.root
        a = self.card(cv, L, e, t, fill='navy', radius=16, accent='brass')
        if a > 0:
            with cv.container(e['key'], e['rect']):
                x0, y0, x1, y1 = e['rect']
                L.text(x0 + 44, (y0 + y1) / 2 + 17, p['root'], 'ui', 800, 48, 'ivory', a=a, max_w=x1 - x0 - 88)
    if self.root is not None:
        ry = BOARD_Y0 + 84
        xs = self.cols
        col_landed = [any(te['t'] <= t and abs(te['rect'][0] + (te['rect'][2] - te['rect'][0]) / 2 - x) < 8
                          for te in tiles) for x in xs]
        k = ramp(t, self.root['t'] + 0.5, 0.6)
        L.line([(BOARD_X0 + (BOARD_X1 - BOARD_X0) / 2, ry), (BOARD_X0 + (BOARD_X1 - BOARD_X0) / 2, ry + 20)],
               'ink_faint', width=4, a=0.8 * k)
        if all(col_landed):
            L.line([(xs[0], ry + 20), (xs[1], ry + 20)], 'ink_faint', width=4, a=0.8 * k)
        for x, landed in zip(xs, col_landed):
            if landed:
                L.line([(x, ry + 20), (x, BOARD_Y0 + 124)], 'ink_faint', width=4, a=0.8 * k)
    items = p['items']
    for i, (e, it) in enumerate(zip(tiles, items)):
        a = self.card(cv, L, e, t, fill='ivory')
        if a <= 0:
            continue
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            if self.root:
                L.rrect(x0 + 40, y0 + 36, x0 + 76, y0 + 72, 8, fill='brass', a=a)
                s1, _ = one_line(it['title'], 'display', 700, 56, x1 - x0 - 150)
                L.text(x0 + 100, y0 + 62, it['title'], 'display', 700, s1, 'ink2', a=a)
                if it.get('sub'):
                    self.text_block(L, x0 + 100, y0 + 126, it['sub'], 'ui', 500, 40, 'ink_soft',
                                    x1 - x0 - 150, 2, 46, a)
                continue
            L.text(x0 + 44, y0 + 60, it.get('n', ''), 'ui', 800, 44, tone_col(it.get('tone')), a=a)
            s1, _ = one_line(it['title'], 'display', 700, 56, x1 - x0 - 88)
            L.text(x0 + 44, y0 + 136, it['title'], 'display', 700, s1, 'ink2', a=a)
            self.text_block(L, x0 + 44, y0 + 194, it.get('sub', ''), 'ui', 600, 44, 'ink_soft',
                            x1 - x0 - 88, 2, 50, a)


GridScene.draw_content = _grid_draw_x2

# ── F16: myth — content-fit card, cleaner strike, the figure reacts ─────────────
_prev_myth_build = MythScene.build


def _myth_build_x2(self):
    _prev_myth_build(self)
    m = self.els[0]
    x0, y0, x1, _y1 = m['rect']
    m['rect'] = (x0, y0, x1, y0 + 132)               # content-fit: no empty ivory band
    for i, s in enumerate(self.els[1:]):
        sx0, sy0, sx1, sy1 = s['rect']
        s['rect'] = (sx0, y0 + 148 + i * 84, sx1, y0 + 224 + i * 84)


MythScene.build = _myth_build_x2

_prev_myth_tick = MythScene.tick


def _myth_tick_x2(self, t: float):
    _prev_myth_tick(self, t)
    if self.ch is None:
        return
    for i, s in enumerate(self.els[1:]):
        if s['t'] <= t < s['t'] + 0.5 and getattr(self, '_looked_i', -1) != i:
            self._looked_i = i
            x0, y0, x1, y1 = s['rect']
            self.ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
            if i == 0:
                self.ch.react('recoil', self.ch.t)


MythScene.tick = _myth_tick_x2

_prev_myth_draw = MythScene.draw_content


def _myth_draw_x2(self, cv, L, t: float):
    p = self.plan
    org = p.get('origin')
    p['origin'] = None                    # suppress pro's y1-14 placement (fits badly now)
    _prev_myth_draw(self, cv, L, t)
    p['origin'] = org
    m = self.els[0]
    if org and t >= m['t'] + 1.2:
        x0, y0, x1, y1 = m['rect']
        osz = 36
        while osz > 26 and text_width(org, font('ui', 600, osz)) > x1 - x0 - 80:
            osz -= 2
        with cv.container('myth', m['rect']):   # card's own key: children exempt from the card claim
            L.text(x0 + 40, y0 + 118, org, 'ui', 600, osz, 'ink_soft',
                   a=ramp(t, m['t'] + 1.2, 0.6), max_w=x1 - x0 - 80)


MythScene.draw_content = _myth_draw_x2

# ── F15: ring — posts read earlier and brighter ─────────────────────────────────
_prev_ring_draw = RingScene.draw_content


def _ring_draw_x2(self, cv, L, t: float):
    _prev_ring_draw(self, cv, L, t)
    u = self.u(t)
    if u >= 0.75:
        x0, y0, x1, y1 = self.box
        ix0, iy0, ix1, iy1 = x0 + 10, y0 + 10, x1 - 10, y1 - 10
        sa = ramp(t, self.els[0]['t'] if self.els else 1.0, 0.5)
        # S-13: perimeter pickets — a fence around the deal, not a grid inside it
        for i in range(9):
            px = ix0 + (ix1 - ix0) * i / 8
            L.line([(px, iy0 + 2), (px, iy0 + 26)], 'brass_hi', width=7, a=0.85 * sa)
            L.line([(px, iy1 - 26), (px, iy1 - 2)], 'brass_hi', width=7, a=0.85 * sa)
        for j in range(4):
            py = iy0 + 26 + (iy1 - iy0 - 52) * j / 3
            L.line([(ix0 + 2, py), (ix0 + 26, py)], 'brass_hi', width=7, a=0.85 * sa)
            L.line([(ix1 - 26, py), (ix1 - 2, py)], 'brass_hi', width=7, a=0.85 * sa)


RingScene.draw_content = _ring_draw_x2

# ── F18: end card — WATCH NEXT at 1.4 s ─────────────────────────────────────────
_prev_end_build = EndScene.build


def _end_build_x2(self):
    _prev_end_build(self)
    self.next['t'] = 1.4


EndScene.build = _end_build_x2

# ── F19: chapter card — numeral legible, dots gone, strap 44 px ─────────────────
def _chapter_draw_x2(self, cv, t_abs: float):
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
    L.text(BOARD_X1, 300, f"{self.card['index']:02d}", 'ui', 800, 220, 'ink_soft', anchor='rs', a=k)
    L.text(660, 400, f"CHAPTER {self.card['index']} OF 9", 'ui', 800, 40, 'brass_hi', a=k)
    size, lines = fit_size(self.card['title'], 'display', 700, 108, BOARD_X1 - 660, floor=84)
    k2 = ramp(t, 0.35, 0.7)
    for j, ln in enumerate(lines[:2]):
        L.text(660, 490 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
    ry = 490 + len(lines[:2]) * (size + 14) - 34
    L.rrect(660, ry, 660 + 260 * ease_out_cubic(clamp01((t - 0.7) / 0.6)), ry + 8, 4, fill='brass')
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
        ks = ramp(t, 0.5, 0.6)
        if ks > 0:
            s1, _ = one_line(strap, 'ui', 700, 44, BOARD_X1 - 694, floor=30)
            L.rrect(660, 736, 676, 792, 3, fill='brass', a=ks)
            L.text(694, 778, strap, 'ui', 700, s1, 'muted', a=ks, max_w=BOARD_X1 - 694)
    L.commit()
    cv.frame.alpha_composite(self.grain)


ChapterCard.draw = _chapter_draw_x2

# ── F01/F20: open-0 — label lands early, the grab stays off the glyph ───────────
_prev_stat_build = StatScene.build


def _stat_build_x2(self):
    _prev_stat_build(self)
    if self.run.beats[0]['id'] == 'open-0' and len(self.els) > 1:
        self.els[1]['t'] = max(1.8, self.els[0]['t'] + 0.6)


StatScene.build = _stat_build_x2

_prev_stat_tick = StatScene.tick


def _stat_tick_x2(self, t: float):
    if self.run.beats[0]['id'] == 'open-0' and not getattr(self, '_x2_grab', False) and t >= 3.4:
        self._x2_grab = True
        self._grabbed = True                       # pre-empt the production verb
        self._grabbed_v2 = True                    # pre-empt the director_v2 verb
        self.ch.walk_to(314.0, self.ch.t, 1.1)
        hero = self.els[0]
        again = dict(hero, t=self.ch.t + 1.0 + TAP_HIT, g=False, pose='hold')
        self.interact(again, pose='hold', target=(560.0, 400.0), stop=34)
        hero['pop_t'] = self.ch.t + 1.0 + TAP_HIT
        self.ch.look_at(690, 380)
    _prev_stat_tick(self, t)


StatScene.tick = _stat_tick_x2
