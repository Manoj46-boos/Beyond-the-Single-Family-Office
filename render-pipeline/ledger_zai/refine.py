"""ledger_zai.refine — remaining audit fixes + the three R-13 diagrams.

Imported after ledger_zai.patches (wins over it).
Fixes: F-14 rows content-fit width, F-16 network spacing, F-17 myth strike fan,
F-18 versus content-height, F-19 zones spread, R-13 diagrams
(ch2 money-flow, ch5 deal-structure, ch6 returns ladder — script data only).
"""
from __future__ import annotations

import math

import ledger.scenes as SC
from ledger.scenes import Scene, FPS, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, GROUND
from ledger.scenes_a import RowsScene, StatScene, VersusScene, ZonesScene, one_line, joined
from ledger.scenes_b import ChapterCard, MythScene, NetworkScene, RingScene, ScatterScene
from ledger.style import clamp01, ease_out_cubic, fit_size, font, ramp, text_width, wrap
from ledger_upgrade.fixes import fit_lines
import ledger_director.patches as DP

print('ledger_zai.refine applied')

DIAGRAM_BEATS = {'ch2-7': 'flow', 'ch5-2': 'spv', 'ch6-5': 'ladder'}


def _diagram_t0(self) -> float:
    return max(e['t'] for e in self.els) + 0.9


# ── F-14: rows hug their content — no half-empty full-width bars ─────────────
_orig_rows_build = RowsScene.build


def _rows_build_z(self):
    _orig_rows_build(self)
    items = self.plan.get('items', [])
    # smallest uniform width where EVERY row's text fits (titles may wrap to 2 lines,
    # matching the draw's fit_lines allowance; value rows keep their value column)
    need = 0.0
    for it in items:
        chrome = 44.0 + (124.0 if it.get('n') else 0.0)
        value = it.get('value')
        vw = text_width(value, font('display', 700, 56)) + 56 if value else 0.0
        main = it.get('title') or it.get('text') or ''
        tw = text_width(main, font('ui', 800, 48))
        if value:
            s1, _ = one_line(main, 'ui', 800, 48, 10000)
            w_min = chrome + vw + text_width(main, font('ui', 800, s1)) + 88.0
        elif tw > 560.0:
            w_min = chrome + vw + tw / 2.0 + 120.0       # the draw wraps the title to 2 lines
        else:
            w_min = chrome + vw + tw + 88.0
        detail = joined(it.get('lines') or ([it['note']] if it.get('note') else []))
        if detail:
            d1, _ = one_line(detail, 'ui', 500, 44, 10000)
            dw = text_width(detail, font('ui', 500, d1))
            w_min = max(w_min, chrome + vw + dw + 88.0)
        need = max(need, w_min)
    row_w = max(760.0, min(1224.0, need))
    if row_w < 1220.0:
        for e in self.els:
            x0, y0, x1, y1 = e['rect']
            e['rect'] = (x0, y0, x0 + row_w, y1)


RowsScene.build = _rows_build_z

# ── F-18: versus panels sized from their content ─────────────────────────────
_orig_versus_build = VersusScene.build


def _versus_build_z(self):
    _orig_versus_build(self)
    p = self.plan
    need = 0.0
    for e, side in zip(self.els[:2], (p.get('left', {}), p.get('right', {}))):
        x0, y0, x1, _y1 = e['rect']
        h = 160.0
        if side.get('sub'):
            n_sub = len(wrap(side['sub'], font('ui', 600, 40), x1 - x0 - 88))
            h = 136.0 + min(n_sub, 3) * 46.0 + 30.0
        ty = y0 + (240.0 if side.get('sub') else 160.0)
        for it in side.get('items', [])[:4]:
            ty += 58.0 if text_width(it, font('ui', 600, 44)) <= x1 - x0 - 130 else 104.0
        need = max(need, (ty - y0) + 40.0)
    base_py1 = 690.0 if p.get('verdict') else BOARD_Y1
    if need > 0:
        py1 = min(base_py1, BOARD_Y0 + max(300.0, need))
        self.py1 = py1
        for e in self.els[:2]:
            x0, y0, x1, _y1 = e['rect']
            e['rect'] = (x0, y0, x1, py1)


