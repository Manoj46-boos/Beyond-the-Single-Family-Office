"""ledger_market_p1.drawers — U7: the four 'data moment' drawers the offline path dropped.

Benchmark: report U7 + Table 12 — port the engraved J.P. Morgan table, the extruded
3D decision ladder (the film's structural motif), the vault ring-fence (scored crack
lines + rotating vault dial) and the 288-company lock-up wall; each keeps the
presenter working the data (palm/point/follow/tap) through the shipped claim system.
"""
from __future__ import annotations

import math

from ledger.scenes import Scene, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, STAGE_EDGE, KICK_Y

_ACCENT = {'open': 'down_hi', 'ch1': 'brass_hi', 'ch2': 'down_hi', 'ch3': 'up_hi',
           'ch4': 'brass_hi', 'ch5': 'down_hi', 'ch6': 'up_hi', 'ch7': 'brass_hi', 'close': 'up_hi'}


def accent_of(self):
    ch = getattr(getattr(self, 'run', None), 'chapter', None)
    return _ACCENT.get(ch['id'] if ch else 'ch1', 'brass_hi')
from ledger.scenes_a import register, one_line
from ledger.style import (clamp01, ease_in_out, ease_out_back, ease_out_cubic, font, ramp,
                          text_width)
from ledger.scenes import tone_col, pop_k

TONE_FILL = {'up': 'up', 'down': 'down', 'gold': 'brass', None: 'ink_faint'}
TONE_DEEP = {'up': 'up_deep', 'down': 'down_deep', 'gold': 'brass_deep', None: 'ink_soft'}


# ── U7a: the engraved J.P. Morgan table ─────────────────────────────────────────
@register('jpmTable')
class JpmTableScene(Scene):
    PLATE = (BOARD_X0, 236.0, BOARD_X1, 700.0)

    def build(self):
        p = self.plan
        items = p['items']
        n = len(items)
        self.el('plate', self.PLATE, 0.3, pose=None)
        top, rh, gap = 306.0, 72.0, 6.0
        ts = self.times(n + 1, lead=1.2, tail=2.0)
        for i, it in enumerate(items):
            y0 = top + i * (rh + gap)
            self.el(f'row{i}', (712, y0, 1746, y0 + rh), ts[i],
                    pose=('palm' if i == 0 else 'point'), tone=it.get('tone'), stop=18.0)
        self.el('chip', (1372, 646.0, 1746, 694.0), ts[-1] + 1.0, pose='palm', stop=16.0)
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p['title'], None)
        if p.get('kicker'):
            from ledger.style import ramp as _rp, font as _fn, text_width as _tw
            k = _rp(t, 0.0, 0.6)
            f = _fn('ui', 700, 40)
            ks = p['kicker'].upper()
            while _tw(ks, f) > (BOARD_X1 - BOARD_X0) - 360 and f.size > 40:
                f = _fn('ui', 700, f.size - 2)
            L.text(BOARD_X0, KICK_Y + (1 - k) * 14, ks, 'ui', 700, f.size, accent_of(self),
                   a=k, max_w=(BOARD_X1 - BOARD_X0) - 360, key='kicker')
        a = ramp(t, 0.25, 0.5)
        if a > 0:
            L.rrect(*self.PLATE, 14, fill='ivory', a=a)
            cv.claim('jpm-plate', self.PLATE)
        items = p['items']
        with cv.container('jpm-plate', self.PLATE):
            if a > 0:
                L.rrect(BOARD_X0 + 2, 238, BOARD_X1 - 2, 300, 12, fill='navy3', a=a)
                L.text(600, 276, 'AVERAGE AUM', 'ui', 800, 44, 'ivory2', a=a)
                L.text(1744, 276, 'ALL-IN COST / YEAR', 'ui', 800, 44, 'brass_hi', anchor='rs', a=a)
            for i, (e, it) in enumerate(zip(self.els[1:1 + len(items)], items)):
                ae = ramp(t, e['t'] - 0.2, 0.45)
                if ae <= 0:
                    continue
                x0, y0, x1, y1 = e['rect']
                tone = it.get('tone')
                if i == 0:                                # the highlighted first row
                    L.rrect(x0 - 130, y0 - 6, x1, y1 + 2, 10, fill='down_deep', a=ae * 0.92)
                L.text(x0 + 12, y0 + 48, it['text'], 'ui', 700, 44, 'ink' if i else 'ivory', a=ae)
                u = clamp01((t - e['t']) / 0.7)
                L.text(x1 - 6, y0 + 48, self.count_text(it['value'], u), 'display', 700, 48,
                       'down_deep' if i == 0 else tone_col(tone, 'fill'), anchor='rs', a=ae)
                if i < len(items) - 1:
                    L.line([(x0 - 130, y1 + 4), (x1, y1 + 4)], 'ivory3', width=2, a=ae)
            ce = self.els[1 + len(items)]
            ac = ramp(t, ce['t'] - 0.2, 0.45)
            if ac > 0:
                x0, y0, x1, y1 = ce['rect']
                k = pop_k(t, ce['t'])
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                w, h = (x1 - x0) * k, (y1 - y0) * k
                L.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 14, fill='brass', a=ac)
                L.text(cx, cy + 15, 'SAVE THIS TABLE', 'ui', 800, 44, 'navy3', anchor='mm', a=ac)
            if p.get('note'):
                L.text(600, 678, p['note'], 'ui', 500, 44, 'ink_soft', a=a)
            elif items[0].get('note'):
                L.text(600, 678, items[0]['note'], 'ui', 500, 44, 'ink_soft', a=a)


