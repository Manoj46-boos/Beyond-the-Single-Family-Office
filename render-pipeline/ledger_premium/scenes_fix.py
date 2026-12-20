"""Scene-level fixes and interaction upgrades (applied by importing this module).

Every fix is a targeted method replacement on the repo's own scene classes,
so the repo's layout checker still guards the results.
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from ledger.character import TAP_HIT
from ledger.scenes import (BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, FPS, GROUND, Scene, STAGE_EDGE,
                           _STOP, ease_out_cubic, fit_size, font, pop_k, ramp, text_width, tone_col, wrap)
from ledger.scenes_a import BarsScene, GridScene, RowsScene, StatScene, TimelineScene, VersusScene, ZonesScene, one_line
from ledger.scenes_b import (BalanceScene, ChapterCard, CurveScene, EndScene, MythScene, NetworkScene,
                             PresenterScene, PromptScene, RingScene, ScatterScene, StatementScene)
from ledger.style import LABEL_FLOOR, clamp01, ease_in_out, ease_out_back, lerp

from .upgrades import ArchivistPlus

# the upgraded presenter everywhere, including chapter cards
def _make_presenter_plus(self, x=CLOSE_X, scale=1.3, facing=1, enter_from=None, ground=GROUND, dur=0.95):
    self.ch = ArchivistPlus(x, ground, scale, facing)
    if enter_from is not None:
        self.ch.x = enter_from
        self.ch.move_from, self.ch.move_to, self.ch.move_t0, self.ch.move_dur = enter_from, x, 0.05, dur
        self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = enter_from + 34 * scale
        self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = enter_from - 34 * scale


Scene.presenter = _make_presenter_plus

# Scene.draw with camera-override support and the frozen grain removed
# (render_up composites a moving grain plate after the draw instead).
from ledger.scenes import ease_in_out, clamp01 as _c01  # noqa: E402
from ledger.style import clamp01  # noqa: E402,F811


def _scene_draw(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = _c01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u)
        cv.cam_dx, cv.cam_dy = 0.0, 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        L.line([(self.ch.x - 150 * k, GROUND + 2), (self.ch.x + 130 * k, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    if self.ch is not None:
        self.ch.draw(L, claim_key='presenter')
    self.source(L, t)
    L.commit()


Scene.draw = _scene_draw

# F-01 fix (review): these two lines froze the 2D factory as class attributes on
# StatementScene and PresenterScene, shadowing every later Scene.presenter patch —
# including ledger3d.integrate's 3D factory. Both classes inherit Scene.presenter
# (set above), which is the correct and patchable path. Guarded by test_contract.py.

_OrigChapterCardInit = ChapterCard.__init__


def _chapter_card_init(self, card: dict, label: str):
    _OrigChapterCardInit(self, card, label)
    self.ch = ArchivistPlus(400.0, GROUND, 1.3, 1)
    self.ch.x = -170.0
    self.ch.move_from, self.ch.move_to, self.ch.move_t0, self.ch.move_dur = -170.0, 400.0, 0.05, 0.9
    self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = -170.0 + 44
    self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = -170.0 - 44


ChapterCard.__init__ = _chapter_card_init


# ── 1. Bars: tap the bar's real top edge, not its nominal rect top ───────────
def _bars_tick(self, t: float):
    self.t = t
    for i, e in enumerate(self.els[:len(self.plan['bars'])]):
        if not e['g'] and t >= e['t'] - TAP_HIT:
            top = self.base_y - self.bar_h(i, t) if t >= e['t'] else self.base_y - 12
            self.interact(e, target=(e['rect'][0] + 4, max(top, self.base_y - self.max_h)))
    for key, hand, pose, fn in self.followers:
        pt = fn(t)
        if pt is not None:
            self.follow(key, hand, pose, pt, t)
    self.idle_gesture(t)


BarsScene.tick = _bars_tick


# ── 2. Curve: mark labels on a collision-free rail ──────────────────────────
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
            if i in (0, 2, 3, 4, len(self.pts) - 1):
                L.text(x - 22, y - 22, f"{p['points'][i][1]:g}%", 'ui', 800, 44, 'ivory', anchor='rs')
    # marks: value labels stacked in a right-hand rail (fixed 56 px pitch, no collisions)
    rail_y = 300.0
    for i, (m, e) in enumerate(zip(self.marks, self.mark_els)):
        k = ramp(t, m['t'], 0.5)
        if k <= 0:
            continue
        L.circle(m['x'], m['y'], 26 * pop_k(t, m['t']), outline='brass_hi', width=6)
        s1, _ = one_line(m['label'], 'ui', 800, 40, 300)
        L.text(self.X1 + 4, rail_y, m['label'], 'ui', 800, s1, 'brass_hi', anchor='rs', a=k,
               key=f'marklab{i}')
        L.line([(m['x'], m['y']), (self.X1 - 6, rail_y - 8)], 'brass_hi', width=2.5, a=0.5 * k)
        rail_y += 56.0
    if p.get('band'):
        b = p['band']
        L.rrect(self.X0 - 10, self.yp(b['to']) - 4, self.X1 + 10, self.yp(b['from']) + 4, 8,
                fill='up', a=0.16 * ramp(t, self.marks[-1]['t'], 0.8))
        L.text(self.X0 + 20, self.yp(b['to']) - 16, b['label'], 'ui', 800, 40, 'up_hi',
               a=ramp(t, self.marks[-1]['t'], 0.8))


CurveScene.draw_content = _curve_draw


# ── 3. Network: radially fitted hub text, satellites fully inside the board ──
def _fit_circular(text: str, r: float) -> tuple[int, list[str]]:
    """Largest size (>=30) whose wrapped lines all fit the circle's chords."""
    for size in (44, 40, 36, 32, 30):
        f = font('ui', 800, size)
        lines = wrap(text, f, 1.62 * r, 3)
        if len(lines) <= 1 and text_width(lines[0], f) <= 1.30 * r:
            return size, lines
        if len(lines) == 2 and max(text_width(x, f) for x in lines) <= 1.72 * r:
            return size, lines
        if len(lines) == 3 and max(text_width(x, f) for x in lines) <= 1.52 * r:
            return size, lines
    return 30, wrap(text, font('ui', 800, 30), 1.62 * r, 3)


