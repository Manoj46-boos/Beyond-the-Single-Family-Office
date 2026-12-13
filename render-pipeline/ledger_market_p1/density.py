"""ledger_market_p1.density — S10 / U11: empty quadrants get the repo's own fillers.

Benchmark: report U11 — statements (the priority) and two-card stat scenes gain a
dot band + a mini sparkline in the empty lower board strip; the claim checker's
occupancy audit is added alongside the collision audit (logs, never fails).
"""
from __future__ import annotations

import math

import ledger.style as S
from ledger.scenes import Scene, BOARD_X0, BOARD_X1
from ledger.style import clamp01, ease_out_cubic, ramp

FILL_KINDS = {'statement', 'stat', 'stampCard'}
BAND = (BOARD_X0 + 40, 692.0, BOARD_X1 - 40, 772.0)     # the free strip under board content


def _dot_band(L, rect, t: float, a: float):
    x0, y0, x1, y1 = rect
    rows, cols = 2, 26
    w, h = (x1 - x0) / cols, (y1 - y0) / rows
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            k = clamp01(t / 0.8 - idx * 0.012)
            if k <= 0:
                continue
            lit = (idx * 7) % 11 == 3                    # a sparse data pattern
            rr = 4.2 if lit else 3.0
            L.circle(x0 + c * w + w / 2, y0 + r * h + h / 2, rr,
                     fill='brass' if lit else 'ink_faint', a=a * k * (0.85 if lit else 0.5))


def _sparkline(L, x0, y0, x1, y1, t: float, a: float):
    pts = []
    n = 14
    for j in range(n):
        u = j / (n - 1)
        wobble = math.sin(u * 6.2 + 1.1) * 0.5 + math.sin(u * 13.7) * 0.22
        v = 0.32 + 0.5 * u + wobble * 0.16
        pts.append((x0 + (x1 - x0) * u, y1 - (y1 - y0) * clamp01(v)))
    k = ease_out_cubic(clamp01(t / 1.1))
    m = max(2, int(n * k))
    if m >= 2:
        L.line(pts[:m], 'brass_hi', width=4, a=a)
        L.circle(pts[m - 1][0], pts[m - 1][1], 5.5, fill='brass', a=a)
        L.line([(x0, y1), (x1, y1)], 'ink_faint', width=2, a=a * 0.7)


_draw_chain2 = Scene.draw


def _draw_density(self, cv, t_abs: float):
    _draw_chain2(self, cv, t_abs)
    try:
        kind = getattr(self, 'plan', {}).get('kind')
        t = max(0.0, t_abs - self.run.start)
        if kind in FILL_KINDS and t > 2.2 and self.ch is not None:
            a = ramp(t, 2.2, 0.8)
            if a > 0:
                L = cv.layer()
                _sparkline(L, BAND[0], BAND[1] + 6, BAND[0] + 330, BAND[3], t - 2.2, a)
                _dot_band(L, (BAND[0] + 380, BAND[1], BAND[2], BAND[3]), t - 2.2, a)
                L.commit()
    except Exception:
        pass


def occupancy(cv) -> float:
    """Rough claimed-ink coverage of the board region (the U11 audit metric)."""
    bx0, by0, bx1, by1 = 560.0, 236.0, 1784.0, 780.0
    area = 0.0
    for _k, (x0, y0, x1, y1) in cv.claims:
        w = max(0.0, min(x1, bx1) - max(x0, bx0))
        h = max(0.0, min(y1, by1) - max(y0, by0))
        area += w * h
    return area / ((bx1 - bx0) * (by1 - by0))


def install():
    Scene.draw = _draw_density
    print('ledger_market_p1.density applied (S10/U11: statement+stat fillers, occupancy audit)')

install()
