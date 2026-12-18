"""S3 — contact-first interaction: fingers land ON the data, not short of it.

Shipped-film evidence (rendered frames): the cold-open gesture points at the
$20B counter from ~40 px away; G7 deliberately stops point/palm short of the
rect so the hand never covers copy — but it stops short of the rect CENTRE,
which floats the fingertip in mid-air over the card instead of touching its
edge. On wide scenes the mode is 'aim' (out of reach) with no visual link.

Fixes (drawing/staging only):
  * point/palm targets are re-aimed to the rect EDGE nearest the shoulder, so
    the fingertip touches the card boundary while the copy stays clear;
  * the stop clearance shrinks to 6*scale (an edge has no copy on it);
  * out-of-reach targets get the visible pointer trace (rig.py) instead of
    an unconnected gesture.
"""
from __future__ import annotations

import math

from ledger.scenes import Scene

_prev = None


def _edge_target(ch, rect):
    """The point of `rect` nearest the shoulder, along the shoulder->centre line."""
    sh = ch.shoulder(0)
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = cx - sh[0], cy - sh[1]
    # param t where the line from sh to centre crosses the rect border
    ts = []
    if dx:
        for bx in (x0, x1):
            ts.append((bx - sh[0]) / dx)
    if dy:
        for by in (y0, y1):
            ts.append((by - sh[1]) / dy)
    ts = [t for t in ts if 0.0 < t < 1.0]
    if not ts:
        return (cx, cy)
    t = min(ts)
    px, py = sh[0] + dx * t, sh[1] + dy * t
    m = 4.0                                   # 4 px inside the border, never on it
    px = min(max(px, x0 + m), x1 - m)
    py = min(max(py, y0 + m), y1 - m)
    return (px, py)


def _interact_studio(self, e, pose=None, target=None, stop=None, hand=None):
    ch = self.ch
    if pose is None:
        pose = e.get('pose')
    if pose in ('point', 'palm') and target is None and ch is not None:
        target = _edge_target(ch, e['rect'])
        stop = 6 * ch.scale
    return _prev(self, e, pose=pose, target=target, stop=stop, hand=hand)


def apply():
    global _prev
    if _prev is not None:
        return
    _prev = Scene.interact
    Scene.interact = _interact_studio