# ── U7b: the extruded 3D decision ladder (the film's structural motif) ──────────
@register('ladder3D')
class Ladder3DScene(Scene):
    RUNG_Y = (640.0, 520.0, 400.0, 280.0)

    def build(self):
        p = self.plan
        items = p['items']
        n = len(items)
        ts = self.times(n, lead=1.2, tail=1.8)
        for i, it in enumerate(items):
            y0 = 250.0 + i * 118.0
            ft = it.get('focus_t', ts[i])
            t_i = ft if ft < 1e8 else ts[i]
            self.el(f'tier{i}', (900, y0, 1784, y0 + 106), t_i,
                    pose='point', target=(668, self.RUNG_Y[i]), tone=it.get('tone'), stop=20.0)
        self.presenter(CLOSE_X, 1.3)

    def active(self, t: float) -> int:
        act = 0
        for i, e in enumerate(self.els):
            if e['t'] <= t:
                act = i
        return act

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p['title'], None)
        if p.get('kicker'):
            from ledger.style import ramp as _rp, font as _fn, text_width as _tw
            k = _rp(t, 0.0, 0.6)
            f = _fn('ui', 700, 40)
            ks = p['kicker'].upper()
            while _tw(ks, f) > (BOARD_X1 - BOARD_X0) - 360 and f.size > 40:
                f = _fn('ui', 700, f.size - 2)
            L.text(BOARD_X0, KICK_Y + (1 - k) * 14, ks, 'ui', 700, f.size, accent_of(self),
                   a=k, max_w=(BOARD_X1 - BOARD_X0) - 360, key='kicker')
        act = self.active(t)
        # the extruded ladder: two slanted rails + rungs (top face light, front face deep)
        k0 = ramp(t, 0.25, 0.5)
        if k0 > 0:
            L.line([(700, 700), (660, 280)], 'brass', width=6, a=k0)
            L.line([(822, 700), (782, 280)], 'brass', width=6, a=k0)
            for i, ry in enumerate(self.RUNG_Y):
                lit = (i == act and t > 1.0)
                x_l = 700 + (660 - 700) * (700 - ry) / 420
                x_r = 822 + (782 - 822) * (700 - ry) / 420
                w = 6 + 5 * (i / 3)                    # lower rungs are deeper
                ae = clamp01(k0 * (1.0 if e_ok(self, i, t) else 0.35))
                L.rrect(x_l - 4, ry - 9, x_r + 4, ry - 2, 3, fill='brass_deep', a=ae)
                L.rrect(x_l - 4, ry - 14, x_r + 4, ry - 9, 3, fill='brass_hi' if lit else 'brass', a=ae)
                if lit:
                    L.rrect(x_l - 8, ry - 18, x_r + 8, ry - 6, 4, fill='brass_hi', a=0.35)
        # the tier cards
        items = p['items']
        for i, (e, it) in enumerate(zip(self.els, items)):
            a = self.card(cv, L, e, t, fill='ivory', accent=TONE_DEEP.get(it.get('tone')))
            if a <= 0:
                continue
            dim = 0.5 if (i != act and t > 1.2) else 1.0
            with cv.container(e['key'], e['rect']):
                x0, y0, x1, y1 = e['rect']
                L.text(x0 + 40, y0 + 44, f"{it.get('n', '')}  {it['title']}", 'ui', 800, 44,
                       'ink', a=a * dim)
                if it.get('value'):
                    L.text(x1 - 36, y0 + 44, it['value'], 'display', 700, 44,
                           tone_col(it.get('tone'), 'card'), anchor='rs', a=a * dim)
                if it.get('lines'):
                    L.text(x0 + 40, y0 + 88, '  ·  '.join(it['lines'][:1]), 'ui', 600, 44,
                           'ink_soft', a=a * dim)


