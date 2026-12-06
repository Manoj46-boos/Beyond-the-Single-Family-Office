"""Scene templates, part A: rows, 2x2 grids, statistics, bars, versus panels, zones, timeline.

All templates are side-lane scenes: the presenter stands left of the board and every element
he reveals is tapped on its left edge (or pointed at when it sits too far right).
"""
from __future__ import annotations

import math

from .scenes import (BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, TITLE_Y, Scene, ease_out_back, ease_out_cubic,
                     fit_size, fmt_num, font, pop_k, pulse, ramp, text_width, tone_col, wrap)
from .style import LABEL_FLOOR, clamp01, ease_in_out, lerp

KINDS: dict[str, type] = {}


def register(*names):
    def deco(cls):
        for n in names:
            KINDS[n] = cls
        return cls
    return deco


def one_line(text: str, family: str, weight: int, size: int, max_w: float, floor: int = LABEL_FLOOR) -> tuple[int, str]:
    """Shrink a single line until it fits (never wraps, never ellipsises; the floor is the last resort)."""
    while size > floor and text_width(text, font(family, weight, size)) > max_w:
        size -= 2
    return size, text


def joined(lines) -> str:
    return '  ·  '.join(lines)


def ellipsize(text: str, f, max_w: float) -> str:
    """Hard-truncate one line to max_w (a single word that cannot wrap)."""
    if text_width(text, f) <= max_w:
        return text
    out = text
    while out and text_width(out + '…', f) > max_w:
        out = out[:-1]
    return out.rstrip(' ,;:-') + '…'


def ellipsize(text: str, f, max_w: float) -> str:
    """Hard-truncate one line to max_w (a single word that cannot wrap)."""
    if text_width(text, f) <= max_w:
        return text
    out = text
    while out and text_width(out + '…', f) > max_w:
        out = out[:-1]
    return out.rstrip(' ,;:-') + '…'


def ellipsize(text: str, f, max_w: float) -> str:
    """Hard-truncate one line to max_w (a single word that cannot wrap)."""
    if text_width(text, f) <= max_w:
        return text
    out = text
    while out and text_width(out + '…', f) > max_w:
        out = out[:-1]
    return out.rstrip(' ,;:-') + '…'


@register('rows', 'agenda', 'table', 'enough', 'checklist', 'ladder', 'ways', 'pillars', 'trapdoor', 'tradeoff',
          'governance', 'playbook')
class RowsScene(Scene):
    """Stacked rows on the board.  With focus data (a ladder the narration walks up) the active row
    is lit and the others recede."""

    def build(self):
        p = self.plan
        items = p['items']
        n = len(items)
        top = BOARD_Y0 if p.get('title') else 150.0
        bot = BOARD_Y1 - (72.0 if p.get('kicker_line') else 0.0)     # the closing line keeps its own strip
        gap = 16.0
        rowh = min(176.0, (bot - top - gap * (n - 1)) / n)
        top += min(70.0, max(0.0, (bot - top - (n * rowh + gap * (n - 1))) / 2))
        ts = self.times(n, lead=1.5 if p.get('title') else 1.1)
        for i, it in enumerate(items):
            y0 = top + i * (rowh + gap)
            self.el(f'row{i}', (BOARD_X0, y0, BOARD_X1, y0 + rowh), it.get('focus_t', ts[i]), tone=it.get('tone'))
        self.has_focus = any('focus_t' in x for x in items)
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        act = self.active(t)
        for i, (e, it) in enumerate(zip(self.els, p['items'])):
            lit = self.has_focus and i == act and t > 1.2
            a = self.card(cv, L, e, t, fill='ivory', accent=tone_col(it.get('tone'), 'fill') if lit else None)
            if a <= 0:
                continue
            dim = 0.5 if (self.has_focus and i != act and t > 1.2) else 1.0
            with cv.container(e['key'], e['rect']):
                self.row(L, e, it, t, a * dim)
        if p.get('kicker_line'):
            k = ramp(t, self.els[-1]['t'] + 1.2, 0.6)
            if k > 0:
                self.text_block(L, BOARD_X0, BOARD_Y1, p['kicker_line'], 'ui', 600, 44, 'brass_hi', BOARD_X1 - BOARD_X0, 1, 48, k)

    def row(self, L, e: dict, it: dict, t: float, a: float):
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
            size = 48
            while size > 40 and len(wrap(main, font('ui', 600, size), avail, 2)) > 1:
                size -= 2
            f = font('ui', 600, size)
            lines = wrap(main, f, avail, 2)
            if len(lines) == 1:
                L.text(tx, cy + 17, lines[0], 'ui', 600, size, main_col, a=a)
            else:
                for j, ln in enumerate(lines):
                    L.text(tx, cy - 10 + j * 54, ln, 'ui', 600, size, main_col, a=a)
        elif h >= 128:                                    # stacked: the title sits over its detail lines
            self.text_block(L, tx, y0 + 46, main, 'ui', 800, 48, main_col, avail, 1, 50, a)
            if detail_text:
                self.text_block(L, tx, y0 + 92, detail_text, 'ui', 500, 40, 'ink_soft', avail,
                                max_lines=2 if h >= 144 else 1, step=44, a=a)
        else:                                             # short row: title and detail share the line
            mw = min(text_width(main, font('ui', 800, 48)), avail * 0.44)
            self.text_block(L, tx, cy + 17, main, 'ui', 800, 48, main_col, mw, 1, 50, a)
            if detail_text:
                dx = tx + mw + 44
                self.text_block(L, dx, cy - (4 if h < 110 else 8), detail_text, 'ui', 500, 40, 'ink_soft',
                                x1 - 40 - vw - dx, max_lines=2, step=46, a=a)
        if value:
            L.text(x1 - 40, cy + 20, self.count_text(value, clamp01((t - e['t']) / 0.8)), 'display', 700, 56,
                   tone_col(tone if tone in ('up', 'down', 'gold') else 'gold'), anchor='rs', a=a)


