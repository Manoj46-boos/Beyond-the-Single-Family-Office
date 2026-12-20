"""Hard visual fixes for the render path: no truncated data, no overlapping text.

Every fix replaces one method on the repo's own scene classes (the same pattern
ledger_premium.scenes_fix uses), applied AFTER that module, so it wins.
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from ledger.scenes import (BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, SOURCE_Y, fit_size, font, pop_k, ramp,
                           text_width, tone_col, wrap)
from ledger.scenes_a import BarsScene, RowsScene, VersusScene, joined, one_line
from ledger.scenes_b import CurveScene, EndScene, MythScene
from ledger.style import clamp01, ease_out_back, ease_out_cubic, lerp

TRUNCATIONS: list[str] = []          # texts that could not fit even at the floor size


def fit_lines(text: str, family: str, weight: int, size: int, max_w: float, max_lines: int = 2,
              floor: int = 30) -> tuple[int, list[str]]:
    """Largest size >= floor whose FULL wrap fits max_w in <= max_lines lines. Never ellipsises."""
    for s in range(size, floor - 1, -2):
        f = font(family, weight, s)
        lines = wrap(text, f, max_w)
        if len(lines) <= max_lines:
            return s, lines
    f = font(family, weight, floor)
    lines = wrap(text, f, max_w)
    if len(lines) > max_lines:
        TRUNCATIONS.append(text[:60])
    return floor, lines


def fit_stacked(text: str, family: str, weight: int, size: int, max_w: float, top: float,
                h: float, floor: int = 30) -> tuple[int, list[str]]:
    """Largest size whose full wrap fits the row height below baseline `top`."""
    for s in range(size, floor - 1, -2):
        f = font(family, weight, s)
        lines = wrap(text, f, max_w)
        n = len(lines)
        if top + (n - 1) * s * 1.15 + 0.45 * s <= h - 8:
            return s, lines
    f = font(family, weight, floor)
    lines = wrap(text, f, max_w)
    while len(lines) > 1 and top + (len(lines) - 1) * floor * 1.15 + 0.45 * floor > h - 8:
        lines.pop()
    if len(lines) < len(wrap(text, f, max_w)):
        TRUNCATIONS.append(text[:60])
    return floor, lines


# ── 1. Rows: detail text is never truncated (the data IS the content) ───────
def _row(self, L, e: dict, it: dict, t: float, a: float):
    x0, y0, x1, y1 = e['rect']
    h = y1 - y0
    cy = (y0 + y1) / 2
    value = it.get('value')
    vw = text_width(value, font('display', 700, 56)) + 56 if value else 0
    tx = x0 + (124 if it.get('n') else 44)
    avail = x1 - 40 - vw - tx
    main = it.get('title') or it.get('text') or ''
    detail = it.get('lines') or ([it['note']] if it.get('note') else [])
    detail_text = joined(detail) if detail else ''
    tone = it.get('tone')
    main_col = tone_col(tone) if tone in ('up', 'down', 'gold') else 'ink2'
    if it.get('n'):
        ny = y0 + 46 if (detail and h >= 128) else cy
        fill = tone_col(tone, 'fill') if tone in ('up', 'down', 'gold') else 'ivory3'
        L.circle(x0 + 62, ny - 2, 30, fill=fill, a=a)
        L.text(x0 + 62, ny + 1, it['n'], 'ui', 800, 40, 'ivory' if fill != 'ivory3' else 'ink2', anchor='mm', a=a)
    if not detail:
        size, lines = fit_lines(main, 'ui', 600, 48, avail, 2, floor=34)
        step = size * 1.2
        y0l = cy + 17 - (len(lines) - 1) * step / 2
        for j, ln in enumerate(lines):
            L.text(tx, y0l + j * step, ln, 'ui', 600, size, main_col, a=a)
    elif h >= 128:                                    # stacked: title over detail
        s1, _ = one_line(main, 'ui', 800, 48, avail)
        L.text(tx, y0 + 46, main, 'ui', 800, s1, main_col, a=a)
        if detail_text:
            dsize, dlines = fit_stacked(detail_text, 'ui', 500, 40, avail, y0 + 92, h)
            step = dsize * 1.15
            for j, ln in enumerate(dlines):
                L.text(tx, y0 + 92 + j * step, ln, 'ui', 500, dsize, 'ink_soft', a=a)
    else:                                             # short row: title and detail share the line
        mw = min(text_width(main, font('ui', 800, 48)), avail * 0.44)
        L.text(tx, cy + 17, main, 'ui', 800, 48, main_col, a=a, max_w=mw)
        if detail_text:
            dx = tx + mw + 44
            dw = x1 - 40 - vw - dx
            dsize, dlines = fit_lines(detail_text, 'ui', 500, 40, dw, 2, floor=30)
            step = dsize * 1.18
            y0l = cy - (4 if h < 110 else 8) + dsize * 0.3 - (len(dlines) - 1) * step / 2
            for j, ln in enumerate(dlines):
                L.text(dx, y0l + j * step, ln, 'ui', 500, dsize, 'ink_soft', a=a)
    if value:
        L.text(x1 - 40, cy + 20, self.count_text(value, clamp01((t - e.get('pop_t', e['t'])) / 0.8)), 'display', 700, 56,
               tone_col(tone if tone in ('up', 'down', 'gold') else 'gold'), anchor='rs', a=a)


RowsScene.row = _row


# ── 2. Versus panels: bullet items shrink instead of ellipsising ────────────
def _panel(self, cv, L, e: dict, side: dict, t: float):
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
            ssize, slines = fit_lines(side['sub'], 'ui', 600, 40, x1 - x0 - 88, 3 if not side.get('items') else 2)
            step = ssize * 1.15
            for j, ln in enumerate(slines):
                L.text(x0 + 44, y0 + 136 + j * step, ln, 'ui', 600, ssize, 'ink_soft', a=a)
        ty = y0 + (240 if side.get('sub') else 160)
        for it in side.get('items', [])[:4]:
            L.circle(x0 + 56, ty - 14, 7, fill=tone_col(side.get('tone'), 'fill'), a=a)
            isize, ilines = fit_lines(it, 'ui', 600, 44, x1 - x0 - 130, 2)
            step = isize * 1.15
            for j, ln in enumerate(ilines):
                L.text(x0 + 82, ty + j * step, ln, 'ui', 600, isize, 'ink_soft', a=a)
            ty += step * len(ilines) + 12


VersusScene.panel = _panel


# ── 3. Bars: value tags never collide with the SOURCE line ──────────────────
_OrigBarsBuildFix = BarsScene.build


def _bars_build2(self):
    _OrigBarsBuildFix(self)
    if self.stat:                                    # taller stat card: the label
        e = self.els[-1]                             # must fit INSIDE its own border
        x0, y0, x1, _y1 = e['rect']
        e['rect'] = (x0, y0, x1, y0 + 216)


BarsScene.build = _bars_build2


def _bars_draw(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(BOARD_X0, self.base_y, BOARD_X1, self.base_y + 4, 2, fill='ink_faint', a=0.6)
    act = self.active(t)
    for i, (e, b) in enumerate(zip(self.els[:len(p['bars'])], p['bars'])):
        x0, y0, x1, y1 = e['rect']
        h = self.bar_h(i, t)
        a = ramp(t, e['t'] - 0.2, 0.4)
        dim = 0.55 if (act != i and t > e['t'] + 3) else 1.0
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        v = p['bars'][i]['value'] * ease_out_back(u, 0.9) if u > 0 else 0
        lab = b['fmt'].replace('{}', f'{v:g}') if b.get('fmt') else f'{v:g}' + (b.get('unit') or '')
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
                L.text((x0 + x1) / 2, top - 24, lab, 'ui', 800, 44, tone_col(b.get('tone'), 'wall'), anchor='ms', a=a * dim)
            self.ripple(L, e, t)
        ty = 678.0                                   # label strip: 678 / 718 (two lines max)
        for ln in wrap(b['label'], font('ui', 600, 40), 250, 2):
            L.text((x0 + x1) / 2, ty, ln, 'ui', 600, 40, 'ivory' if dim > 0.9 else 'muted', anchor='ms', a=dim)
            ty += 40
        if b.get('tag'):
            L.text((x0 + x1) / 2, 752.0, b['tag'], 'ui', 600, 40, 'brass_hi', anchor='ms',
                   a=ramp(t, e['t'] + 1.2, 0.5) * dim, max_w=300)   # one uniform tag rail, 44 px above SOURCE
    if self.stat:
        e = self.els[-1]
        a = self.card(cv, L, e, t, fill='navy', radius=16, outline='brass')
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'], e['rect']):
                size, _ = fit_size(self.stat['big'], 'display', 700, 84, x1 - x0 - 60, floor=56)
                L.text(x0 + 30, y0 + 72, self.count_text(self.stat['big'], clamp01((t - e.get('pop_t', e['t'])) / 0.8)),
                       'display', 700, size, 'brass_hi', a=a)
                ssize, slines = fit_stacked(self.stat['label'], 'ui', 600, 38, x1 - x0 - 60, 112, y1 - y0)
                for j, ln in enumerate(slines):
                    L.text(x0 + 30, y0 + 112 + j * ssize * 1.15, ln, 'ui', 600, ssize, 'ivory', a=a)
    if p.get('footnote') and not self.stat:
        self.text_block(L, BOARD_X1, 268.0, p['footnote'], 'ui', 600, 40, 'muted', 480, 2, 44,
                        ramp(t, self.els[len(p['bars']) - 1]['t'] + 1.5, 0.6), anchor='rs')


BarsScene.draw_content = _bars_draw


# ── 4. Curve: mark labels on a rail close to their marks; short leaders only ─
def _curve_draw(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(self.X0 - 10, self.Y1, self.X1 + 10, self.Y1 + 3, 2, fill='ink_faint', a=0.7)
    for a, lab in ((5, '$5M'), (10, '$10M'), (20, '$20M'), (50, '$50M'), (100, '$100M'), (250, '$250M'),
                   (500, '$500M'), (1000, '$1B')):
        L.text(self.xp(a), self.Y1 + 52, lab, 'ui', 600, 40, 'muted', anchor='ms', key=f'tick{a}')
    L.text(self.X0 - 10, self.Y1 + 104, p.get('yLabel', ''), 'ui', 700, 40, 'ink_faint', key='ylab')
    if p.get('xLabel'):
        L.text(self.X1 + 10, self.Y1 + 104, p.get('xLabel'), 'ui', 600, 40, 'ink_faint', anchor='rs', key='xlab')
    for i in range(len(self.pts) - 1):
        (x0, y0), (x1, y1) = self.pts[i], self.pts[i + 1]
        n = int(math.dist((x0, y0), (x1, y1)) / 18)
        for j in range(n):
            u0, u1 = j / max(1, n), (j + 0.5) / max(1, n)
            L.line([(lerp(x0, x1, u0), lerp(y0, y1, u0)), (lerp(x0, x1, u1), lerp(y0, y1, u1))],
                   'ink_faint', width=4, a=0.35)
    pen, d = self.pen(t)
    drawn = [pt for i, pt in enumerate(self.pts) if self.cum[i] <= d]
    if len(drawn) < len(self.pts) and d > 0:
        drawn.append(pen)
    if drawn:
        L.line(drawn, 'brass_hi', width=9)
    for i, (x, y) in enumerate(self.pts):
        if self.cum[i] <= d + 1:
            L.circle(x, y, 10, fill='ivory', outline='brass', width=4)
            if i in (0, len(self.pts) - 1):          # only the endpoints labelled on the plot
                L.text(x - 22, y - 26, f"{p['points'][i][1]:g}%", 'ui', 800, 44, 'ivory', anchor='rs')
    rail_y = 300.0
    for i, (m, e) in enumerate(zip(self.marks, self.mark_els)):
        k = ramp(t, m['t'], 0.5)
        if k <= 0:
            continue
        L.circle(m['x'], m['y'], 26 * pop_k(t, m.get('pop_t', m['t'])), outline='brass_hi', width=6)
        s1, _ = one_line(m['label'], 'ui', 800, 40, 300)
        lx = min(max(m['x'], self.X0 + 140), self.X1 - 8)
        L.text(lx, rail_y, m['label'], 'ui', 800, s1, 'brass_hi', anchor='rs', a=k, key=f'marklab{i}')
        L.line([(m['x'], m['y'] - 26), (lx - 8, rail_y + 12)], 'brass_hi', width=2.5, a=0.45 * k)
        rail_y += 52.0
    if p.get('band'):
        b = p['band']
        L.rrect(self.X0 - 10, self.yp(b['to']) - 4, self.X1 + 10, self.yp(b['from']) + 4, 8,
                fill='up', a=0.16 * ramp(t, self.marks[-1]['t'], 0.8))
        L.text(self.X0 + 20, self.yp(b['to']) - 16, b['label'], 'ui', 800, 40, 'up_hi',
               a=ramp(t, self.marks[-1]['t'], 0.8))


CurveScene.draw_content = _curve_draw


# ── 5. Myth: strike lines stay in the card's upper half, clear of the origin ─
def _myth_draw(self, cv, L, t: float):
    p = self.plan
    m = self.els[0]
    from ledger_premium.scenes_fix import pulse_shake
    shake = pulse_shake(t, m['t'])
    a = self.card(cv, L, m, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = m['rect']
        with cv.container(m['key'], m['rect']):
            s1, _ = one_line(p['myth'], 'display', 700, 64, x1 - x0 - 80)
            myth = p['myth']
            L.text((x0 + x1) / 2 + shake, y0 + 64, myth, 'display', 700, s1, 'ink2', anchor='ms', a=a)
            tw = min(text_width(myth, font('display', 700, s1)), x1 - x0 - 120)
            for i, s in enumerate(self.els[1:]):
                if t > s['t']:
                    k = ramp(t, s['t'], 0.35)
                    y = y0 + 34 + i * 20
                    lx = (x0 + x1) / 2 - tw / 2
                    L.line([(lx, y + 16), (lx + tw * k, y - 8)], 'down', width=9, a=0.75)
            if p.get('origin'):
                L.text(x0 + 40, y1 - 14, p['origin'], 'ui', 600, 40, 'ink_soft',
                       a=ramp(t, m['t'] + 1.2, 0.6), max_w=x1 - x0 - 80)
    for i, (e, s) in enumerate(zip(self.els[1:], p['items'])):
        a = self.card(cv, L, e, t, fill='navy', radius=16)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            kk = pop_k(t, e.get('pop_t', e['t']))
            cx = x0 + 62
            with cv.container(e['key'], e['rect']):
                L.circle(cx, (y0 + y1) / 2, 28, fill='down', a=a)
                L.line([(cx - 11 * kk, (y0 + y1) / 2 - 11), (cx + 11 * kk, (y0 + y1) / 2 + 11)], 'ivory', width=6, a=a)
                L.line([(cx - 11 * kk, (y0 + y1) / 2 + 11), (cx + 11 * kk, (y0 + y1) / 2 - 11)], 'ivory', width=6, a=a)
                s1, _ = one_line(s['text'], 'ui', 600, 44, x1 - x0 - 140)
                L.text(x0 + 112, (y0 + y1) / 2 + 16, s['text'], 'ui', 600, s1, 'ivory', a=a)
    a = ramp(t, self.verdict_t, 0.6)
    if a > 0 and p.get('verdict'):
        L.text(BOARD_X0, 776.0, p['verdict'], 'ui', 800, 48, 'brass_hi', a=a, max_w=BOARD_X1 - BOARD_X0)


MythScene.draw_content = _myth_draw


# ── 6. End card: tagline never truncated ────────────────────────────────────
def pulse2(t: float, start: float, dur: float = 0.5) -> float:
    u = (t - start) / dur
    if u <= 0 or u >= 1:
        return 0.0
    return math.sin(math.pi * u)


def _end_draw(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.0, 0.7)
    L.text(96, 200, 'THE PRIVATE LEDGER', 'display', 700, 96, 'ivory', a=k, key='wm')
    e = self.sub
    press = pulse2(t, e.get('pop_t', e['t']) + 0.2, 0.35)
    a = self.card(cv, L, e, t, fill='brass', radius=18)
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        dy = 5 if press > 0 else 0
        with cv.container(e['key'], (x0, y0 + dy, x1, y1 + dy)):
            L.rrect(x0, y0 + dy, x1, y1 + dy, 18, fill='brass', a=a)
            L.text((x0 + x1) / 2, (y0 + y1) / 2 + 18 + dy, 'SUBSCRIBE', 'ui', 800, 56, 'navy3', anchor='ms', a=a)
        tsize, tlines = fit_lines('New films on family capital, priced honestly.', 'ui', 600, 44, 470, 2)
        for j, ln in enumerate(tlines):
            L.text(BOARD_X0, 570 + j * tsize * 1.2, ln, 'ui', 600, tsize, 'muted', a=ramp(t, e['t'] + 0.8, 0.6))
    e = self.next
    a = self.card(cv, L, e, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            L.text(x0 + 44, y0 + 66, 'WATCH NEXT', 'ui', 800, 40, 'brass_deep', a=a)
            size, lines = fit_size(p['next'], 'display', 700, 68, x1 - x0 - 88, floor=48)
            for j, ln in enumerate(lines[:3]):
                L.text(x0 + 44, y0 + 160 + j * (size + 12), ln, 'display', 700, size, 'ink2', a=a)
            ty = y0 + 160 + len(lines[:3]) * (size + 12) + 6
            for j in range(3):
                yy = ty + j * 52
                L.rrect(x0 + 44, yy - 30, x0 + 76, yy + 2, 6, outline='brass', width=3, a=a)
                L.line([(x0 + 51, yy - 14), (x0 + 60, yy - 5), (x0 + 74, yy - 24)], 'up_deep', width=5, a=a)
                L.text(x0 + 96, yy, ('charter', 'committee', 'cadence')[j], 'ui', 600, 40, 'ink_soft', a=a)
    L.text(BOARD_X0, 774.0, 'Every source in this film is linked in the description.', 'ui', 600, 40, 'muted',
           a=ramp(t, 3.4, 0.6), max_w=BOARD_X1 - BOARD_X0)


EndScene.draw_content = _end_draw


# ── 7. Statement staging (R-6): presenter at full stage scale 1.3, closer in,
#       with a visible brass spotlight pool — no more tiny figure in dead space ─
from ledger.scenes import GROUND  # noqa: E402
from ledger.scenes_b import StatementScene, ChapterCard  # noqa: E402
from ledger_premium.upgrades import ArchivistPlus  # noqa: E402

_OrigStatementBuildFix = StatementScene.build


def _statement_build2(self):
    _OrigStatementBuildFix(self)
    # F-01 fix (review): this used to hard-assign `self.ch = ArchivistPlus(2040.0, ...)`,
    # overwriting the 3D character the later factory chain had built (statement beats
    # rendered with NO figure). Re-stage through the presenter factory instead: same
    # walk-in from off-frame right, same delayed start, but the factory decides the class.
    self.presenter(1620.0, 1.3, facing=-1, enter_from=2120.0, dur=0.95)
    if self.ch is not None:
        self.ch.move_t0 = max(0.05, getattr(self, 't2', 1.9) - 1.2)
        self.ch.move_from, self.ch.move_to = 2120.0, 1620.0
        self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = 2120.0 + 44
        self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = 2120.0 - 44


StatementScene.build = _statement_build2

_OrigStatementDrawFix = StatementScene.draw_content


def _statement_draw2(self, cv, L, t: float):
    _OrigStatementDrawFix(self, cv, L, t)
    if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.0:
        for r, aa in ((190, 0.10), (130, 0.12), (80, 0.14)):
            L.circle(self.ch.x, GROUND + 4, r, fill='brass', a=aa)


StatementScene.draw_content = _statement_draw2


# ── 8. Rows density (R-7): two-row boards fill the frame (rowh cap 176 -> 208) ─
_OrigRowsBuildFix = RowsScene.build


def _rows_build2(self):
    p = self.plan
    items = p['items']
    n = len(items)
    top = BOARD_Y0 if p.get('title') else 150.0
    bot = BOARD_Y1 - (72.0 if p.get('kicker_line') else 0.0)
    gap = 16.0
    rowh = min(228.0, (bot - top - gap * (n - 1)) / n)
    top += min(70.0, max(0.0, (bot - top - (n * rowh + gap * (n - 1))) / 2))
    ts = self.times(n, lead=1.5 if p.get('title') else 1.1)
    for i, it in enumerate(items):
        y0 = top + i * (rowh + gap)
        self.el(f'row{i}', (BOARD_X0, y0, BOARD_X1, y0 + rowh), it.get('focus_t', ts[i]),
                tone=it.get('tone'))
    self.has_focus = any('focus_t' in x for x in items)
    self.presenter(CLOSE_X, 1.3)


RowsScene.build = _rows_build2


# ── 9. Re-hook strap on chapter cards (R-10): "COMING UP · <next chapter>" ────
_OrigCardDrawFix = ChapterCard.draw


def _card_draw2(self, cv, t_abs: float):
    _OrigCardDrawFix(self, cv, t_abs)
    strap = getattr(self, 'strap', None)
    if strap:
        t = max(0.0, t_abs - self.start)
        k = ramp(t, 1.3, 0.6)
        if k > 0:
            L = cv.layer()
            L.rrect(660, 742, 676, 788, 3, fill='brass', a=k)
            L.text(694, 776, strap, 'ui', 700, 40, 'ink_faint', a=k, max_w=BOARD_X1 - 694)
            L.commit()


ChapterCard.draw = _card_draw2
