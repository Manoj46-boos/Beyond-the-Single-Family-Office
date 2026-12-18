"""S6-D1 — the room system: every scene gets a setting, props and depth.

Review evidence: all 9 chapters play on one flat navy wall ("Background and
prop illustrator: 4.5/10 — one empty wall for 22 minutes"). This module draws
a shared "night-bank room" under every scene, keyed by chapter so the era and
topic read visually:

  * wall paneling  — tall brass hairlines + a dado rail (architecture, not texture);
  * window glow    — a warm lamp pool upper-left, the room's light source;
  * skirting       — a floor band with a brass skirting line at the figure's ground;
  * one era prop   — a small wall piece per chapter (ticker tape, framed portrait,
                     abacus stack, data grid, seal shelf), always in the left
                     margin (x <= 132) so it never competes with board content.

Everything is underlay: alpha <= 0.12, no claims registered, drawn before the
scene layer. Benchmark: Kurzgesagt-style "identical recognizable world per
video" (air.io channel study) — one room grammar, varied by chapter accent.
"""
from __future__ import annotations

import math

from ledger.style import PAL, alpha

W, H = 1920.0, 1080.0
GROUND = 812.0

# chapter -> era prop id (film_script.json order: open, ch1..ch7, close)
_PROPS = ('ticker', 'orgchart', 'abacus', 'portrait', 'network', 'vault', 'grid',
          'balance', 'sealshelf')


def _paneling(L):
    for x in (320.0, 640.0, 1280.0, 1600.0):
        L.line([(x, 96.0), (x, GROUND - 8.0)], 'brass', width=2, a=0.07)
    L.line([(72.0, 700.0), (1848.0, 700.0)], 'brass', width=2, a=0.06)          # dado rail
    L.line([(72.0, GROUND + 18.0), (1848.0, GROUND + 18.0)], 'rim', width=3, a=0.10)  # skirting


def _glow(L, accent):
    cx, cy = 330.0, 210.0
    for r, a in ((300.0, 0.028), (210.0, 0.034), (128.0, 0.042)):
        L.ellipse(cx - r, cy - r * 0.72, cx + r, cy + r * 0.72, fill=accent, a=a)
    L.line([(150.0, 108.0), (510.0, 108.0)], 'brass', width=4, a=0.10)          # lamp bar
    L.line([(150.0, 116.0), (510.0, 116.0)], 'brass_deep', width=2, a=0.08)


def _ticker(L):
    for i in range(6):
        x = 58.0 + (i % 3) * 26.0
        y = 150.0 + (i // 3) * 30.0
        L.rrect(x, y, x + 20.0, y + 16.0, 2, fill='ivory', a=0.10)
    L.line([(52.0, 140.0), (52.0, 214.0)], 'brass', width=3, a=0.10)


def _orgchart(L):
    x0, y0, s = 58.0, 148.0, 20.0
    L.rrect(x0, y0, x0 + 74.0, y0 + 66.0, 3, outline='brass', width=2, a=0.10)
    L.line([(x0 + 37.0, y0 + 22.0), (x0 + 37.0, y0 + 44.0)], 'brass', width=2, a=0.10)
    for dx in (-24.0, 0.0, 24.0):
        L.rrect(x0 + 37.0 + dx - s / 2, y0 + 44.0, x0 + 37.0 + dx + s / 2, y0 + 58.0, 2,
                outline='brass', width=2, a=0.10)


def _abacus(L):
    x0, y0 = 56.0, 150.0
    L.rrect(x0, y0, x0 + 78.0, y0 + 64.0, 4, outline='brass', width=2, a=0.10)
    for row in range(3):
        y = y0 + 16.0 + row * 16.0
        L.line([(x0 + 8.0, y), (x0 + 70.0, y)], 'brass', width=2, a=0.10)
        for k in range(3 + row):
            L.circle(x0 + 16.0 + k * 12.0, y, 5.0, fill='brass', a=0.10)


def _portrait(L):
    L.rrect(52.0, 140.0, 134.0, 224.0, 3, outline='brass', width=3, a=0.11)
    L.ellipse(72.0, 158.0, 114.0, 198.0, fill='brass', a=0.09)
    L.line([(76.0, 214.0), (110.0, 214.0)], 'brass', width=3, a=0.10)


def _network(L):
    cx, cy, r = 96.0, 184.0, 34.0
    L.circle(cx, cy, 10.0, fill='brass', a=0.11)
    for k in range(5):
        a0 = k * (2 * math.pi / 5)
        x, y = cx + math.cos(a0) * r, cy + math.sin(a0) * r
        L.line([(cx, cy), (x, y)], 'brass', width=2, a=0.09)
        L.circle(x, y, 6.0, outline='brass', width=2, a=0.10)


def _vault(L):
    L.circle(96.0, 184.0, 36.0, outline='brass', width=3, a=0.11)
    L.circle(96.0, 184.0, 22.0, outline='brass', width=2, a=0.10)
    L.line([(96.0, 148.0), (96.0, 168.0)], 'brass', width=3, a=0.11)
    L.line([(96.0, 200.0), (96.0, 220.0)], 'brass', width=3, a=0.11)


def _grid(L):
    for r in range(3):
        for c in range(4):
            L.circle(62.0 + c * 22.0, 158.0 + r * 22.0, 4.0, fill='ivory', a=0.10)
    L.rrect(50.0, 142.0, 134.0, 222.0, 3, outline='brass', width=2, a=0.09)


def _balance(L):
    L.line([(60.0, 160.0), (132.0, 160.0)], 'brass', width=3, a=0.11)
    L.line([(96.0, 160.0), (96.0, 208.0)], 'brass', width=2, a=0.10)
    L.line([(64.0, 176.0), (88.0, 176.0)], 'brass', width=2, a=0.09)
    L.line([(104.0, 172.0), (128.0, 172.0)], 'brass', width=2, a=0.09)


def _sealshelf(L):
    L.line([(52.0, 214.0), (140.0, 214.0)], 'brass', width=4, a=0.11)
    L.circle(96.0, 186.0, 22.0, outline='brass', width=3, a=0.11)
    L.circle(96.0, 186.0, 12.0, outline='brass', width=2, a=0.10)


_PROP_FN = {'ticker': _ticker, 'orgchart': _orgchart, 'abacus': _abacus, 'portrait': _portrait,
            'network': _network, 'vault': _vault, 'grid': _grid, 'balance': _balance,
            'sealshelf': _sealshelf}


def apply(cv, ch_i: int, accent: str):
    """Draw the room underlay on a fresh bottom layer (call before the scene draws)."""
    L = cv.layer()
    _paneling(L)
    _glow(L, accent)
    fn = _PROP_FN.get(_PROPS[ch_i % len(_PROPS)])
    if fn is not None:
        fn(L)
    L.commit()
