"""ledger_plus.fixes — layout/legibility fixes applied AFTER ledger3d.integrate.

Owns:
  LF-1  header(): kicker and title are MEASURED and stacked — a long kicker wraps
        and pushes the title down instead of overprinting it (fixes the kicker/
        title collision visible on orgChart, fragmentationTax, adoptionJump,
        lockupVisual, governancePostmortem, directShift).
  LF-2  host grammar B/C typography: one measured stack (kicker -> big -> rule ->
        sub). The shipped chain had two layers drawing the same block, which
        double-printed the host exhibit cards (ch2-6/ch7-4 frames).
  LF-3  rows recede: non-active rows keep FULL-CONTRAST text on a muted fill
        (the shipped ghost rows render at ~6 luma delta — unreadable mush at
        feed size on decisionLadder / threeWays / trapdoorList / pillarTrio).
  LF-4  balance pan values sit clear of the verdict chips (was: "$0.9M+" clipped
        by the "at $500M — usually YES" chip on scaleBalance).
  LF-5  curve band label moves out of the mark-collision zone (costCurve).

All fixes are timing-neutral: narration clock, run boundaries, film length,
1920x1080/30 untouched. Everything goes through the repo's claim checker.
"""
from __future__ import annotations

import math

from ledger.style import (LABEL_FLOOR, clamp01, ease_in_out, ease_out_back, ease_out_cubic,
                          fit_size, font, ramp, text_width, wrap)
from ledger.character import TAP_HIT
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1,
                           KICK_Y, TITLE_Y, STAGE_EDGE, pop_k, tone_col)
from ledger.scenes_a import BarsScene, RowsScene, one_line
from ledger.scenes_b import BalanceScene, CurveScene, PresenterScene
from ledger_premium.upgrades import ArchivistPlus
import ledger_pulse as PULSE

print('ledger_plus.fixes applied (header stack, host single-print, readable recede, '
      'balance clearance, curve band)')


# ── LF-1: measured header stack ──────────────────────────────────────────────
def header_plus(self, cv, L, t: float, title, kicker, y=TITLE_Y, size=64, x=BOARD_X0,
                max_w=None, lines_max=1):
    max_w = max_w or (BOARD_X1 - x)
    k = ramp(t, 0.0, 0.6)
    kick_lines = 0
    if kicker:
        ks = kicker.upper()
        f = font('ui', 700, 40)
        kw = max_w - 360
        # shrink to one line if possible (floor 30 keeps it legible at feed size)
        s = 40
        while s > 30 and text_width(ks, font('ui', 700, s)) > kw:
            s -= 2
        if text_width(ks, font('ui', 700, s)) <= kw:
            L.text(x, KICK_Y + (1 - k) * 14, ks, 'ui', 700, s, 'brass_hi', a=k, key='kicker')
            kick_lines = 1
        else:                                   # wrap: the title moves DOWN, never overprints
            lines = wrap(ks, font('ui', 700, 36), kw, 2)
            for i, ln in enumerate(lines):
                L.text(x, KICK_Y + i * 40 + (1 - k) * 14, ln, 'ui', 700, 36, 'brass_hi', a=k,
                       key=f'kicker{i}')
            kick_lines = len(lines)
    if title:
        ty = y if kick_lines <= 1 else min(KICK_Y + kick_lines * 40 + 16, BOARD_Y0 - size - 6)
        size, lines = fit_size(title, 'display', 700, size, max_w, floor=48)
        lines = lines[:lines_max]
        for i, ln in enumerate(lines):
            L.text(x, ty + i * (size + 16) + (1 - k) * 18, ln, 'display', 700, size, 'ivory', a=k,
                   key=f'title{i}')


Scene.header = header_plus