@register('grid', 'jobs')
class GridScene(Scene):
    """Up to four cards in two columns; an optional root strip above them turns it into an org chart."""

    def build(self):
        p = self.plan
        items = p['items']
        n = len(items)
        top = BOARD_Y0
        self.root = None
        ts = self.times(n + (1 if p.get('root') else 0), lead=1.5)
        if p.get('root'):
            self.root = self.el('root', (BOARD_X0, BOARD_Y0, BOARD_X1, BOARD_Y0 + 84), ts[0], pose='point')
            top = BOARD_Y0 + 124
            ts = ts[1:]
        gap = 20.0
        rows = math.ceil(n / 2)
        w = (BOARD_X1 - BOARD_X0 - gap) / 2
        h = (BOARD_Y1 - top - gap * (rows - 1)) / rows
        for i, it in enumerate(items):
            r, c = divmod(i, 2)
            x0 = BOARD_X0 + c * (w + gap)
            y0 = top + r * (h + gap)
            self.el(f'tile{i}', (x0, y0, x0 + w, y0 + h), ts[i], tone=it.get('tone'))
        self.cols = [(BOARD_X0 + (w + gap) * c + w / 2) for c in range(2)]
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        if self.root is not None:
            e = self.root
            a = self.card(cv, L, e, t, fill='navy', radius=16, accent='brass')
            if a > 0:
                with cv.container(e['key'], e['rect']):
                    x0, y0, x1, y1 = e['rect']
                    L.text(x0 + 44, (y0 + y1) / 2 + 17, p['root'], 'ui', 800, 48, 'ivory', a=a, max_w=x1 - x0 - 88)
        k = ramp(t, (self.root['t'] if self.root else 1.0) + 0.5, 0.6)
        if k > 0:                                   # connectors from the root strip to the tiles
            ry = BOARD_Y0 + 84
            xs = self.cols
            L.line([(BOARD_X0 + (BOARD_X1 - BOARD_X0) / 2, ry), (BOARD_X0 + (BOARD_X1 - BOARD_X0) / 2, ry + 20)], 'ink_faint', width=4, a=0.8 * k)
            L.line([(xs[0], ry + 20), (xs[1], ry + 20)], 'ink_faint', width=4, a=0.8 * k)
            for x in xs:
                L.line([(x, ry + 20), (x, BOARD_Y0 + 124)], 'ink_faint', width=4, a=0.8 * k)
        for i, (e, it) in enumerate(zip(self.els[1:] if self.root else self.els, p['items'])):
            a = self.card(cv, L, e, t, fill='ivory')
            if a <= 0:
                continue
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'], e['rect']):
                if self.root:                       # org chart: a department plate
                    L.rrect(x0 + 40, y0 + 36, x0 + 76, y0 + 72, 8, fill='brass', a=a)
                    s1, _ = one_line(it['title'], 'display', 700, 56, x1 - x0 - 150)
                    L.text(x0 + 100, y0 + 62, it['title'], 'display', 700, s1, 'ink2', a=a)
                    if it.get('sub'):
                        self.text_block(L, x0 + 100, y0 + 126, it['sub'], 'ui', 500, 40, 'ink_soft', x1 - x0 - 150, 2, 46, a)
                    continue
                L.text(x0 + 44, y0 + 60, it.get('n', ''), 'ui', 800, 44, tone_col(it.get('tone')), a=a)
                s1, _ = one_line(it['title'], 'display', 700, 56, x1 - x0 - 88)
                L.text(x0 + 44, y0 + 136, it['title'], 'display', 700, s1, 'ink2', a=a)
                self.text_block(L, x0 + 44, y0 + 194, it.get('sub', ''), 'ui', 600, 44, 'ink_soft', x1 - x0 - 88, 2, 50, a)


