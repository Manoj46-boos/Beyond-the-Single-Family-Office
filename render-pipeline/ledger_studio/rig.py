"""S2 — rig: the arms/hands must read as connected limbs at every scale.

Shipped-film evidence (rendered frames, this review): at close-up scale the
sleeve stroke is navy3 (40,52,75) — the same colour as the torso and the
background wall — so between shoulder and hand there is no visible limb and
the ivory hand discs float like ping-pong balls beside the body (host grammar
frames, e.g. the IN FAIRNESS beat at 300-310 s). The shipped _arm draws ONE
sleeve-coloured line per arm segment plus a cuff.

Fixes, all drawing-only:
  * under-stroke each arm segment in ink2 first (silhouette against the navy
    wall AND the navy torso), then the sleeve colour, then a rim-light stroke
    along the limb's lit edge;
  * a visible elbow: the joint disc gets the rim treatment too;
  * the cuff widens and gains a brass pin — a tailor detail that survives
    feed scale;
  * S3 (designer): a brass fountain pen rides the gesturing hand on
    point/palm — the signature prop of The Archivist (who writes the ledger).
"""
from __future__ import annotations

import math

from ledger.character import Archivist
from ledger_premium.upgrades import ArchivistPlus

prev_arm_plus = ArchivistPlus._arm
prev_arm_base = Archivist._arm


def _draw_arm_styled(L, self, i, a, base):
    """Under-stroke + sleeve + rim-light + cuff, then the shipped hand shapes."""
    s = self.scale
    sh, elbow, hand = self._arm_geo(i)
    sleeve = 'navy3' if i else 'navy2'
    h = self.hands[i]
    # 0) honest aim: when the target is out of reach, draw the pointer trace to it
    if h.mode == 'aim' and h.aim_at is not None and h.gesture_to is not None:
        L.line([hand, (h.aim_at[0], h.aim_at[1])], 'brass', width=1.6 * s, a=0.4 * a)
        L.circle(h.aim_at[0], h.aim_at[1], 3.4 * s, outline='brass', width=1.6 * s, a=0.55 * a)
    # 1) dark under-stroke: separates the limb from torso and wall
    L.line([sh, elbow], 'ink2', width=19 * s + 6 * s, a=a)
    L.line([elbow, hand], 'ink2', width=14 * s + 6 * s, a=a)
    # 2) the shipped sleeve
    base(self, L, i, a)
    # 3) rim-light along the lit (upper) edge + elbow jewel
    ux, uy = elbow[0] - sh[0], elbow[1] - sh[1]
    dl = math.hypot(ux, uy) or 1e-6
    nx, ny = -uy / dl, ux / dl                    # normal of the upper segment
    L.line([(sh[0] + nx * 8 * s, sh[1] + ny * 8 * s), (elbow[0] + nx * 6 * s, elbow[1] + ny * 6 * s)],
           'rim', width=2.6 * s, a=0.5 * a)
    fx, fy = hand[0] - elbow[0], hand[1] - elbow[1]
    fl = math.hypot(fx, fy) or 1e-6
    mfx, mfy = -fy / fl, fx / fl
    L.line([(elbow[0] + mfx * 6 * s, elbow[1] + mfy * 6 * s), (hand[0] + mfx * 5 * s, hand[1] + mfy * 5 * s)],
           'rim', width=2.2 * s, a=0.42 * a)
    L.circle(elbow[0], elbow[1], 4.6 * s, fill='rim', a=0.55 * a)
    # 4) brass cuff pin
    ux, uy = hand[0] - elbow[0], hand[1] - elbow[1]
    dl = math.hypot(ux, uy) or 1e-6
    px, py = hand[0] - ux / dl * 24 * s, hand[1] - uy / dl * 24 * s
    L.circle(px, py, 2.6 * s, fill='brass_hi', a=0.9 * a)


def _arm_plus_styled(self, L, i, a):
    _draw_arm_styled(L, self, i, a, prev_arm_plus)


def _arm_base_styled(self, L, i, a):
    _draw_arm_styled(L, self, i, a, prev_arm_base)


def draw_pen(L, hand, pose, s, a):
    """The Archivist's brass pen, riding the gesturing hand on point/palm."""
    if a < 0.9:
        return
    hx, hy = hand.sx.x, hand.sy.x
    dx, dy = getattr(hand, 'dir', (1.0, 0.0)) if pose == 'point' else (0.85, -0.5)
    dl = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / dl, dy / dl
    tip = (hx + ux * 34 * s, hy + uy * 34 * s)
    L.line([(hx - ux * 10 * s, hy - uy * 10 * s), tip], 'brass_deep', width=6.5 * s, a=a)
    L.line([(hx - ux * 10 * s + uy * 1.6 * s, hy - uy * 10 * s - ux * 1.6 * s), tip], 'brass_hi', width=2.2 * s, a=0.8 * a)
    L.circle(tip[0], tip[1], 2.2 * s, fill='brass_hi', a=a)


def draw_pen_hook(self, L, a=1.0, claim_key=None):
    # the grading layer's draw is the shipped one; call it, then add the pen
    prev_draw(self, L, a, claim_key)
    if a > 0.9:
        for i in (0, 1):
            h = self.hands[i]
            if h.pose in ('point', 'palm') and h.gesture_to is not None:
                draw_pen(L, h, h.pose, self.scale, a)


prev_draw = None


def apply():
    global prev_draw
    if prev_draw is not None:
        return
    ArchivistPlus._arm = _arm_plus_styled
    Archivist._arm = _arm_base_styled
    prev_draw = ArchivistPlus.draw
    ArchivistPlus.draw = draw_pen_hook
    Archivist.draw = draw_pen_hook