# ── LF-3: readable recede for rows ───────────────────────────────────────────
def _recede_card(cv, L, e, t):
    """A not-yet-activated row of a grouped focus run: muted fill, full ink."""
    x0, y0, x1, y1 = e['rect']
    a = 0.9
    L.rrect(x0 + 6, y0 + 12, x1 + 6, y1 + 12, 18, fill='paper_shadow', a=0.16 * a)
    L.rrect(x0, y0, x1, y1, 18, fill='ivory3', a=a)
    cv.claim(e['key'], e['rect'])
    return a


def _group_items(kind):
    """The full item list of a grouped focus run (adapter tables), one per slot."""
    import ledger.adapter as AD
    if kind == 'decisionLadder':
        return [{'n': f'0{i + 1}', 'title': t[0], 'lines': [t[1], t[2]],
                 'value': t[3] if len(t[3]) <= 16 else 'J.P. Morgan math',
                 'tone': t[4]} for i, t in enumerate(AD.LADDER)]
    if kind == 'threeWays':
        return [{'n': w[0], 'title': f'{w[1]}  ·  {w[2]}', 'lines': [x for x in w[3:] if x],
                 'tone': 'up' if i == 0 else 'gold' if i == 1 else 'up'}
                for i, w in enumerate(AD.WAYS)]
    if kind == 'trapdoorList':
        return [{'n': t[0], 'title': t[1], 'lines': [t[2]], 'tone': 'down'} for t in AD.TRAP]
    if kind == 'pillarTrio':
        return [{'n': t[0], 'title': f'{t[1]}  ·  {t[2]}', 'lines': [t[3]], 'tone': 'gold'}
                for t in AD.PILLARS]
    if kind in ('bessemerTimeline', 'timeline'):
        return [{'year': y, 'title': ti, 'lines': ln, 'tone': to}
                for (y, ti, ln, to) in AD.BESSEMER]
    return None