@register('stat', 'hero')
class StatScene(Scene):
    """A hero number or a row of stat cards; each one counts up as the hand lands on it."""

    def build(self):
        p = self.plan
        self.cards = p.get('cards') or []
        n = len(self.cards)
        self.bar = p.get('bar')
        self.y1 = 650.0 if self.bar else BOARD_Y1
        if n:
            gap = 36.0
            w = (BOARD_X1 - BOARD_X0 - gap * (n - 1)) / n
            ts = self.times(n, lead=1.5)
            for i, c in enumerate(self.cards):
                x0 = BOARD_X0 + i * (w + gap)
                self.el(f'card{i}', (x0, BOARD_Y0, x0 + w, self.y1), ts[i], tone=c.get('tone'))
        else:
            t0 = self.times(1, lead=1.2)[0]
            self.el('hero', (BOARD_X0, BOARD_Y0 + 30, BOARD_X1, 470), t0, pose='point')
            if p.get('label'):
                self.el('label', (BOARD_X0, 520, BOARD_X1, self.y1), t0 + 1.4, pose='palm')
        self.presenter(CLOSE_X, 1.3)
        if self.bar:
            self.bar_rect = (BOARD_X0, 704.0, BOARD_X1, 748.0)
            self.bar_t = self.els[-1]['t'] + 1.0

            def tip(t, sc=self):
                k = clamp01((t - sc.bar_t) / 3.0)
                return None if not (0 < k < 1) else (BOARD_X0 + (BOARD_X1 - BOARD_X0) * ease_in_out(k) * sc.bar['pct'] / 100, 726.0)
            self.followers.append(('bar', 0, 'hold', tip))

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        if self.cards:
            for e, c in zip(self.els, self.cards):
                a = self.card(cv, L, e, t, fill='ivory')
                if a <= 0:
                    continue
                x0, y0, x1, y1 = e['rect']
                with cv.container(e['key'], e['rect']):
                    size, lines = fit_size(c['big'], 'display', 700, 150, x1 - x0 - 72, floor=72)
                    L.text(x0 + 36, y0 + 214, self.count_text(c['big'], clamp01((t - e['t']) / 0.9)), 'display', 700, size,
                           tone_col(c.get('tone')), a=a, max_w=x1 - x0 - 72)
                    self.text_block(L, x0 + 36, y0 + 292, c['label'], 'ui', 600, 44, 'ink_soft', x1 - x0 - 72,
                                    max_lines=max(1, int((y1 - (y0 + 292) + 20) / 52)), step=52, a=a)
        else:
            e = self.els[0]
            k = pop_k(t, e['t'])
            if k > 0.941 and t >= e['t'] - 0.2:
                x0, y0, x1, y1 = e['rect']
                val = p['hero']['value']
                size, lines = fit_size(val, 'display', 700, 220, x1 - x0, floor=96)
                L.text(x0, y1 - 40, self.count_text(val, clamp01((t - e['t']) / 1.0)), 'display', 700, size,
                       tone_col(p['hero'].get('tone'), 'wall'), a=ramp(t, e['t'] - 0.2, 0.45))
                self.ripple(L, e, t)
            if len(self.els) > 1:
                e2 = self.els[1]
                a = ramp(t, e2['t'] - 0.2, 0.5)
                if a > 0:
                    x0, y0, x1, y1 = e2['rect']
                    ty = self.text_block(L, x0, y0 + 60, p['label'], 'ui', 600, 56, 'ivory', x1 - x0, 3, 66, a)
                    if p.get('sub'):
                        L.text(x0, y1 - 6, p['sub'], 'ui', 600, 44, 'brass_hi', a=ramp(t, e2['t'] + 1.0, 0.6), max_w=x1 - x0)
        if self.bar:
            self.draw_bar(L, t)

    def draw_bar(self, L, t: float):
        b = self.bar
        x0, y0, x1, y1 = self.bar_rect
        k = clamp01((t - self.bar_t) / 3.0)
        u = ease_in_out(k) * b['pct'] / 100
        a = ramp(t, self.bar_t - 0.6, 0.5)
        L.rrect(x0, y0, x1, y1, 20, fill='navy', a=a)
        if u > 0.01:
            L.rrect(x0, y0, x0 + (x1 - x0) * u, y1, 20, fill=tone_col(b.get('tone', 'gold'), 'fill'), a=a)
        tipx = x0 + (x1 - x0) * u
        L.circle(tipx, (y0 + y1) / 2, 18, fill='ivory', outline='brass', width=5, a=a)
        self.text_block(L, x0, y0 - 16, b['label'], 'ui', 700, 44, 'ivory', 820, 1, 48, a)
        L.text(x1, y0 - 16, b['pct_label'] if k >= 1 else f'{u * 100:.0f}%', 'ui', 800, 44,
               tone_col(b.get('tone', 'gold'), 'wall'), anchor='rs', a=a)