def e_ok(sc, i, t):
    return sc.els[i]['t'] <= t + 1e-6


# ── U7c: the SPV vault ring-fence (scored cracks + rotating vault dial) ─────────
@register('vault')
class VaultScene(Scene):
    CARD = (700.0, 340.0, 1420.0, 560.0)
    VAULT_C = (1560.0, 450.0)

    def build(self):
        p = self.plan
        self.el('deal', self.CARD, 1.0, pose='palm', stop=18.0)
        self.el('crack', self.CARD, 5.2, pose='fist', target=(1050.0, 470.0), stop=14.0)
        self.el('vault', (self.VAULT_C[0] - 90, self.VAULT_C[1] - 90, self.VAULT_C[0] + 90, self.VAULT_C[1] + 90),
                2.6, pose='palm', stop=18.0)
        self.followers.append(('rim', 0, 'palm', self._rim_point))
        self.presenter(CLOSE_X, 1.3)

    def _rim_point(self, t: float):
        if not (1.2 <= t <= 4.6):                       # the hand traces the perimeter as it draws
            return None
        per = 2 * ((self.CARD[2] - self.CARD[0]) + (self.CARD[3] - self.CARD[1]))
        d = ease_in_out(clamp01((t - 1.2) / 3.2)) * per
        x0, y0, x1, y1 = self.CARD
        for length, seg in (((x1 - x0), lambda q: (x0 + q, y0)),
                            ((y1 - y0), lambda q: (x1, y0 + q)),
                            ((x1 - x0), lambda q: (x1 - q, y1)),
                            ((y1 - y0), lambda q: (x0, y1 - q))):
            if d <= length:
                return seg(d)
            d -= length
        return (x0, y0)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p['title'], None)
        if p.get('kicker'):
            from ledger.style import ramp as _rp, font as _fn, text_width as _tw
            k = _rp(t, 0.0, 0.6)
            f = _fn('ui', 700, 40)
            ks = p['kicker'].upper()
            while _tw(ks, f) > (BOARD_X1 - BOARD_X0) - 360 and f.size > 40:
                f = _fn('ui', 700, f.size - 2)
            L.text(BOARD_X0, KICK_Y + (1 - k) * 14, ks, 'ui', 700, f.size, accent_of(self),
                   a=k, max_w=(BOARD_X1 - BOARD_X0) - 360, key='kicker')
        # perimeter draws clockwise, then the rails sit outside the text band
        per = 2 * ((self.CARD[2] - self.CARD[0]) + (self.CARD[3] - self.CARD[1]))
        d = ease_in_out(clamp01((t - 1.2) / 3.2)) * per
        k0 = ramp(t, 0.9, 0.5)
        if k0 > 0:
            L.rrect(*self.CARD, 10, fill='ivory', a=k0)
            cv.claim('vault-card', self.CARD)
        _dash_perimeter(L, self.CARD, drawn=d, color='brass', width=4)
        with cv.container('vault-card', self.CARD):
            ae = ramp(t, 1.6, 0.6)
            if ae > 0:
                L.text((self.CARD[0] + self.CARD[2]) / 2, 470, p['inside'], 'ui', 700, 52,
                       'ink', anchor='mm', a=ae)
        # scored crack lines (the fist strike)
        ce = self.els[1]
        if t >= ce['t'] - 0.2:
            u = clamp01((t - ce['t'] + 0.2) / 0.5)
            for j, crack in enumerate(((1050, 430, 1010, 500), (1050, 460, 1105, 515), (1046, 470, 1000, 520))):
                q = clamp01(u * 1.6 - j * 0.18)
                if q > 0:
                    pts = _zig(crack, q)
                    L.line(pts, 'down_deep', width=4, a=0.9)
        # the vault dial
        ve = self.els[2]
        av = ramp(t, ve['t'] - 0.2, 0.45)
        if av > 0:
            cx, cy = self.VAULT_C
            r = 84
            k = pop_k(t, ve['t'])
            rr = r * k
            L.circle(cx, cy, rr, fill='ivory', outline='up_deep', width=8, a=av)
            L.circle(cx, cy, rr * 0.62, outline='up_deep', width=5, a=av)
            ang = math.radians(210 + 320 * ease_in_out(clamp01((t - ve['t']) / 1.6)) + (t - ve['t']) * 6)
            hx, hy = cx + math.cos(ang) * rr * 0.31, cy + math.sin(ang) * rr * 0.31
            L.line([(cx, cy), (hx, hy)], 'up_deep', width=7, a=av)
            L.circle(cx, cy, 10, fill='up_deep', a=av)
            for j in range(8):
                a2 = j * math.pi / 4
                L.line([(cx + math.cos(a2) * rr * 0.86, cy + math.sin(a2) * rr * 0.86),
                        (cx + math.cos(a2) * rr * 0.97, cy + math.sin(a2) * rr * 0.97)], 'up_deep', width=3, a=av)
            cv.claim('vault-dial', (cx - rr, cy - rr, cx + rr, cy + rr))
        # outside label + costs
        ol = ramp(t, 3.4, 0.6)
        if ol > 0:
            self.text_block(L, 1470, 592, p['outside'], 'ui', 700, 44, 'up_deep', 372, 2, 50, ol)
        cl = ramp(t, 4.6, 0.6)
        if cl > 0:
            L.text(700, 712, p['costs'], 'ui', 600, 44, 'ink_soft', a=cl, max_w=1060)
        self.source(L, t)