def _network_draw(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    hx, hy, hr = self.hub
    hub = self.els[0]
    a = ramp(t, hub['t'] - 0.2, 0.4)
    if a > 0:
        L.circle(hx, hy, hr * pop_k(t, hub['t']), fill='brass', a=a)
        with cv.container('hub', hub['rect']):
            size, lines = _fit_circular(p['hub'], hr)
            y0l = hy - (len(lines) - 1) * size * 1.15 / 2
            for j, ln in enumerate(lines):
                L.text(hx, y0l + j * size * 1.15 + size * 0.36, ln, 'ui', 800, size, 'navy3', anchor='mm', a=a)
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
        L.line([(hx + dx / d * hr, hy + dy / d * hr), (x - dx / d * 138 * k, y - dy / d * 138 * k)],
               'brass_hi', width=6, a=k)
        L.circle(x, y, 138 * pop_k(t, e['t']), fill='ivory', a=k)
        with cv.container(e['key'], e['rect']):
            size, lines = _fit_circular(s['title'], 138)
            y0l = y - (len(lines) - 1) * size * 1.15 / 2
            for j, ln in enumerate(lines):
                L.text(x, y0l + j * size * 1.15 + size * 0.36, ln, 'ui', 800, size, 'ink2', anchor='mm', a=k)
    a = ramp(t, self.soft_t, 0.5)
    if a > 0 and p.get('software'):
        x0, y0, x1, y1 = self.soft_rect
        cv.claim('soft', self.soft_rect)
        L.rrect(x0, y0, x1, y1, 16, fill='navy', outline='ink_faint', width=3, a=a)
        with cv.container('soft', self.soft_rect):
            _ls = 34                                 # label fits ONE line (floor 20): no overlap below
            while _ls > 20 and text_width(p.get('software_label', ''), font('ui', 800, _ls)) > x1 - x0 - 64:
                _ls -= 2
            L.text(x0 + 32, y0 + 34, p.get('software_label', ''), 'ui', 800, _ls, 'brass_hi', a=a,
                   max_w=x1 - x0 - 64)
            self.text_block(L, x0 + 32, y0 + 74, '  ·  '.join(p['software']), 'ui', 600, 40, 'ivory',
                            x1 - x0 - 64, 2, 44, a)


def _network_build(self):
    import math as _m
    p = self.plan
    self.hub = (700.0, 470.0, 150.0)
    sats = p['items']
    ts = self.times(len(sats) + 2, lead=1.4)
    self.el('hub', (550, 320, 850, 620), ts[0], pose='hold')
    # satellite centres moved so a 138 px circle never leaves the board or the title band
    self.sat_pos = [(1230, 380), (1530, 520), (1180, 640)][:len(sats)]
    for i, s in enumerate(sats):
        x, y = self.sat_pos[i]
        self.el(f'sat{i}', (x - 138, y - 138, x + 138, y + 138), ts[i + 1], pose=None)
    self.soft_t = ts[-1]
    self.soft_rect = (BOARD_X0, 680.0, 1000.0, 812.0)
    self.presenter(CLOSE_X, 1.3)


NetworkScene.build = _network_build
NetworkScene.draw_content = _network_draw


# ── 4. Myth: strike lines clipped inside the card, origin line readable ──────
def _myth_draw(self, cv, L, t: float):
    p = self.plan
    m = self.els[0]
    shake = pulse_shake(t, m['t'])
    a = self.card(cv, L, m, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = m['rect']
        with cv.container(m['key'], m['rect']):
            s1, _ = one_line(p['myth'], 'display', 700, 64, x1 - x0 - 80)
            myth = p['myth']
            L.text((x0 + x1) / 2 + shake, y0 + 80, myth, 'display', 700, s1, 'ink2', anchor='ms', a=a)
            # strikes: bounded diagonals INSIDE the card, drawn under the origin line
            tw = min(text_width(myth, font('display', 700, s1)), x1 - x0 - 120)
            for i, s in enumerate(self.els[1:]):
                if t > s['t']:
                    k = ramp(t, s['t'], 0.35)
                    y = y0 + 58 + i * 26
                    lx = (x0 + x1) / 2 - tw / 2
                    L.line([(lx, y + 22), (lx + tw * k, y - 6)], 'down', width=10, a=0.85)
            if p.get('origin'):
                L.text(x0 + 40, y1 - 14, p['origin'], 'ui', 600, 40, 'ink_soft',
                       a=ramp(t, m['t'] + 1.2, 0.6), max_w=x1 - x0 - 80)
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


def pulse_shake(t: float, t0: float) -> float:
    u = (t - t0 - 0.3) / 0.5
    if u <= 0 or u >= 1:
        return 0.0
    return math.sin(math.pi * u) * 8


MythScene.draw_content = _myth_draw


# ── 5. Presenter scene: underline under the text, never through descenders ───
def _presenter_draw(self, cv, L, t: float):
    p = self.plan
    e = self.ex_el
    # S-18: the exhibit card sizes itself to its content (same rule as boost U-02
    # grammar C) so no text line can run into the brass rule or off the card
    x0, y0, x1, y1 = e['rect']
    bsize, blines = fit_size(p['big'], 'display', 700, 76, x1 - x0 - 88, floor=48)
    blines = blines[:3]
    sub_lines = 3 if p.get('sub') else 0
    content_h = 66 + 40 + len(blines) * (bsize + 10) + (16 + sub_lines * 44 * 1.18 if sub_lines else 0) + 40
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
                f = font('ui', 600, sub_size)
                while text_width(p['sub'], f) > (x1 - x0 - 88) * 3 and sub_size > 36:
                    sub_size -= 2
                    f = font('ui', 600, sub_size)
                ty = self.text_block(L, x0 + 44, ty, p['sub'], 'ui', 600, sub_size, 'ink_soft',
                                     x1 - x0 - 88, 3, sub_size * 1.18, a)
            ry = min(ty + 6, y1 - 18)
            L.rrect(x0 + 44, ry, x0 + 44 + (x1 - x0 - 88) * ease_out_cubic(clamp01((t - e['t']) / 1.2)),
                    ry + 6, 3, fill='brass', a=a)


PresenterScene.draw_content = _presenter_draw


# ── 6. Statement: punch container big enough for its own text ────────────────
def _statement_draw(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.35, 0.8)
    size, lines = fit_size(p['lines'][0], 'display', 700, 140, 1330, floor=96)
    for j, ln in enumerate(lines[:2]):
        L.text(150, 300 + j * (size + 16) + (1 - k) * 26, ln, 'display', 700, size, 'ivory', a=k)
    if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.0:
        # brass spotlight pool under the entering presenter (statement staging)
        px = self.ch.x
        for r, aa in ((160, 0.045), (112, 0.055), (70, 0.065)):
            L.circle(px, GROUND + 4, r, fill='brass', a=aa)
    e = self.punch
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a > 0:
        kk = ease_out_back(clamp01((t - e['t'] + 0.2) / 0.5), 1.2)
        f = font('ui', 800, 76)
        ls = wrap(p['lines'][1], f, 1330, 2)
        with cv.container('punch', (150, 530, 1490, 820)):
            for j, ln in enumerate(ls):
                L.text(150 + (1 - kk) * -20, 610 + j * 92, ln, 'ui', 800, 76, 'brass_hi', a=a)
            L.rrect(150, 620 + (len(ls) - 1) * 92 + 20,
                    150 + min(1330, max(text_width(x, f) for x in ls)) * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7)),
                    620 + (len(ls) - 1) * 92 + 30, 5, fill='brass', a=a)
        if self.reaction and not getattr(self, '_reacted', False) and t >= e['t'] - 0.1 and self.ch is not None:
            self._reacted = True
            self.ch.react(self.reaction, self.ch.t)