@register('bars')
class BarsScene(Scene):
    """Bars grow one by one; the hand rides the top of the first bar while it is pulled up."""

    def build(self):
        p = self.plan
        bars = p['bars']
        n = len(bars)
        self.base_y, self.max_h = 640.0, 300.0
        self.bw = 150.0
        self.vmax = p.get('vmax', max(b['value'] for b in bars))
        ts = self.times(n, lead=1.5)
        for i, b in enumerate(bars):
            cx = BOARD_X0 + 130 + i * (self.bw + 100)
            self.el(f'bar{i}', (cx - self.bw / 2, 300.0, cx + self.bw / 2, self.base_y), ts[i], tone=b.get('tone'))
        self.stat = p.get('stat')
        if self.stat:
            self.el('stat', (BOARD_X1 - 470, BOARD_Y0, BOARD_X1, BOARD_Y0 + 150), ts[-1] + 1.5, pose='palm')

        def top(t, sc=self):
            e = sc.els[0]
            u = clamp01((t - e['t']) / 0.9)
            return None if not (0 < u < 1) else (e['rect'][0] + 12, sc.base_y - sc.bar_h(0, t))
        self.followers.append(('bar0', 0, 'hold', top))
        self.presenter(CLOSE_X, 1.3)

    def bar_h(self, i: int, t: float) -> float:
        e = self.els[i]
        u = clamp01((t - e['t']) / 0.9)
        v = self.plan['bars'][i]['value'] * ease_out_back(u, 0.9)
        return self.max_h * v / self.vmax

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        L.rrect(BOARD_X0, self.base_y, BOARD_X1, self.base_y + 4, 2, fill='ink_faint', a=0.6)
        act = self.active(t)
        for i, (e, b) in enumerate(zip(self.els[:len(p['bars'])], p['bars'])):
            x0, y0, x1, y1 = e['rect']
            h = self.bar_h(i, t)
            a = ramp(t, e['t'] - 0.2, 0.4)
            dim = 0.55 if (act != i and t > e['t'] + 3) else 1.0
            u = clamp01((t - e['t']) / 0.9)
            v = p['bars'][i]['value'] * ease_out_back(u, 0.9) if u > 0 else 0
            lab = b['fmt'].replace('{}', fmt_num(v)) if b.get('fmt') else fmt_num(v) + (b.get('unit') or '')
            if a > 0 and h > 0:
                top = self.base_y - h
                cv.claim(e['key'], (x0, top, x1, self.base_y))
                L.rrect(x0, top, x1, self.base_y, 12, fill=tone_col(b.get('tone'), 'fill'), a=a)
                with cv.container(e['key'], (x0, top, x1, self.base_y)):
                    if h >= 80:                       # the value lives inside the bar it counts
                        vs = 60
                        while vs > 40 and text_width(lab, font('ui', 800, vs)) > self.bw - 20:
                            vs -= 2
                        L.text((x0 + x1) / 2, top + 46, lab, 'ui', 800, vs, 'ivory', anchor='ms', a=a * dim)
                if h < 80:                            # short bar: the value floats above it, outside the claim
                    L.text((x0 + x1) / 2, top - 24, lab, 'ui', 800, 44, tone_col(b.get('tone'), 'wall'), anchor='ms', a=a * dim)
                self.ripple(L, e, t)
            ty = self.base_y + 64
            for ln in wrap(b['label'], font('ui', 600, 40), 250, 2):
                L.text((x0 + x1) / 2, ty, ln, 'ui', 600, 40, 'ivory' if dim > 0.9 else 'muted', anchor='ms', a=dim)
                ty += 46
            if b.get('tag'):
                L.text((x0 + x1) / 2, ty + 8, b['tag'], 'ui', 600, 40, 'brass_hi', anchor='ms', a=ramp(t, e['t'] + 1.2, 0.5) * dim, max_w=300)
        if self.stat:
            e = self.els[-1]
            a = self.card(cv, L, e, t, fill='navy', radius=16, outline='brass')
            if a > 0:
                with cv.container(e['key'], e['rect']):
                    x0, y0, x1, y1 = e['rect']
                    size, _ = fit_size(self.stat['big'], 'display', 700, 96, x1 - x0 - 60, floor=64)
                    L.text(x0 + 30, y0 + 84, self.count_text(self.stat['big'], clamp01((t - e['t']) / 0.8)), 'display', 700, size, 'brass_hi', a=a)
                    self.text_block(L, x0 + 30, y0 + 126, self.stat['label'], 'ui', 600, 40, 'ivory', x1 - x0 - 60, 1, 44, a)
        if p.get('footnote') and not self.stat:
            self.text_block(L, BOARD_X1, 268.0, p['footnote'], 'ui', 600, 40, 'muted', 480, 2, 44,
                            ramp(t, self.els[len(p['bars']) - 1]['t'] + 1.5, 0.6), anchor='rs')