def _zig(crack, q: float):
    x0, y0, x1, y1 = crack
    pts = [(x0, y0)]
    for j in range(1, 5):
        u = q * j / 4
        px = x0 + (x1 - x0) * u
        py = y0 + (y1 - y0) * u + (6 if j % 2 else -6)
        pts.append((px, py))
    return pts


def _dash_perimeter(L, rect, drawn: float, color='brass', width=4, a=0.9):
    x0, y0, x1, y1 = rect
    segs = (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))
    rem = drawn
    for (ax, ay), (bx, by) in segs:
        if rem <= 0:
            break
        seg_len = math.hypot(bx - ax, by - ay)
        q = min(rem, seg_len)
        n = int(q / 26)
        for j in range(n):
            u0, u1 = j / max(1, n), (j + 0.55) / max(1, n)
            L.line([(ax + (bx - ax) * u0, ay + (by - ay) * u0),
                    (ax + (bx - ax) * u1, ay + (by - ay) * u1)], color, width=width, a=a)
        rem -= seg_len


# ── U7d: the 288-company lock-up wall ───────────────────────────────────────────
@register('wall')
class WallScene(Scene):
    WALL = (560.0, 330.0, 1180.0, 640.0)            # 32 x 9 blocks (claim-safe left column)

    def build(self):
        p = self.plan
        self.pct = float(p.get('bar', {}).get('pct', 52.0))
        self.el('wall', self.WALL, 1.0, pose='palm', stop=16.0)
        ts = self.times(2, lead=1.6, tail=1.8)
        cards = p.get('cards', [])
        for i, c in enumerate(cards[:2]):
            self.el(f'plate{i}', (1210, 258.0 + i * 240.0, 1784, 258.0 + i * 240.0 + 220.0),
                    ts[i], pose='point', tone=c.get('tone'))
        self.presenter(CLOSE_X, 1.3)

    def draw_content(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p['title'], None)
        if p.get('kicker'):
            from ledger.style import ramp as _rp, font as _fn, text_width as _tw
            k = _rp(t, 0.0, 0.6)
            f = _fn('ui', 700, 40)
            ks = p['kicker'].upper()
            while _tw(ks, f) > (BOARD_X1 - BOARD_X0) - 360 and f.size > 40:
                f = _fn('ui', 700, f.size - 2)
            L.text(BOARD_X0, KICK_Y + (1 - k) * 14, ks, 'ui', 700, f.size, accent_of(self),
                   a=k, max_w=(BOARD_X1 - BOARD_X0) - 360, key='kicker')
        aw = ramp(t, 0.9, 0.5)
        x0, y0, x1, y1 = self.WALL
        cols, rows = 32, 9
        bw = (x1 - x0 - (cols - 1) * 6) / cols
        bh = (y1 - y0 - (rows - 1) * 6) / rows
        n_total = cols * rows
        n_flip = int(round(self.pct / 100.0 * n_total))
        we = self.els[0]
        if aw > 0:
            u = clamp01((t - we['t']) / 1.4)
            cv.claim('lockup-wall', self.WALL)
            flipped = 0
            for r in range(rows):
                for c in range(cols):
                    idx = r * cols + c
                    appears = clamp01(u * 2.2 - idx / n_total * 1.2)
                    if appears <= 0:
                        continue
                    is_flip = idx < n_flip
                    fx = x0 + c * (bw + 6)
                    fy = y0 + r * (bh + 6)
                    if is_flip and u >= (idx % 16) / 16.0:
                        col = 'down' if (idx % 3) else 'down_hi'
                        flipped += 1
                    else:
                        col = 'navy3'
                    L.rrect(fx, fy, fx + bw, fy + bh, 3, fill=col, a=aw * min(1.0, appears))
            val = self.count_text(f'{self.pct:.0f}%', u)
        else:
            val = f'{self.pct:.0f}%'
        # legend strip
        lg = ramp(t, we['t'] + 1.6, 0.6)
        if lg > 0:
            L.rrect(x0, 664, x0 + 26, 690, 4, fill='down', a=lg)
            self.text_block(L, x0 + 40, 682, f'{p["bar"]["pct_label"]}  ·  {p["bar"]["label"]}',
                            'ui', 600, 44, 'ink_soft', 560, 2, 46, lg)
        # the two stat plates (right column)
        cards = p.get('cards', [])
        for i, (e, c) in enumerate(zip(self.els[1:], cards[:2])):
            a = self.card(cv, L, e, t, fill='ivory', accent=TONE_DEEP.get(c.get('tone')))
            if a <= 0:
                continue
            with cv.container(e['key'], e['rect']):
                x0e, y0e, x1e, y1e = e['rect']
                u2 = clamp01((t - e['t']) / 0.8)
                L.text(x0e + 30, y0e + 66, self.count_text(c['big'], u2), 'display', 700, 56,
                       tone_col(c.get('tone'), 'fill'), a=a)
                self.text_block(L, x0e + 30, y0e + 116, c['label'], 'ui', 600, 44, 'ink_soft',
                                x1e - x0e - 88, 2, 50, a)
        self.source(L, t)