StatementScene.draw_content = _statement_draw


# ── 7. Duplicate badge numbers (multi-family rows) get renumbered ────────────
from ledger.adapter import plan_for as _plan_for  # noqa: E402


def plan_for_fixed(run):
    plan = _plan_for(run)
    items = plan.get('items')
    if plan.get('kind') == 'rows' and isinstance(items, list) and items:
        ns = [it.get('n') for it in items if isinstance(it, dict)]
        if any(n and ns.count(n) > 1 for n in ns):
            for i, it in enumerate(items):
                if isinstance(it, dict) and it.get('n'):
                    it['n'] = f'0{i + 1}'
        # AUDIT FIX PY-09: _starts() maps per-BEAT sentence starts, so in a
        # grouped focus run with more items than beats the tail items get
        # focus_t = 99.0 and NEVER appear (the trapdoor's "And fourth" row).
        # A row whose focus_t lies beyond the run is re-anchored to the first
        # sentence that names it (keyword = the row title's first word).
        for it in items:
            if not isinstance(it, dict) or 'focus_t' not in it:
                continue
            ft = it['focus_t']
            if ft <= run.dur - 1.0:
                continue
            kw = str(it.get('title', '')).split()[0].lower().strip(',.;:')
            if not kw:
                continue
            for (t0, _d, text, _w) in run.sentences:
                if kw in text.lower():
                    it['focus_t'] = max(0.8, t0 - 0.35)
                    break
    return plan