@register('versus')
class VersusScene(Scene):
    """Two panels side by side; the verdict lands in a brass chip underneath."""

    def build(self):
        p = self.plan
        n = 3 if p.get('verdict') else 2
        ts = self.times(n, lead=1.5, tail=2.2)
        self.py1 = 690.0 if p.get('verdict') else BOARD_Y1
        self.el('left', (BOARD_X0, BOARD_Y0, 1122.0, self.py1), ts[0], pose='palm' if p.get('left', {}).get('items') else 'point',
                tone=p.get('left', {}).get('tone'))
        self.el('right', (1242.0, BOARD_Y0, BOARD_X1, self.py1), ts[1], pose='palm' if p.get('right', {}).get('items') else 'point',
                tone=p.get('right', {}).get('tone'))
        if p.get('verdict'):
            self.el('verdict', (BOARD_X0, 702.0, BOARD_X1, 790.0), ts[2], pose='palm')
        self.presenter(CLOSE_X, 1.3)

    def panel(self, cv, L, e: dict, side: dict, t: float):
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

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        L.text(1182, 420, 'VS', 'display', 700, 72, 'brass', anchor='mm', a=ramp(t, self.els[1]['t'], 0.4), key='vs')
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


@register('zones')
class ZonesScene(Scene):
    """A number line split into zones; each zone lights up under the presenter's open hand."""

    def build(self):
        p = self.plan
        items = p['items']
        n = len(items)
        ts = self.times(n, lead=1.5)
        w = (BOARD_X1 - BOARD_X0 - 12 * (n - 1)) / n
        for i, z in enumerate(items):
            x0 = BOARD_X0 + i * (w + 12)
            self.el(f'zone{i}', (x0, 390.0, x0 + w, 500.0), ts[i], tone=z.get('tone'), pose='palm')
        self.zw = w
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        act = self.active(t)
        for i, (e, z) in enumerate(zip(self.els, p['items'])):
            a = self.card(cv, L, e, t, fill='ivory', radius=14)
            if a <= 0:
                continue
            x0, y0, x1, y1 = e['rect']
            on = i == act
            L.rrect(x0, y0, x1, y1, 14, fill=tone_col(z.get('tone'), 'fill') if on else 'navy', a=a * (1 if on else 0.6))
            L.text(x0 + 28, y0 - 20, z['label'].upper(), 'ui', 800, 44, 'ivory' if on else 'muted', a=a, max_w=self.zw - 56)
            with cv.container(e['key'], e['rect']):
                size, _ = fit_size(z['range'], 'display', 700, 64, x1 - x0 - 40, floor=44)
                L.text((x0 + x1) / 2, y1 - 30, z['range'], 'display', 700, size, 'ivory', anchor='ms', a=a)
        ty = 560
        for i, (e, z) in enumerate(zip(self.els, p['items'])):
            a = ramp(t, e['t'] - 0.2, 0.45)
            if a > 0:
                x0, y0, x1, y1 = e['rect']
                with cv.container(e['key'] + ':note', (x0, 520, x1, BOARD_Y1)):
                    self.text_block(L, (x0 + x1) / 2, ty, z.get('note', ''), 'ui', 600, 40, 'ivory' if i == act else 'muted',
                                    x1 - x0 - 16, 3, 46, a, anchor='ms')
        L.rrect(BOARD_X0, 512, BOARD_X1, 516, 2, fill='ink_faint', a=0.7)


