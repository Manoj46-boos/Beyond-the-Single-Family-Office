"""S6-B1 — dramatize the opening hook: the Archegos ledger tower collapses.

Review evidence: the cold open (0-20.2 s, beat `open-0`) showed a hero number
and a stat card but no visual story for "the fastest destruction of private
wealth ever recorded" (storyboard role: hook states the number, doesn't
dramatize it). Benchmark: the genre's opening hook must land in the first
seconds with a visual event (air.io channel study; ajaxcreative retention
guide — the first 30 s carry the video).

What draws: a tower of five ivory ledger plates (brass edges, ruled ink
lines) stands in the free right zone (x 1560-1890, y 96-620 — measured clear
of the hero claim x1=1540, the hours card y0=630 and the Principal's desk).
From t=0.9 s the plates tumble one by one (staggered 0.42 s), fall with an
ease-in drop, one bounce, drift into a scattered pile, and stay as the
aftermath at 0.55 alpha for the rest of the beat — the metaphor ages with the
narration. Deterministic (parametric in t, no scene state), claim-safe, and
timing-neutral: nothing moves on the narration clock.

Verified: BEFORE/AFTER frames at 2.5 s / 5 s / 8 s of the shipped window.
"""
from __future__ import annotations

import math

from ledger.scenes_a import StatScene
from ledger.style import clamp01, ease_out_cubic

# plate i: (fall start, drift dx, final tilt deg, pile y)
_PLATES = tuple((0.9 + i * 0.42, dx, tilt, 360.0 + i * 14.0)
                for i, (dx, tilt) in enumerate(((-25.0, -12.0), (-8.0, 9.0), (8.0, -7.0),
                                                (24.0, 14.0), (40.0, -16.0))))
_TOWER_X = 1670.0
_TOWER_TOP = 120.0
_PLATE_W, _PLATE_H = (184.0, 26.0)
_CLAIM = (1548.0, 96.0, 1790.0, 440.0)


def _plate_state(i, t):
    t0, drift, tilt, yland = _PLATES[i]
    y0 = _TOWER_TOP + i * 30.0
    x0 = _TOWER_X - i * 6.0
    if t < t0:
        return (x0, y0, 0.0, 0.0, 0.0)
    u = clamp01((t - t0) / 0.62)
    fall = u * u                                   # gravity feel
    y = y0 + (yland - y0) * fall
    x = x0 + drift * ease_out_cubic(u)
    th = tilt * fall                                # tumble into the final tilt
    a = 0.95
    if u >= 1.0:                                    # landed: bounce, then rest
        e = t - (t0 + 0.62)
        y = yland - 24.0 * math.exp(-e * 5.5) * abs(math.sin(e * 13.0))
        x = x0 + drift
        th = tilt
        a = 0.55 + 0.12 * math.exp(-e * 3.0)
    return (x, y, th, a, u)


def _draw_plate(L, x, y, th_deg, w, h, a):
    th = math.radians(th_deg)
    ca, sa = math.cos(th), math.sin(th)

    def corner(dx, dy):
        return (x + dx * ca - dy * sa, y + dx * sa + dy * ca)

    pts = [corner(-w / 2, -h / 2), corner(w / 2, -h / 2), corner(w / 2, h / 2), corner(-w / 2, h / 2)]
    L.poly(pts, fill='ivory', a=a)
    L.poly(pts, outline='brass_deep', width=2, a=min(1.0, a + 0.05))
    for k in (-0.25, 0.05):                         # ruled ledger lines
        p1, p2 = corner(-w / 2 + 10, k * h), corner(w / 2 - 10, k * h)
        L.line([p1, p2], 'ink_soft', width=1.6, a=0.35 * a)


def _collapse(self, cv, L, t: float):
    if t < 0.85 or t > 19.5:
        return
    cv.claim('collapse', _CLAIM, allow_edge=True)
    for i in range(5):
        x, y, th, a, u = _plate_state(i, t)
        if a <= 0.01:
            continue
        _draw_plate(L, x, y, th, _PLATE_W - i * 16.0, _PLATE_H, a)
        if u >= 1.0:                                # dust puff on landing
            e = t - (_PLATES[i][0] + 0.62)
            if 0.0 <= e < 0.5:
                r = 26.0 + 44.0 * ease_out_cubic(e / 0.5)
                L.ellipse(x - r, y + 6.0 - r * 0.3, x + r, y + 6.0 + r * 0.3, fill='ivory2',
                          a=0.20 * (1.0 - e / 0.5))


_prev_stat_draw = None


def _stat_draw_hook(self, cv, L, t: float):
    bid = self.run.beats[0]['id'] if self.run.beats else ''
    if bid == 'open-0':
        _collapse(self, cv, L, t)
    return _prev_stat_draw(self, cv, L, t)


def apply():
    global _prev_stat_draw
    if _prev_stat_draw is not None:
        return
    _prev_stat_draw = StatScene.draw_content
    StatScene.draw_content = _stat_draw_hook