VersusScene.build = _versus_build_z

# ── F-19: zones spread over the board ────────────────────────────────────────
_orig_zones_build = ZonesScene.build


def _zones_build_z(self):
    _orig_zones_build(self)
    for e in self.els:
        x0, _y0, x1, _y1 = e['rect']
        e['rect'] = (x0, 300.0, x1, 520.0)


ZonesScene.build = _zones_build_z

_orig_zones_draw = ZonesScene.draw_content


def _zones_draw_z(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    act = self.active(t)
    for i, (e, z) in enumerate(zip(self.els, p['items'])):
        a = self.card(cv, L, e, t, fill='ivory', radius=14)
        if a <= 0:
            continue
        x0, y0, x1, y1 = e['rect']
        on = i == act
        L.rrect(x0, y0, x1, y1, 14, fill=SC.tone_col(z.get('tone'), 'fill') if on else 'navy', a=a * (1 if on else 0.6))
        L.text(x0 + 28, y0 - 24, z['label'].upper(), 'ui', 800, 44, 'ivory' if on else 'muted', a=a, max_w=self.zw - 56)
        with cv.container(e['key'], e['rect']):
            size, _ = fit_size(z['range'], 'display', 700, 84, x1 - x0 - 40, floor=44)
            L.text((x0 + x1) / 2, y0 + 128, z['range'], 'display', 700, size, 'ivory', anchor='mm', a=a)
            L.rrect(x0 + 44, y1 - 60, x1 - 44, y1 - 56, 2, fill='ivory3', a=0.7 * a)
    L.rrect(BOARD_X0, 534, BOARD_X1, 538, 2, fill='ink_faint', a=0.7)
    ty = 578
    for i, (e, z) in enumerate(zip(self.els, p['items'])):
        a = ramp(t, e['t'] - 0.2, 0.45)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'] + ':note', (x0, 540, x1, BOARD_Y1)):
                self.text_block(L, (x0 + x1) / 2, ty, z.get('note', ''), 'ui', 600, 40,
                                'ivory' if i == act else 'muted', x1 - x0 - 16, 3, 46, a, anchor='ms')


ZonesScene.draw_content = _zones_draw_z

# ── F-16: network — hub sub-line and software plate get clean air ────────────
_orig_net_build = NetworkScene.build


def _net_build_z(self):
    _orig_net_build(self)
    self.soft_rect = (BOARD_X0, 692.0, 1000.0, 806.0)


NetworkScene.build = _net_build_z

_orig_net_draw = NetworkScene.draw_content


def _net_draw_z(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    hx, hy, hr = self.hub
    hub = self.els[0]
    a = ramp(t, hub['t'] - 0.2, 0.4)
    if a > 0:
        L.circle(hx, hy, hr * SC.pop_k(t, hub['t']), fill='brass', a=a)
        with cv.container('hub', hub['rect']):
            _hs = 40                                   # shrink to fit: never ellipsise the hub label
            while _hs > 30:
                _hlines = wrap(p['hub'], font('ui', 800, _hs), 2 * hr - 24, 2)
                if all(text_width(ln, font('ui', 800, _hs)) <= 2 * hr - 24 for ln in _hlines):
                    break
                _hs -= 2
            _hlines = wrap(p['hub'], font('ui', 800, _hs), 2 * hr - 24, 2)
            y0l = hy - (len(_hlines) - 1) * 22
            for j, ln in enumerate(_hlines[:2]):
                L.text(hx, y0l + j * (_hs + 4), ln, 'ui', 800, _hs, 'navy3', anchor='mm', a=a)
        if p.get('hub_sub'):
            L.text(BOARD_X0, hy + hr + 36, p['hub_sub'], 'ui', 600, 40, 'muted', a=a, max_w=500)
        self.ripple(L, hub, t)
    for i, (e, s) in enumerate(zip(self.els[1:], p['items'])):
        x, y = self.sat_pos[i]
        k = ramp(t, e['t'], 0.45)
        if k <= 0:
            continue
        dx, dy = x - hx, y - hy
        d = math.hypot(dx, dy)
        L.line([(hx + dx / d * hr, hy + dy / d * hr), (x - dx / d * 138 * k, y - dy / d * 138 * k)], 'brass_hi', width=6, a=k)
        L.circle(x, y, 138 * SC.pop_k(t, e['t']), fill='ivory', a=k)
        with cv.container(e['key'], e['rect']):
            lines = wrap(s['title'], font('ui', 800, 40), 244, 2)
            y0l = y - (len(lines) - 1) * 22
            for j, ln in enumerate(lines):
                L.text(x, y0l + j * 44, SC.ellipsize(ln, font('ui', 800, 40), 244), 'ui', 800, 40, 'ink2', anchor='mm', a=k)
    a = ramp(t, self.soft_t, 0.5)
    if a > 0 and p.get('software'):
        x0, y0, x1, y1 = self.soft_rect
        cv.claim('soft', self.soft_rect)
        L.rrect(x0, y0, x1, y1, 16, fill='navy', outline='ink_faint', width=3, a=a)
        with cv.container('soft', self.soft_rect):
            self.text_block(L, x0 + 32, y0 + 32, p.get('software_label', ''), 'ui', 800, 40, 'brass_hi', x1 - x0 - 64, 1, 46, a)
            self.text_block(L, x0 + 32, y0 + 70, '  ·  '.join(p['software']), 'ui', 600, 40, 'ivory', x1 - x0 - 64, 2, 44, a)


NetworkScene.draw_content = _net_draw_z

# ── F-17: myth strikes fan across the card ───────────────────────────────────
_orig_myth_draw = MythScene.draw_content


def _myth_draw_z(self, cv, L, t: float):
    p = self.plan
    m = self.els[0]
    shake = SC.pulse(t, m['t'] + 0.3, 0.5) * 8
    a = self.card(cv, L, m, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = m['rect']
        with cv.container(m['key'], m['rect']):
            s1, _ = one_line(p['myth'], 'display', 700, 64, x1 - x0 - 80)
            myth = p['myth'] if text_width(p['myth'], font('display', 700, s1)) <= x1 - x0 - 40 \
                else SC.ellipsize(p['myth'], font('display', 700, s1), x1 - x0 - 40)
            L.text((x0 + x1) / 2 + shake, y0 + 80, myth, 'display', 700, s1, 'ink2', anchor='ms', a=a)
            if p.get('origin'):
                L.text(x0 + 40, y1 - 14, p['origin'], 'ui', 600, 40, 'ink_soft', a=ramp(t, m['t'] + 1.0, 0.6), max_w=x1 - x0 - 80)
            n_st = len(self.els[1:])
            for i, s in enumerate(self.els[1:]):
                if t > s['t']:
                    k = ramp(t, s['t'], 0.35)
                    u = i / max(1, n_st - 1)
                    y = y0 + 96 + u * (y1 - y0 - 150)                 # strike the HEADLINE band
                    x0s = x0 + 46 + i * 38
                    slope = (20.0, -16.0, 10.0)[i % 3]
                    x_end = min(x0s + (x1 - x0 - 170) * k, x1 - 70)   # never past the card edge
                    y_end = max(y0 + 30, min(y1 - 26, y - slope * 0.4))
                    L.line([(x0s, max(y0 + 26, min(y1 - 20, y + slope))), (x_end, y_end)], 'down', width=12, a=0.85)
    for i, (e, s) in enumerate(zip(self.els[1:], p['items'])):
        a = self.card(cv, L, e, t, fill='navy', radius=16)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            kk = SC.pop_k(t, e['t'])
            cx = x0 + 62
            with cv.container(e['key'], e['rect']):
                L.circle(cx, (y0 + y1) / 2, 28, fill='down', a=a)
                L.line([(cx - 11 * kk, (y0 + y1) / 2 - 11), (cx + 11 * kk, (y0 + y1) / 2 + 11)], 'ivory', width=6, a=a)
                L.line([(cx - 11 * kk, (y0 + y1) / 2 + 11), (cx + 11 * kk, (y0 + y1) / 2 - 11)], 'ivory', width=6, a=a)
                s1, _ = one_line(s['text'], 'ui', 600, 44, x1 - x0 - 140)
                L.text(x0 + 112, (y0 + y1) / 2 + 16, s['text'], 'ui', 600, s1, 'ivory', a=a)
    a = ramp(t, self.verdict_t, 0.6)
    if a > 0 and p.get('verdict'):
        L.text(BOARD_X0, BOARD_Y1 - 4, p['verdict'], 'ui', 800, 48, 'brass_hi', a=a, max_w=BOARD_X1 - BOARD_X0)


MythScene.draw_content = _myth_draw_z

# ── R-13 stage adjustments: scatter bottom band + ring right column ──────────
_orig_scatter_build = ScatterScene.build


def _scatter_build_z(self):
    _orig_scatter_build(self)
    boxes = [(BOARD_X0, BOARD_Y0, 880, 322), (1464, BOARD_Y0, BOARD_X1, 322),
             (BOARD_X0, 500, 880, 586), (1464, 500, BOARD_X1, 586)]
    for i, e in enumerate(self.els[:len(self.plan['items'])]):
        e['rect'] = boxes[i % 4]
    for e in self.els[len(self.plan['items']):]:
        if e['key'] == 'drag':
            continue
        e['rect'] = (960, 330, 1384, 490)          # centre chip sits higher, clear of the flow band


ScatterScene.build = _scatter_build_z

# scatter draw v3: the centre chip follows its RECT (the director's draw hardcoded
# cx,cy=1172,460, which left the second text line outside the moved chip)
def _scatter_draw_r2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    n = len(p['items'])
    e_c = self.els[n]
    cx = (e_c['rect'][0] + e_c['rect'][2]) / 2
    cy = (e_c['rect'][1] + e_c['rect'][3]) / 2
    for e, s in zip(self.els[:n], p['items']):
        a = self.card(cv, L, e, t, fill='ivory', radius=16)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            ex, ey = DP._edge_to(e['rect'], cx, cy)
            L.line([(ex, ey), (cx, cy)], 'down_hi', width=4, a=0.6 * ramp(t, e['t'] + 0.3, 0.6))
            with cv.container(e['key'], e['rect']):
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                L.text(mx, my + 16, s['title'], 'ui', 800, 44, 'ink2', anchor='mm', a=a)
    a = ramp(t, e_c['t'], 0.5)
    if a > 0:
        x0, y0, x1, y1 = e_c['rect']
        cv.claim(e_c['key'], e_c['rect'])
        L.rrect(x0, y0, x1, y1, 18, fill='navy3', outline='brass', width=5, a=a)
        with cv.container(e_c['key'], e_c['rect']):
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
    self.draw_diagram(cv, L, t)


ScatterScene.draw_content = _scatter_draw_r2

_orig_ring_build = RingScene.build


def _ring_build_z(self):
    _orig_ring_build(self)
    self.box = (620.0, 290.0, 1240.0, 560.0)
    self.ins_rect = (620.0, 340.0, 1240.0, 510.0)
    self.out_rect = (1300.0, 290.0, BOARD_X1, 372.0)
    self.cost_rect = (BOARD_X0, 600.0, 1240.0, 780.0)


RingScene.build = _ring_build_z


# ring draw v3: the costs line wraps inside the SHRUNKEN cost plate (the director's
# draw hardcoded the full board width, running under the deal-structure chain)
def _ring_draw_r2(self, cv, L, t: float):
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
            self.text_block(L, self.cost_rect[0], self.cost_rect[1] + 50, p['costs'], 'ui', 600, 44, 'muted',
                            self.cost_rect[2] - self.cost_rect[0], 2, 50, a)
            if p.get('kicker'):
                ks1, _ = one_line(p['kicker'], 'ui', 700, 44, self.cost_rect[2] - self.cost_rect[0], floor=32)
                L.text(self.cost_rect[0], self.cost_rect[3] - 24, p['kicker'], 'ui', 700, ks1, 'brass_hi',
                       a=ramp(t, self.costs_t + 1.4, 0.6), max_w=self.cost_rect[2] - self.cost_rect[0])
    se = getattr(self, '_seam_el', None)
    if se is not None:
        self.ripple(L, se, t)
    self.draw_diagram(cv, L, t)


RingScene.draw_content = _ring_draw_r2

# ── R-13: the three report-named diagrams (script data only) ─────────────────
def draw_diagram(self, cv, L, t: float):
    kind = DIAGRAM_BEATS.get(self.run.beats[0]['id'])
    if kind is None:
        return
    t0 = _diagram_t0(self)
    a = ramp(t, t0, 0.6)
    if a <= 0:
        return
    if kind == 'flow':
        p = self.plan
        rect = (BOARD_X0, 614.0, BOARD_X1, 672.0)
        cv.claim('diag_flow', rect)
        x0, y0, x1, y1 = rect
        cx = y0 + 29
        xx = x0 + 24
        for it in p['items']:
            nd = it['title']
            f = font('ui', 600, 40)
            w = text_width(nd, f) + 36
            L.rrect(xx, y0 + 4, xx + w, y1 - 4, 12, fill='navy3', outline='ink_faint', width=3, a=a)
            L.text(xx + 18, cx, nd, 'ui', 600, 40, 'ivory', anchor='lm', a=a)
            xx += w + 10
            L.line([(xx, cx), (xx + 16, cx)], 'brass_hi', width=4, a=a)
            xx += 26
        # the sink IS the drag bar right below: a brass arrow hands the flow to it
        L.poly([(xx - 6, y1 + 2), (xx - 26, y1 + 24), (xx + 14, y1 + 24)], fill='brass_hi', a=a)
    elif kind == 'spv':
        rect = (1300.0, 396.0, BOARD_X1, 780.0)
        cv.claim('diag_spv', rect)
        x0, y0, x1, y1 = rect
        cxm = (x0 + x1) / 2
        nodes = (('CO-INVESTORS', 'ivory'), ('THE SPV', 'gold'), ('THE ONE DEAL', 'ivory'))
        ny = (y0 + 52, (y0 + y1) / 2 - 18, y1 - 128)
        for j, (lab, tone) in enumerate(nodes):
            aa = a if j == 0 else ramp(t, t0 + 0.25 * j, 0.5)
            fill = 'brass' if tone == 'gold' else 'ivory'
            tcol = 'navy3' if tone == 'gold' else 'ink2'
            s_lab, _ = one_line(lab, 'ui', 800, 40, 200, floor=34)
            L.rrect(cxm - 108, ny[j] - 48, cxm + 108, ny[j] + 48, 16, fill=fill,
                    outline='rim' if tone == 'ivory' else None, width=3, a=aa)
            L.text(cxm, ny[j], lab, 'ui', 800, s_lab, tcol, anchor='mm', a=aa)
            if j < 2:
                aa2 = ramp(t, t0 + 0.25 * j + 0.15, 0.4)
                L.line([(cxm, ny[j] + 52), (cxm, ny[j + 1] - 52)], 'brass_hi', width=5, a=aa2)
                L.poly([(cxm - 12, ny[j + 1] - 56), (cxm + 12, ny[j + 1] - 56), (cxm, ny[j + 1] - 44)],
                       fill='brass_hi', a=aa2)
        L.text(cxm, y1 - 6, 'one line on the cap table', 'ui', 600, 40, 'ink_faint', anchor='ms', a=a)
    elif kind == 'ladder':
        card_bottom = max(e['rect'][3] for e in self.els) + 14
        rect = (BOARD_X0, card_bottom, BOARD_X1, 788.0)
        cv.claim('diag_ladder', rect)
        x0, y0, x1, y1 = rect
        base = y1 - 52                                   # bars end above their labels
        steps = (('+44%', 0.44, 'deals >$500M'), ('+40%', 0.40, 'exit value'), ('~2x', 1.0, 'IPO volume'))
        n = len(steps)
        bw = (x1 - x0 - 24 * (n - 1)) / n
        span = max(56.0, base - y0)
        for i, (big, h, lab) in enumerate(steps):
            sx0 = x0 + i * (bw + 24)
            hh = min(52.0 + span * h / 1.15, base - y0 - 8)
            aa = ramp(t, t0 + 0.3 * i, 0.5)
            col = 'up' if i < 2 else 'gold'
            L.rrect(sx0, base - hh, sx0 + bw, base, 8, fill=SC.tone_col(col, 'fill'), a=aa)
            if hh >= 66:
                L.text(sx0 + bw / 2, base - hh / 2, big, 'display', 700, 46, 'ivory', anchor='mm', a=aa)
            else:
                L.text(sx0 + bw / 2, base - hh - 12, big, 'display', 700, 46, SC.tone_col(col, 'wall'), anchor='ms', a=aa)
            L.text(sx0 + bw / 2, y1 - 6, lab, 'ui', 600, 40, 'ink_faint', anchor='ms', a=aa)


def _hook_diagram(cls):
    orig = cls.draw_content

    def wrapped(self, cv, L, t: float):
        orig(self, cv, L, t)
        self.draw_diagram(cv, L, t)
    cls.draw_diagram = draw_diagram
    cls.draw_content = wrapped


for _cls in (ScatterScene, RingScene, StatScene):
    _cls.draw_diagram = draw_diagram                    # scatter/ring call it inline
_hook_diagram(StatScene)                                # only stat needs the draw wrapper

# ── stat build refinements: hero rect hugs the drawn number (grab/camera follow
#    the ink, not empty wall) and ch6-5 cards give the ladder its band ──────────
_orig_stat_build = StatScene.build


def _stat_build_z(self):
    _orig_stat_build(self)
    beat = self.run.beats[0]['id']
    if not self.cards and self.els and 'hero' in self.plan:
        e = self.els[0]
        x0, y0, x1, y1 = e['rect']
        val = self.plan['hero']['value']
        size, _ = fit_size(val, 'display', 700, 220, x1 - x0, floor=96)
        w = text_width(val, font('display', 700, size))
        if w < (x1 - x0) - 24:
            hx = x0 + (x1 - x0 - w) / 2
            e['rect'] = (hx, y0, hx + w, y1)
    if beat == 'ch6-5':
        for e in self.els:                          # free the ladder band below the cards
            x0, y0, x1, _y1 = e['rect']
            e['rect'] = (x0, y0, x1, 620.0)


StatScene.build = _stat_build_z


StatScene.build = _stat_build_z

# ── F-12/Z-10: chapter card draw owned here — the pointing gesture flips to touch
#    INSIDE the frame, so the rod never renders even on the gesture frame ────────
def _card_draw_r2(self, cv, t_abs: float):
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
    L.text(BOARD_X1, 300, f"{self.card['index']:02d}", 'ui', 800, 220, 'navy', anchor='rs', a=k)
    L.text(660, 400, f"CHAPTER {self.card['index']} OF 9", 'ui', 800, 40, 'brass_hi', a=k)
    size, lines = fit_lines(self.card['title'], 'display', 700, 108, BOARD_X1 - 660, max_lines=2, floor=84)
    k2 = ramp(t, 0.35, 0.7)
    for j, ln in enumerate(lines[:2]):
        L.text(660, 490 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
    ry = 490 + len(lines[:2]) * (size + 14) - 34
    L.rrect(660, ry, 660 + 260 * ease_out_cubic(clamp01((t - 0.7) / 0.6)), ry + 8, 4, fill='brass')
    for j in range(3):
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
                self.ch.hands[0].mode = 'touch'       # finger points; the rod never draws
                self.events.append((self.start + 0.5 + 0.42, 'touch'))
        self._n = n
    self.ch.hands[0].mode = 'touch'
    self.ch.look_at(900, 520)
    self.ch.draw(L, claim_key='presenter')
    strap = getattr(self, 'strap', None)
    if strap:
        ks = ramp(t, 0.5, 0.6)
        if ks > 0:
            s1, _ = one_line(strap, 'ui', 700, 40, BOARD_X1 - 694, floor=26)
            L.rrect(660, 742, 676, 788, 3, fill='brass', a=ks)
            L.text(694, 776, strap, 'ui', 700, s1, 'ink_faint', a=ks, max_w=BOARD_X1 - 694)
    L.commit()
    cv.frame.alpha_composite(self.grain)


ChapterCard.draw = _card_draw_r2