@register('timeline', 'eras')
class TimelineScene(Scene):
    """Era cards standing on a time axis; the active era is lit and its node fills."""

    def build(self):
        p = self.plan
        items = p['items']
        n = len(items)
        gap = 18.0
        w = (BOARD_X1 - BOARD_X0 - gap * (n - 1)) / n
        ts = self.times(n, lead=1.2)
        for i, it in enumerate(items):
            x0 = BOARD_X0 + i * (w + gap)
            self.el(f'era{i}', (x0, BOARD_Y0, x0 + w, 596.0), it.get('focus_t', ts[i]), tone=it.get('tone'))
        self.ew = w
        self.axis_y = 630.0
        self.has_focus = any('focus_t' in x for x in items)
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        act = self.active(t)
        n = len(p['items'])
        L.rrect(BOARD_X0 + 30, self.axis_y - 2, BOARD_X1 - 30, self.axis_y + 2, 2, fill='ink_faint', a=0.7)
        L.poly([(BOARD_X1 - 30, self.axis_y - 12), (BOARD_X1 - 6, self.axis_y), (BOARD_X1 - 30, self.axis_y + 12)], fill='ink_faint', a=0.7)
        for i, (e, it) in enumerate(zip(self.els, p['items'])):
            x0, y0, x1, y1 = e['rect']
            cx = (x0 + x1) / 2
            a = self.card(cv, L, e, t, fill='ivory')
            if a <= 0:
                continue
            lit = self.has_focus and i == act and t > 1.0
            dim = 0.5 if (self.has_focus and i != act and t > 1.0) else 1.0
            L.line([(cx, y1), (cx, self.axis_y)], 'ink_faint', width=4, a=a)
            L.circle(cx, self.axis_y, 16, fill=tone_col(it.get('tone'), 'fill') if lit or not self.has_focus else 'navy', outline='ivory', width=4, a=a)
            with cv.container(e['key'], e['rect']):
                size, _ = fit_size(it['year'], 'display', 700, 88, x1 - x0 - 80, floor=56)
                L.text(x0 + 40, y0 + 84, it['year'], 'display', 700, size, tone_col(it.get('tone')), a=a * dim)
                size2, tlines = fit_size(it['title'], 'ui', 800, 48, x1 - x0 - 80, floor=40)
                for j, ln in enumerate(tlines[:2]):
                    L.text(x0 + 40, y0 + 140 + j * 46, ln, 'ui', 800, size2, 'ink2', a=a * dim)
                yy = y0 + 236
                for ln in it.get('lines', [])[:2]:
                    yy = self.text_block(L, x0 + 40, yy, ln, 'ui', 500, 40, 'ink_soft', x1 - x0 - 80, 2, 44, a * dim) + 4