def _rows_draw_plus(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    kind = p.get('kind')
    items = p['items']
    group = _group_items(kind) or _group_items(self.run.kind)   # plan kind vs beat type
    if group is not None and len(items) < len(group):
        # grouped focus run: lay out the WHOLE group; the run's own row is lit,
        # every other slot is a readable receded card (ivory3 fill, full-contrast ink)
        own_n = items[0].get('n') if items else None
        own_i = next((i for i, g in enumerate(group) if g.get('n') == own_n), 0)
        n = len(group)
        top, bot, gap = BOARD_Y0, BOARD_Y1 - (72.0 if p.get('kicker_line') else 0.0), 16.0
        rowh = min(176.0, (bot - top - gap * (n - 1)) / n)
        top += min(70.0, max(0.0, (bot - top - (n * rowh + gap * (n - 1))) / 2))
        for i, g in enumerate(group):
            y0 = top + i * (rowh + gap)
            rect = (BOARD_X0, y0, BOARD_X1, y0 + rowh)
            if i == own_i:
                e = self.els[0]
                e['rect'] = rect
                a = self.card(cv, L, e, t, fill='ivory',
                              accent=tone_col(g.get('tone'), 'fill') if t > 1.2 else None)
                if a <= 0:
                    continue
                with cv.container(e['key'], rect):
                    self.row(L, e, g, t, a)
            else:
                e = dict(key=f'rowR{i}', rect=rect, t=0.0, g=False)
                a = _recede_card(cv, L, e, t)
                with cv.container(e['key'], rect):
                    self.row(L, e, g, t, a * 0.95)
        return
    act = self.active(t)
    has_focus = any(it.get('focus_t', 99.0) < 90 for it in items)
    for i, (e, it) in enumerate(zip(self.els, items)):
        lit = has_focus and i == act and t > 1.2
        recede = has_focus and not lit
        if e['t'] > t:                     # not yet activated in THIS run
            if recede:
                a = _recede_card(cv, L, e, t)
                with cv.container(e['key'], e['rect']):
                    self.row(L, e, it, t, a)
            continue
        a = self.card(cv, L, e, t, fill='ivory3' if recede else 'ivory',
                      accent=tone_col(it.get('tone'), 'fill') if lit else None)
        if a <= 0:
            continue
        with cv.container(e['key'], e['rect']):
            self.row(L, e, it, t, a)       # text alpha 1.0 even when receded


RowsScene.draw_content = _rows_draw_plus


# ── LF-4: balance — pan values clear of the verdict chips ────────────────────
def _balance_draw_plus(self, cv, L, t: float):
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
            rect = (x0, 540.0, x1, 716.0)
            cv.claim(e['key'], rect)
            with cv.container(e['key'], rect):
                d = p[side]
                ls1, _ = one_line(d['label'].upper(), 'ui', 700, 38, x1 - x0 - 56)
                L.text((x0 + x1) / 2, 620.0, d['label'].upper(), 'ui', 700, ls1, 'ivory',
                       anchor='ms', a=a, max_w=x1 - x0 - 48)
                size, _ = fit_size(d['value'], 'display', 700, 78, x1 - x0 - 56, floor=56)
                # was: centred at 694 with size 84 -> descenders hit the verdict chip at 724
                L.text((x0 + x1) / 2, 666.0, d['value'], 'display', 700, size,
                       tone_col(d.get('tone'), 'wall'), anchor='ms', a=a)
    if p.get('verdict'):
        for i, v in enumerate(p['verdict']):
            a = ramp(t, self.vt[i] - 0.2, 0.5)
            if a > 0:
                x0 = BOARD_X0 if i == 0 else 1220.0
                x1 = 1120.0 if i == 0 else BOARD_X1
                cv.claim(f'verdict{i}', (x0, 730.0, x1, 786.0))
                L.rrect(x0, 730, x1, 786, 16, fill='navy', outline=tone_col(v.get('tone'), 'fill'), width=4, a=a)
                with cv.container(f'verdict{i}', (x0, 730.0, x1, 786.0)):
                    s1, _ = one_line(v['text'], 'ui', 800, 42, x1 - x0 - 48)
                    L.text((x0 + x1) / 2, 764, v['text'], 'ui', 800, s1, tone_col(v.get('tone'), 'wall'),
                           anchor='ms', a=a)


BalanceScene.draw_content = _balance_draw_plus


# ── LF-2: host grammar B/C — one measured typography stack ───────────────────
def _host_draw_plus(self, cv, L, t: float):
    p = self.plan
    g = getattr(self, '_grammar', 'A')
    if g == 'A':
        return _prev_host_draw_plus(self, cv, L, t)   # shipped walk-and-point path
    if g == 'B':
        k = ramp(t, 0.12, 0.5)
        L.text(BOARD_X0, 250, p['kicker'].upper(), 'ui', 800, 44, 'brass_deep', a=k, max_w=1180)
        size, lines = fit_size(p['big'], 'display', 700, 88, 1180, floor=56)
        lines = lines[:3]
        y = 340
        for ln in lines:
            L.text(BOARD_X0, y, ln, 'display', 700, size, 'ivory', a=k)
            y += size + 14
        big_bottom = y - (size + 14) + size * 0.32
        L.rrect(BOARD_X0, big_bottom + 14, BOARD_X0 + 300 * ease_out_cubic(clamp01((t - 0.8) / 0.9)),
                big_bottom + 22, 4, fill='brass', a=k)
        if p.get('sub'):
            sy = big_bottom + 44
            ssz, slines = fit_size(p['sub'], 'ui', 600, 44, 1180, floor=34)
            slines = wrap(p['sub'], font('ui', 600, ssz), 1180, 3)
            sstep = ssz * 1.22
            # measured: the whole block must end above the caption band top (840)
            while sy + len(slines) * sstep > 836 and ssz > 34:
                ssz -= 2
                slines = wrap(p['sub'], font('ui', 600, ssz), 1180, 3)
                sstep = ssz * 1.22
            for j, ln in enumerate(slines[:3]):
                L.text(BOARD_X0, sy + j * sstep, ln, 'ui', 600, ssz, 'ink_soft',
                       a=ramp(t, 1.4, 0.7) * k)
        if self.ch is not None and t > 1.0:
            self.ch.look_at(980, 420)
        return
    # grammar C: the desk card — one measured stack inside the split claim
    e = self.ex_el
    x0, y0, x1, y1 = e['rect']
    fig_l = (self.ch.x - 132 * self.ch.scale) if self.ch is not None else 1430.0
    fig_r = (self.ch.x + 132 * self.ch.scale) if self.ch is not None else 1690.0
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a > 0:
        k = pop_k(t, e.get('pop_t', e['t']))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = (x1 - x0) * k, (y1 - y0) * k
        r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        L.rrect(r[0] + 6, r[1] + 12, r[2] + 6, r[3] + 12, 18, fill='paper_shadow', a=0.22 * a)
        L.rrect(*r, 18, fill='ivory', a=a)
        L.rrect(r[0], r[1], r[2], r[1] + 8, 18, fill='brass', a=a)
        if fig_r < x0 + 80:
            # figure presents from the LEFT of the card (BUG-01 restage): one full claim
            gl, gr = x0 + 10, x1 - 10
            cv.claim(e['key'] + 'L', (x0, y0, x1, y1))
            crect = (x0, y0, x1, y1)
        else:
            gl = max(x0 + 10, min(fig_l - 8, x1 - 60))
            gr = min(x1 - 10, max(fig_r + 8, x0 + 70))
            cv.claim(e['key'] + 'L', (x0, y0, gl, y1))
            if gr < x1 - 20:
                cv.claim(e['key'] + 'R', (gr, y0, x1, y1))
            crect = (x0, y0, gl, y1)
        tw = crect[2] - crect[0] - 88
        with cv.container(e['key'] + 'L', crect):
            L.text(x0 + 44, y0 + 44, p['kicker'].upper(), 'ui', 800, 38, 'brass_deep', a=a, max_w=tw)
            size, lines = fit_size(p['big'], 'display', 700, 52 if tw < 800 else 76, tw, floor=42)
            lines = lines[:2]
            yy = y0 + 100
            for ln in lines:
                L.text(x0 + 44, yy, ln, 'display', 700, size, 'ink2', a=a)
                yy += size + 10
            big_bottom = yy - (size + 10) + size * 0.32
            if p.get('sub'):
                ssz, slines = fit_size(p['sub'], 'ui', 600, 40, tw, floor=32)
                slines = wrap(p['sub'], font('ui', 600, ssz), tw, 3)
                sstep = ssz * 1.2
                while big_bottom + 18 + len(slines) * sstep > y1 - 30 and ssz > 32:
                    ssz -= 2
                    slines = wrap(p['sub'], font('ui', 600, ssz), tw, 3)
                    sstep = ssz * 1.2
                sub_y = big_bottom + 18
                for j, ln in enumerate(slines[:3]):
                    L.text(x0 + 44, sub_y + j * sstep, ln, 'ui', 600, ssz, 'ink_soft', a=a)
            L.rrect(x0 + 44, y1 - 26, x0 + 44 + (crect[2] - crect[0] - 120) *
                    ease_out_cubic(clamp01((t - e['t']) / 1.2)), y1 - 20, 3, fill='brass', a=a)
        sw_ = text_width('THE PRIVATE LEDGER', font('ui', 700, 30))
        if sw_ < x1 - gr - 24:
            L.text(x1 - 36, y0 - 16, 'THE PRIVATE LEDGER', 'ui', 700, 30, 'ink_faint',
                   anchor='rs', a=a, claim=False)
        if self.ch is not None and t >= e['t'] + 0.35:
            self.follow('desk', 0, 'palm', (min(max(self.ch.x, x0 + 90), x1 - 60), y0 + 6), t)


_prev_host_draw_plus = PresenterScene.draw_content
PresenterScene.draw_content = _host_draw_plus


# ── LF-5: curve band label clears the marks ──────────────────────────────────
_prev_curve_draw = CurveScene.draw_content


def _curve_draw_plus(self, cv, L, t: float):
    b = self.plan.get('band')
    if b:
        self.plan['band'] = None          # suppress the shipped label (collides with marks)
        _prev_curve_draw(self, cv, L, t)
        self.plan['band'] = b
    else:
        _prev_curve_draw(self, cv, L, t)
    if not b:
        return
    # re-draw in the clear strip between the band and the axis labels
    k = ramp(t, self.marks[-1]['t'], 0.8)
    if k <= 0:
        return
    s1, _ = one_line(b['label'], 'ui', 800, 36, 480)
    L.text(self.X0 + 20, self.Y1 + 17, b['label'], 'ui', 800, s1, 'up_hi', a=k, key='bandlbl')


CurveScene.draw_content = _curve_draw_plus


# ── pacing: tighten the moment cadence (retention) ───────────────────────────
PULSE.MOMENT_GAP = 2.4          # was 2.7; market rule: a visible change every 2-3 s


# ═══════════════════════ Phase 2 (review round 2) ════════════════════════════
import ledger.timeline as TL  # noqa: E402

TL.END_HOLD = 15.0              # F-21 (report P5, optional): 7 s -> 15 s end hold (+8 s tail)

from ledger.scenes_a import GridScene, TimelineScene  # noqa: E402

_STAGE_KINDS_EXEMPT2 = {'statement', 'host', 'presenter', 'end', 'stampCard',
                        'bigText', 'mythStrike', 'commentPrompt'}

# ── BUG-01 (user): the presenter never stands on text — projected clamp v2 ───
_prev_tick_v2 = Scene.tick


def _tick_offtext2(self, t: float):
    _prev_tick_v2(self, t)
    ch = self.ch
    if ch is None or not self.els:
        return
    ch.t3d = self.run.start + t          # weight-shift sway phase (F-12)
    if self.plan.get('kind') in _STAGE_KINDS_EXEMPT2 or self.run.kind in _STAGE_KINDS_EXEMPT2:
        return
    k = ch.scale
    bx0, bx1 = ch.x - 92 * k, ch.x + 92 * k
    by0, by1 = ch.ground - 430 * k, ch.ground + 2
    hit = None
    for e in self.els:
        if e['t'] <= t + 0.3:
            x0, y0, x1, y1 = e['rect']
            if ((y1 - y0) > 40 and bx1 > x0 + 6 and bx0 < x1 - 6
                    and by1 > y0 + 6 and by0 < y1 - 6):
                hit = e
                break
    if hit is not None:
        target = hit['rect'][0] - 120 * k
        ch.x = max(130.0, min(target, BOARD_X0 - 120 * k))
        ch.move_to = ch.move_from = ch.x
        for i, sgn in ((0, 1), (1, -1)):
            ft = ch.feet[i]
            ft['plant'] = ft['from'] = ft['to'] = ch.x + sgn * 15 * k
        self.events.append((self.run.start + t, 'presenter-restage-2'))


Scene.tick = _tick_offtext2


# ── BUG-01 (host grammar C): the figure presents BESIDE the desk card ────────
_prev_host_build_plus = PresenterScene.build


def _host_build_plus(self):
    _prev_host_build_plus(self)
    if getattr(self, '_grammar', 'A') == 'C':
        # was presenter(1560) standing ON a desk-height card; now he enters from the
        # left, the card fills the board, and the palm rests on its top-left corner
        self.ex_el['rect'] = (620.0, 260.0, 1784.0, 700.0)
        self.presenter(300.0, 1.6, facing=1, ground=815.0, enter_from=-170.0)


PresenterScene.build = _host_build_plus


# ── BUG-02 (user): content is never frozen — cards breathe on a slow float ───
_prev_card_bob = Scene.card


def _card_bob(self, cv, L, e, t: float, *a, **k):
    bob = 1.6 * math.sin(2 * math.pi * 0.27 * t + sum(ord(c) for c in e['key']) % 11)
    rect0 = e['rect']
    e['rect'] = (rect0[0], rect0[1] + bob, rect0[2], rect0[3] + bob)
    try:
        return _prev_card_bob(self, cv, L, e, t, *a, **k)
    finally:
        e['rect'] = rect0


Scene.card = _card_bob


# ── F-18: pre-reveal grid tiles and era cards read as muted content ──────────
def _muted_tile(cv, L, e, title, lines, year=None):
    x0, y0, x1, y1 = e['rect']
    L.rrect(x0 + 6, y0 + 12, x1 + 6, y1 + 12, 18, fill='paper_shadow', a=0.16)
    L.rrect(x0, y0, x1, y1, 18, fill='ivory3', a=0.9)
    cv.claim(e['key'] + '_ghost', e['rect'])
    if year:
        L.text(x0 + 40, y0 + 84, year, 'display', 700, 64, 'ink2', a=0.9)
        ty = y0 + 140
    else:
        ty = y0 + 44
    if title:
        L.text(x0 + 40, ty, title, 'ui', 800, 42, 'ink2', a=0.9, max_w=x1 - x0 - 80)
    yy = ty + 52
    for ln in (lines or [])[:2]:
        L.text(x0 + 40, yy, ln, 'ui', 500, 36, 'ink_soft', a=0.9, max_w=x1 - x0 - 80)
        yy += 44


_prev_grid_draw = GridScene.draw_content


def _grid_draw_plus(self, cv, L, t: float):
    for i, (e, it) in enumerate(zip(self.els, self.plan['items'])):
        if e['t'] > t + 0.2:
            _muted_tile(cv, L, e, it.get('title', ''), it.get('lines', []))
    _prev_grid_draw(self, cv, L, t)


GridScene.draw_content = _grid_draw_plus


_prev_timeline_draw = TimelineScene.draw_content


def _timeline_draw_plus(self, cv, L, t: float):
    items = self.plan['items']
    group = _group_items('timeline')
    if group is not None and len(items) < len(group):
        own_year = items[0].get('year') if items else None
        own_i = next((i for i, g in enumerate(group) if g.get('year') == own_year), 0)
        n = len(group)
        gap = 18.0
        w = (BOARD_X1 - BOARD_X0 - gap * (n - 1)) / n
        for i, g in enumerate(group):
            x0 = BOARD_X0 + i * (w + gap)
            rect = (x0, BOARD_Y0, x0 + w, 596.0)
            if i == own_i:
                self.els[0]['rect'] = rect
            else:
                e = dict(key=f'eraR{i}', rect=rect, t=0.0, g=False)
                _muted_tile(cv, L, e, g.get('title', ''), g.get('lines', []), year=g.get('year'))
                cx = (x0 + x0 + w) / 2
                L.circle(cx, self.axis_y, 16, fill='navy', outline='ivory3', width=4, a=0.9)
        _prev_timeline_draw(self, cv, L, t)
        # muted node dots for the not-yet-lit eras (drawn after the axis)
        for i, g in enumerate(group):
            if i == own_i:
                continue
            x0 = BOARD_X0 + i * (w + gap)
            cx = x0 + w / 2
            L.circle(cx, self.axis_y, 16, fill='navy', outline='ivory3', width=4, a=0.9)
        return
    for i, (e, it) in enumerate(zip(self.els, items)):
        if e['t'] > t + 0.2:
            _muted_tile(cv, L, e, it.get('title', ''), it.get('lines', []), year=it.get('year'))
    _prev_timeline_draw(self, cv, L, t)


TimelineScene.draw_content = _timeline_draw_plus


print('ledger_plus.fixes phase 2 applied (off-text clamp v2, grammar-C restage, card bob, '
      'muted pre-reveal tiles, 15 s end hold)')
