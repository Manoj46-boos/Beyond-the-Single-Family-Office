"""Scene templates, part B: curve, balance, network, scatter, ring-fence, myth, presenter, statement,
chapter card, comment prompt, end card."""
from __future__ import annotations

import math

from .character import Archivist
from .scenes import (BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, FPS, GROUND, TITLE_Y, Scene, ease_out_cubic, fit_size,
                     pop_k, pulse, ramp, tone_col, wrap)
from .scenes_a import ellipsize, one_line, register
from .style import (LABEL_FLOOR, background, clamp01, ease_in_out, ease_out_back, font, grain_overlay, lerp, text_width)


@register('curve')
class CurveScene(Scene):
    """A cost curve traced point by point; the hand rides the pen, marks pop as it passes them."""
    X0, X1, Y0, Y1 = 660.0, 1740.0, 280.0, 620.0

    def xp(self, a: float) -> float:
        return self.X0 + (math.log10(a) - math.log10(5)) / (math.log10(1000) - math.log10(5)) * (self.X1 - self.X0)

    def yp(self, v: float) -> float:
        return self.Y1 - min(v, 18.0) / 18 * (self.Y1 - self.Y0)

    def build(self):
        p = self.plan
        self.pts = [(self.xp(a), self.yp(v)) for a, v in p['points']]
        self.t_trace = 1.8
        self.t_end = min(self.dur - 2.5, self.t_trace + 6.5)
        self.cum = [0.0]
        for i in range(len(self.pts) - 1):
            self.cum.append(self.cum[-1] + math.dist(self.pts[i], self.pts[i + 1]))
        self.marks = []
        for m in p.get('marks', []):
            x = self.xp(m['at'])
            frac = (x - self.pts[0][0]) / (self.pts[-1][0] - self.pts[0][0])
            self.marks.append(dict(m, x=x, y=self.yp(m.get('value', 1.0)), t=self.t_trace + frac * (self.t_end - self.t_trace)))
        self.mark_els = [self.el(f'mark{i}', (m['x'] - 30, m['y'] - 30, m['x'] + 30, m['y'] + 30), m['t'], pose=None, g=True) for i, m in enumerate(self.marks)]
        self.presenter(CLOSE_X, 1.3)
        self.followers.append(('pen', 0, 'point', self.pen_tip))

    def pen(self, t: float):
        u = ease_in_out(clamp01((t - self.t_trace) / (self.t_end - self.t_trace)))
        d = u * self.cum[-1]
        for i in range(len(self.pts) - 1):
            if d <= self.cum[i + 1] or i == len(self.pts) - 2:
                k = clamp01((d - self.cum[i]) / max(1e-6, self.cum[i + 1] - self.cum[i]))
                return (lerp(self.pts[i][0], self.pts[i + 1][0], k), lerp(self.pts[i][1], self.pts[i + 1][1], k)), d
        return self.pts[-1], d

    def pen_tip(self, t: float):
        return self.pen(t)[0] if self.t_trace <= t <= self.t_end + 0.4 else None

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        L.rrect(self.X0 - 10, self.Y1, self.X1 + 10, self.Y1 + 3, 2, fill='ink_faint', a=0.7)
        for a, lab in ((5, '$5M'), (10, '$10M'), (20, '$20M'), (50, '$50M'), (100, '$100M'), (250, '$250M'), (500, '$500M'), (1000, '$1B')):
            L.text(self.xp(a), self.Y1 + 52, lab, 'ui', 600, 40, 'muted', anchor='ms', key=f'tick{a}')
        L.text(self.X0 - 10, self.Y1 + 104, p.get('yLabel', ''), 'ui', 700, 40, 'ink_faint', key='ylab')
        if p.get('xLabel'):
            L.text(self.X1 + 10, self.Y1 + 104, p.get('xLabel'), 'ui', 600, 40, 'ink_faint', anchor='rs', key='xlab')
        for i in range(len(self.pts) - 1):                 # dotted preview of the path
            (x0, y0), (x1, y1) = self.pts[i], self.pts[i + 1]
            n = int(math.dist((x0, y0), (x1, y1)) / 18)
            for j in range(n):
                u0, u1 = j / max(1, n), (j + 0.5) / max(1, n)
                L.line([(lerp(x0, x1, u0), lerp(y0, y1, u0)), (lerp(x0, x1, u1), lerp(y0, y1, u1))], 'ink_faint', width=4, a=0.35)
        pen, d = self.pen(t)
        drawn = [pt for i, pt in enumerate(self.pts) if self.cum[i] <= d]
        if len(drawn) < len(self.pts) and d > 0:
            drawn.append(pen)
        if drawn:
            L.line(drawn, 'brass_hi', width=9)
        for i, (x, y) in enumerate(self.pts):
            if self.cum[i] <= d + 1:
                L.circle(x, y, 10, fill='ivory', outline='brass', width=4)
                if i in (0, 2, 3, 4, len(self.pts) - 1):
                    L.text(x - 22, y - 22, f"{p['points'][i][1]:g}%", 'ui', 800, 44, 'ivory', anchor='rs')
        for i, (m, e) in enumerate(zip(self.marks, self.mark_els)):
            k = ramp(t, m['t'], 0.5)
            if k > 0:
                L.circle(m['x'], m['y'], 26 * pop_k(t, m['t']), outline='brass_hi', width=6)
                s1, _ = one_line(m['label'], 'ui', 800, 40, 300)
                L.text(m['x'] + 36, m['y'] - 70 - i * 64, m['label'], 'ui', 800, s1, 'brass_hi', anchor='ls', a=k)
        if p.get('band'):
            b = p['band']
            y = self.yp((b['from'] + b['to']) / 2)
            L.rrect(self.X0 - 10, self.yp(b['to']) - 4, self.X1 + 10, self.yp(b['from']) + 4, 8, fill='up', a=0.16 * ramp(t, self.marks[-1]['t'], 0.8))
            L.text(self.X0 + 20, self.yp(b['to']) - 16, b['label'], 'ui', 800, 40, 'up_hi', a=ramp(t, self.marks[-1]['t'], 0.8))