# ── 8. Reveal sync: sentence-anchored reveals land 0.35 s early so the element
#      is fully on screen when the narration names it (trapdoor "And fourth") ──
_OrigTimes = Scene.times


def _times_early(self, n: int, lead: float = 1.3, tail: float = 1.8, min_gap: float = 1.7, early: float = 0.35):
    ss = self.sents
    avail = self.dur - lead - tail
    if n <= 1:
        return _OrigTimes(self, n, lead, tail, min_gap)
    even = [lead + i * avail / (n - 1) for i in range(n)]
    if len(ss) <= n:
        # one sentence (or fewer) per item: anchor item i to the sentence that
        # names it, trailing items follow at 1.4 s steps (the multi-family
        # office case: 5 rows, 4 sentences — row 5 sat past the run's end)
        out = []
        for i in range(n):
            base = ss[min(i, len(ss) - 1)] - early + max(0, i - len(ss) + 1) * 1.4
            t_i = max(0.8, base)
            if out and t_i < out[-1] + 0.9:
                t_i = out[-1] + 0.9
            out.append(min(t_i, self.dur - tail * 0.6))
        return out
    if len(ss) >= n + 1:
        out = []
        for i in range(n):
            cand = ss[i + 1] if i + 1 < len(ss) else even[i]
            t_i = max(out[-1] + min_gap if out else lead, min(cand, even[i] + 2.5)) - early
            out.append(max(0.6, t_i))
        if all(b - a >= min_gap * 0.8 for a, b in zip(out, out[1:])) and out[-1] < self.dur - tail * 0.6:
            return out
    return even


Scene.times = _times_early


# ── 9. Stat cards: when the narration has one sentence per card (no spare
#      sentence to anchor on), land every card just after the sentence that
#      names the numbers instead of an even spread across the whole run ───────
_OrigStatBuild = StatScene.build


def _stat_build(self):
    _OrigStatBuild(self)
    cards = getattr(self, 'cards', None)
    n = len(cards or [])
    if n >= 2 and len(self.sents) < n + 1:
        s0 = self.sents[1] if len(self.sents) > 1 else 1.5
        last_ok = self.dur - 2.0
        for i, e in enumerate(self.els[:n]):
            e['t'] = min(last_ok, s0 + 0.25 + i * 1.4)


StatScene.build = _stat_build


# ── 10. Statement scenes: the presenter enters at stage scale (1.15, was 0.95)
#        with a brass spotlight pool under his feet — no more tiny figure in a
#        dead frame ────────────────────────────────────────────────────────────
_OrigStatementBuild = StatementScene.build


def _statement_build(self):
    _OrigStatementBuild(self)
    self.ch = ArchivistPlus(2120.0, GROUND, 1.15, -1)
    # P-2: the figure is on screen within the first second — no figure-less opening frames
    self.ch.move_from, self.ch.move_to, self.ch.move_t0, self.ch.move_dur = 2120.0, 1700.0, min(getattr(self, 't2', 1.9) - 1.2, 0.55), 0.95
    self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = 2120.0 + 39
    self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = 2120.0 - 39


StatementScene.build = _statement_build