@register('balance')
class BalanceScene(Scene):
    """A beam scale: the hand rests on the left pan's rim while the beam tips."""

    def build(self):
        p = self.plan
        self.px, self.py, self.half = 1060.0, 330.0, 400.0
        ts = self.times(4, lead=1.6, tail=2.2)
        self.el('left', (BOARD_X0, 560.0, 900.0, 680.0), ts[0], pose=None)
        self.el('right', (1220.0, 560.0, BOARD_X1, 680.0), ts[1], pose=None)
        self.vt = [ts[2], ts[3]]
        self.presenter(CLOSE_X, 1.3)
        self.followers.append(('pan', 0, 'hold', lambda t: None if t < ts[0] - 0.4 else (self.pan(-1, self.ang(t))[0] - 70, self.pan(-1, self.ang(t))[1] + 120)))

    def ang(self, t: float) -> float:
        ts = [e['t'] for e in self.els]
        a = -0.16 * ease_out_back(clamp01((t - ts[0] - 0.4) / 1.2))
        if len(self.vt) > 1:
            a += 0.30 * ease_out_back(clamp01((t - self.vt[1] - 0.2) / 1.2))
        return max(-0.2, min(0.2, a))

    def pan(self, side: int, ang: float):
        return self.px + side * self.half * math.cos(ang), self.py + side * self.half * math.sin(ang)

    def draw_content(self, cv, L, t: float):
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
        for (ex, ey), side in (((lx, ly), 'left'), ((rx, ry), 'right')):
            L.line([(ex - 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
            L.line([(ex + 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
            L.rrect(ex - 110, ey + 120, ex + 110, ey + 150, 14, fill=tone_col(p[side].get('tone'), 'fill'), a=k)
        for e, side in zip(self.els[:2], ('left', 'right')):
            a = ramp(t, e['t'], 0.5)
            if a > 0:
                x0, y0, x1, y1 = e['rect']
                x0, y0, x1, y1 = e['rect']
                rect = (x0, 540.0, x1, 716.0)
                cv.claim(e['key'], rect)
                with cv.container(e['key'], rect):
                    d = p[side]
                    self.text_block(L, (x0 + x1) / 2, 578.0, d['label'].upper(), 'ui', 700, 44, 'ivory',
                                    x1 - x0 - 48, 2, 44, a, anchor='ms')
                    size, _ = fit_size(d['value'], 'display', 700, 84, x1 - x0 - 56, floor=48)
                    L.text((x0 + x1) / 2, 694.0, d['value'], 'display', 700, size, tone_col(d.get('tone'), 'wall'), anchor='ms', a=a)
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
                        L.text((x0 + x1) / 2, 762, v['text'], 'ui', 800, s1, tone_col(v.get('tone'), 'wall'), anchor='ms', a=a)


@register('network')
class NetworkScene(Scene):
    """A hub the presenter holds, specialists that pop out of it, a software layer underneath."""

    def build(self):
        p = self.plan
        self.hub = (700.0, 470.0, 150.0)
        sats = p['items']
        ts = self.times(len(sats) + 2, lead=1.4)
        self.el('hub', (550, 320, 850, 620), ts[0], pose='hold')
        self.sat_pos = [(1180, 330), (1480, 450), (1200, 615)][:len(sats)]
        for i, s in enumerate(sats):
            x, y = self.sat_pos[i]
            self.el(f'sat{i}', (x - 138, y - 138, x + 138, y + 138), ts[i + 1], pose=None)
        self.soft_t = ts[-1]
        self.soft_rect = (BOARD_X0, 694.0, 1000.0, 812.0)   # S-19: 14 px clear of the hub_sub descenders
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        hx, hy, hr = self.hub
        hub = self.els[0]
        a = ramp(t, hub['t'] - 0.2, 0.4)
        if a > 0:
            L.circle(hx, hy, hr * pop_k(t, hub['t']), fill='brass', a=a)
            with cv.container('hub', hub['rect']):
                lines = wrap(p['hub'], font('ui', 800, 40), 2 * hr - 30, 2)
                y0l = hy - (len(lines) - 1) * 22
                for j, ln in enumerate(lines):
                    L.text(hx, y0l + j * 44, ellipsize(ln, font('ui', 800, 40), 2 * hr - 30), 'ui', 800, 40, 'navy3', anchor='mm', a=a)
            if p.get('hub_sub'):
                L.text(BOARD_X0, hy + hr + 44, p['hub_sub'], 'ui', 600, 40, 'muted', a=a, max_w=500)
            self.ripple(L, hub, t)
        for i, (e, s) in enumerate(zip(self.els[1:], p['items'])):
            x, y = self.sat_pos[i]
            k = ramp(t, e['t'], 0.45)
            if k <= 0:
                continue
            dx, dy = x - hx, y - hy
            d = math.hypot(dx, dy)
            L.line([(hx + dx / d * hr, hy + dy / d * hr), (x - dx / d * 138 * k, y - dy / d * 138 * k)], 'brass_hi', width=6, a=k)
            L.circle(x, y, 138 * pop_k(t, e['t']), fill='ivory', a=k)
            with cv.container(e['key'], e['rect']):
                lines = wrap(s['title'], font('ui', 800, 40), 244, 2)
                y0l = y - (len(lines) - 1) * 22
                for j, ln in enumerate(lines):
                    L.text(x, y0l + j * 44, ellipsize(ln, font('ui', 800, 40), 244), 'ui', 800, 40, 'ink2', anchor='mm', a=k)
        a = ramp(t, self.soft_t, 0.5)
        if a > 0 and p.get('software'):
            x0, y0, x1, y1 = self.soft_rect
            cv.claim('soft', self.soft_rect)
            L.rrect(x0, y0, x1, y1, 16, fill='navy', outline='ink_faint', width=3, a=a)
            with cv.container('soft', self.soft_rect):
                self.text_block(L, x0 + 32, y0 + 34, p.get('software_label', ''), 'ui', 800, 40, 'brass_hi', x1 - x0 - 64, 1, 46, a)
                self.text_block(L, x0 + 32, y0 + 74, '  ·  '.join(p['software']), 'ui', 600, 40, 'ivory', x1 - x0 - 64, 2, 44, a)


@register('scatter')
class ScatterScene(Scene):
    """Fragmented nodes around a centre nobody holds; the presenter points at each, a drag tag lands."""

    def build(self):
        p = self.plan
        ts = self.times(len(p['items']) + 2, lead=1.4)
        boxes = [(BOARD_X0, BOARD_Y0, 880, 322), (1464, BOARD_Y0, BOARD_X1, 322), (BOARD_X0, 600, 880, 686), (1464, 600, BOARD_X1, 686)]
        for i, s in enumerate(p['items']):
            self.el(f'node{i}', boxes[i % 4], ts[i], pose='fist')
        self.el('centre', (960, 370, 1384, 550), ts[len(p['items'])], pose=None)
        self.el('drag', (BOARD_X0, 704.0, BOARD_X1, BOARD_Y1), ts[-1], pose='palm')
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        n = len(p['items'])
        cx, cy = 1172, 460
        for e, s in zip(self.els[:n], p['items']):
            a = self.card(cv, L, e, t, fill='ivory', radius=16)
            if a > 0:
                x0, y0, x1, y1 = e['rect']
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                L.line([(mx, my), (cx, cy)], 'down_hi', width=4, a=0.6 * ramp(t, e['t'] + 0.3, 0.6))
                with cv.container(e['key'], e['rect']):
                    L.text(mx, my + 16, s['title'], 'ui', 800, 44, 'ink2', anchor='mm', a=a)
        e = self.els[n]
        a = ramp(t, e['t'], 0.5)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            cv.claim(e['key'], e['rect'])
            L.rrect(x0, y0, x1, y1, 18, fill='navy3', outline='brass', width=5, a=a)
            with cv.container(e['key'], e['rect']):
                _cs = 48                                   # shrink to fit: never ellipsise (V-08)
                while len(wrap(p['centre'], font('ui', 800, _cs), x1 - x0 - 60)) > 2 and _cs > 28:
                    _cs -= 2
                for j, ln in enumerate(wrap(p['centre'], font('ui', 800, _cs), x1 - x0 - 60)[:2]):
                    L.text(cx, cy + 17 - 26 + j * 52, ln, 'ui', 800, _cs, 'ivory', anchor='mm', a=a)
        e = self.els[n + 1]
        a = self.card(cv, L, e, t, fill='down', radius=16)
        if a > 0:
            with cv.container(e['key'], e['rect']):
                s1, _ = one_line(p['drag'], 'ui', 800, 56, BOARD_X1 - BOARD_X0 - 60)
                L.text(BOARD_X0 + 40, 760, p['drag'], 'ui', 800, s1, 'ivory', a=a)


@register('ring')
class RingScene(Scene):
    """A ring-fence drawn around the deal; losses stay inside, the rest of the family stays outside."""

    def build(self):
        self.box = (BOARD_X0 + 60, 270.0, 1380.0, 560.0)
        self.t_draw = 1.5
        self.inside_t, self.outside_t, self.costs_t = self.t_draw + 1.9, self.t_draw + 3.2, self.t_draw + 4.8
        self.ins_rect = (BOARD_X0 + 60, 330.0, 1380.0, 500.0)
        self.out_rect = (1420.0, 290.0, BOARD_X1, 540.0)
        self.cost_rect = (BOARD_X0, 600.0, BOARD_X1, BOARD_Y1)
        self.presenter(CLOSE_X, 1.3)
        self.followers.append(('ring', 0, 'point', lambda t: None if not (self.t_draw <= t <= self.t_draw + 1.5) else self.border_point(self.u(t))))

    def u(self, t: float) -> float:
        return ease_in_out(clamp01((t - self.t_draw) / 1.5))

    def border_point(self, u: float):
        x0, y0, x1, y1 = self.box
        d = u * 2 * ((y1 - y0) + (x1 - x0))
        if d < y1 - y0:
            return x0, y1 - d
        d -= y1 - y0
        if d < x1 - x0:
            return x0 + d, y0
        d -= x1 - x0
        if d < y1 - y0:
            return x1, y0 + d
        d -= y1 - y0
        return x1 - d, y1

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        u = self.u(t)
        if u > 0:
            L.line([self.border_point(i / 160 * u) for i in range(161)], 'brass_hi', width=8)
        if u >= 1:
            L.rrect(*self.box, 18, fill='ivory', a=0.16)   # S-13: the interior must read as a zone
        a = ramp(t, self.inside_t, 0.5)
        if a > 0:
            cv.claim('inside', self.ins_rect)
            with cv.container('inside', self.ins_rect):
                for j, ln in enumerate(wrap(p['inside'], font('ui', 800, 52), self.ins_rect[2] - self.ins_rect[0] - 80, 2)):
                    L.text((self.ins_rect[0] + self.ins_rect[2]) / 2, self.ins_rect[1] + 90 + j * 62, ln, 'ui', 800, 52, 'ivory', anchor='ms', a=a)
        a = ramp(t, self.outside_t, 0.5)
        if a > 0:
            cv.claim('outside', self.out_rect)
            with cv.container('outside', self.out_rect):
                self.text_block(L, self.out_rect[0], self.out_rect[1] + 60, p['outside'], 'ui', 700, 44, 'up_hi', self.out_rect[2] - self.out_rect[0], 4, 52, a)
        a = ramp(t, self.costs_t, 0.5)
        if a > 0:
            cv.claim('costs', self.cost_rect)
            with cv.container('costs', self.cost_rect):
                self.text_block(L, BOARD_X0, self.cost_rect[1] + 50, p['costs'], 'ui', 600, 44, 'muted', BOARD_X1 - BOARD_X0, 2, 50, a)
                if p.get('kicker'):
                    L.text(BOARD_X0, BOARD_Y1, p['kicker'], 'ui', 700, 44, 'brass_hi', a=ramp(t, self.costs_t + 1.4, 0.6), max_w=BOARD_X1 - BOARD_X0)


@register('myth')
class MythScene(Scene):
    """A famous statistic on a card; the presenter slams a strike under it for each flaw."""

    def build(self):
        p = self.plan
        n = len(p['items'])
        ts = self.times(n + 1, lead=1.6, tail=2.2)
        self.el('myth', (BOARD_X0, BOARD_Y0, BOARD_X1, 386.0), ts[0], pose='fist')
        for i in range(n):
            self.el(f'strike{i}', (BOARD_X0, 404.0 + i * 84, BOARD_X1, 480.0 + i * 84), ts[i + 1], pose='fist')
        self.verdict_t = ts[-1] + 1.6
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        m = self.els[0]
        shake = pulse(t, m['t'] + 0.3, 0.5) * 8
        a = self.card(cv, L, m, t, fill='ivory')
        if a > 0:
            x0, y0, x1, y1 = m['rect']
            with cv.container(m['key'], m['rect']):
                s1, _ = one_line(p['myth'], 'display', 700, 64, x1 - x0 - 80)
                myth = p['myth'] if text_width(p['myth'], font('display', 700, s1)) <= x1 - x0 - 40 \
                    else ellipsize(p['myth'], font('display', 700, s1), x1 - x0 - 40)
                L.text((x0 + x1) / 2 + shake, y0 + 80, myth, 'display', 700, s1, 'ink2', anchor='ms', a=a)
                if p.get('origin'):
                    L.text(x0 + 40, y1 - 14, p['origin'], 'ui', 600, 40, 'ink_soft', a=ramp(t, m['t'] + 1.0, 0.6), max_w=x1 - x0 - 80)
                for i, s in enumerate(self.els[1:]):          # strike lines cross the myth as the flaws land
                    if t > s['t']:
                        k = ramp(t, s['t'], 0.35)
                        y = y0 + 44 + i * 40
                        # S-14: strikes stay readable — lighter ink, the text still reads
                        L.line([(x0 + 60 + i * 40, y + 100), (x0 + 60 + i * 40 + (x1 - x0 - 160) * k, y - 16)], 'down', width=10, a=0.62)
        for i, (e, s) in enumerate(zip(self.els[1:], p['items'])):
            a = self.card(cv, L, e, t, fill='navy', radius=16)
            if a > 0:
                x0, y0, x1, y1 = e['rect']
                kk = pop_k(t, e['t'])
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


@register('presenter')
class PresenterScene(Scene):
    """The presenter, large, setting up the exhibit beside him."""

    def build(self):
        p = self.plan
        self.ex = (960.0, 250.0, 1760.0, 700.0)
        self.t_ex = 1.1
        self.reaction = p.get('reaction')
        self.presenter(620.0, 1.7, ground=815.0)
        self.ex_el = self.el('exhibit', self.ex, self.t_ex, pose='point')
        self.ex_el['react'] = self.reaction

    def draw_content(self, cv, L, t: float):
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
                if p.get('sub'):
                    self.text_block(L, x0 + 44, ty, p['sub'], 'ui', 600, 44, 'ink_soft', x1 - x0 - 88, 3, 52, a)
                L.rrect(x0 + 44, y1 - 30, x0 + 44 + (x1 - x0 - 88) * ease_out_cubic(clamp01((t - e['t']) / 1.2)), y1 - 22, 4, fill='brass', a=a)


@register('statement')
class StatementScene(Scene):
    """A full-frame statement; the presenter walks in on the punch line and reacts to it."""

    def build(self):
        p = self.plan
        t2 = 1.9 if len(self.sents) < 2 else min(3.4, max(1.6, self.sents[1]))
        self.t2 = t2
        self.punch = self.el('punch', (150.0, 560.0, 1480.0, 780.0), t2, pose=None)
        self.punch['g'] = True
        self.presenter(1700.0, 0.95, facing=-1, enter_from=2120.0)
        self.ch.move_t0 = t2 - 1.2
        self.reaction = p.get('reaction')

    def draw_content(self, cv, L, t: float):
        p = self.plan
        k = ramp(t, 0.35, 0.8)
        size, lines = fit_size(p['lines'][0], 'display', 700, 140, 1330, floor=96)
        for j, ln in enumerate(lines[:2]):
            L.text(150, 300 + j * (size + 16) + (1 - k) * 26, ln, 'display', 700, size, 'ivory', a=k)
        e = self.punch
        a = ramp(t, e['t'] - 0.2, 0.45)
        if a > 0:
            kk = ease_out_back(clamp01((t - e['t'] + 0.2) / 0.5), 1.2)
            f = font('ui', 800, 76)
            ls = wrap(p['lines'][1], f, 1330, 2)
            with cv.container('punch', (150, 540, 1480, 810)):
                for j, ln in enumerate(ls):
                    L.text(150 + (1 - kk) * -20, 610 + j * 92, ln, 'ui', 800, 76, 'brass_hi', a=a)
                L.rrect(150, 620 + (len(ls) - 1) * 92 + 20, 150 + min(1330, max(text_width(x, f) for x in ls)) * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7)),
                        620 + (len(ls) - 1) * 92 + 30, 5, fill='brass', a=a)
            if self.reaction and not getattr(self, '_reacted', False) and t >= e['t'] - 0.1 and self.ch is not None:
                self._reacted = True
                self.ch.react(self.reaction, self.ch.t)


class ChapterCard:
    """A title card between chapters: numeral, title, brass rule; the presenter walks in and points."""

    def __init__(self, card: dict, label: str):
        self.card, self.label = card, card['title']
        self.start, self.dur = card['t'], card['dur']
        self.bg = background('neutral')
        self.grain = grain_overlay()
        self.ch = Archivist(400.0, GROUND, 1.3, 1)
        self.ch.x = -170.0
        self.ch.move_from, self.ch.move_to, self.ch.move_t0, self.ch.move_dur = -170.0, 400.0, 0.05, 0.9
        self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = -170.0 + 44
        self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = -170.0 - 44
        self.g = False
        self.events: list[tuple[float, str]] = []

    def draw(self, cv, t_abs: float):
        from .scenes import KICK_Y
        t = max(0.0, t_abs - self.start)
        u = clamp01(t / self.dur)
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u)
        cv.cam_dx = cv.cam_dy = 0.0
        L = cv.layer()
        k = ramp(t, 0.05, 0.7)
        L.line([(250, GROUND + 2), (530, GROUND + 2)], 'rim', width=3, a=0.22)
        L.text(BOARD_X1, 300, f"{self.card['index']:02d}", 'display', 700, 240, 'navy', anchor='rs', a=k)
        L.text(660, 400, f"CHAPTER {self.card['index']} OF 9", 'ui', 800, 40, 'brass_hi', a=k)
        size, lines = fit_size(self.card['title'], 'display', 700, 96, BOARD_X1 - 660, floor=64)
        k2 = ramp(t, 0.45, 0.7)
        for j, ln in enumerate(lines[:2]):
            L.text(660, 510 + j * (size + 16) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
        ry = 510 + len(lines[:2]) * (size + 16) - 40
        L.rrect(660, ry, 660 + 260 * ease_out_cubic(clamp01((t - 0.9) / 0.6)), ry + 8, 4, fill='brass')
        for i in range(30):                          # simulate the walk-in up to this frame
            pass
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
        L.commit()
        cv.frame.alpha_composite(self.grain)


@register('prompt')
class PromptScene(Scene):
    """The comment question with tier cards the presenter taps, then the two calls to action."""

    def build(self):
        p = self.plan
        items = p['items']
        n = len(items)
        ts = self.times(n + len(p.get('chips', [])), lead=1.6, tail=2.0)
        self.row_h = 124.0
        for i, it in enumerate(items):
            y0 = 318.0 + i * (self.row_h + 10)
            self.el(f'tier{i}', (BOARD_X0, y0, BOARD_X1, y0 + self.row_h), ts[i], tone=it.get('tone'))
        self.chips = []
        for j, c in enumerate(p.get('chips', [])):
            self.chips.append((c, (BOARD_X0 + j * 626.0, 712.0, BOARD_X0 + j * 626.0 + 598.0, BOARD_Y1), ts[n + j]))
        self.chip_els = [self.el(f'chip{j}', r, tt, pose='palm') for j, (c, r, tt) in enumerate(self.chips)]
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        from .scenes_a import RowsScene
        p = self.plan
        self.header(cv, L, t, p['question'], None, y=214.0, size=72, lines_max=2)
        for i, (e, it) in enumerate(zip(self.els[:len(p['items'])], p['items'])):
            a = self.card(cv, L, e, t, fill='ivory', accent=tone_col(it.get('tone'), 'fill'))
            if a > 0:
                with cv.container(e['key'], e['rect']):
                    RowsScene.row(self, L, e, dict(n=it['n'], text=it['text'], note=it.get('note'), tone=it.get('tone')), t, a)
        for j, (e, (c, r, tt)) in enumerate(zip(self.chip_els, self.chips)):
            a = self.card(cv, L, e, t, fill='brass', radius=16)
            if a > 0:
                x0, y0, x1, y1 = e['rect']
                with cv.container(e['key'], e['rect']):
                    s1, _ = one_line(c, 'ui', 800, 44, x1 - x0 - 60)
                    L.text((x0 + x1) / 2, (y0 + y1) / 2 + 16, c, 'ui', 800, s1, 'navy3', anchor='ms', a=a)


@register('end')
class EndScene(Scene):
    """End card: channel mark, a subscribe button the presenter presses, the next film, the sources line."""

    def build(self):
        self.sub = self.el('subscribe', (BOARD_X0, 430.0, 980.0, 526.0), 1.0, pose='point')
        self.next = self.el('next', (1040.0, 236.0, BOARD_X1, 700.0), 2.6, pose='palm')
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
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
            self.text_block(L, BOARD_X0, 570, 'New films on family capital, priced honestly.', 'ui', 600, 44, 'muted', 440, 2, 46,
                            ramp(t, e['t'] + 0.8, 0.6))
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
                for j in range(3):                      # this film's closing checklist: charter, committee, cadence
                    yy = ty + j * 52
                    L.rrect(x0 + 44, yy - 30, x0 + 76, yy + 2, 6, outline='brass', width=3, a=a)
                    L.line([(x0 + 51, yy - 14), (x0 + 60, yy - 5), (x0 + 74, yy - 24)], 'up_deep', width=5, a=a)
                    L.text(x0 + 96, yy, ('charter', 'committee', 'cadence')[j], 'ui', 600, 40, 'ink_soft', a=a)
        L.text(BOARD_X0, BOARD_Y1 - 6, 'Every source in this film is linked in the description.', 'ui', 600, 40, 'muted', a=ramp(t, 3.4, 0.6), max_w=BOARD_X1 - BOARD_X0)
