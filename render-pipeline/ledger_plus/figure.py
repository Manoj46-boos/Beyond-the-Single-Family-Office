"""ledger_plus.figure — the Archivist 3D reads as a tailored character, not a puppet.

Fixes (all on Archivist3D, simulation untouched):
  CF-1  a real TIE: knot triangle + tapered blade following the spring spine
        (the shipped chain-rendered tie read as a loose necklace).
  CF-2  SHOULDER caps + collar wings: the torso slab gains a suit silhouette.
  CF-3  HANDS: palm disc + knuckles + thumb on the idle/hold poses; longer
        fingers on the palm pose (the shipped mittens read as white blobs).
  CF-4  SHOES: rounded oxblood shoes with a heel (the shipped toes read as
        flipper sticks).
  CF-5  BELT: a dark waist band breaks the torso slab in two.
"""
from __future__ import annotations

import math

import ledger3d.figure3d as F3
from ledger3d.figure3d import Archivist3D
from ledger3d.camera3d import _norm, _sub
from ledger3d.stage3d import PAL, alpha, lambert, mix, rim_col
from ledger3d.figure3d import capsule, disc   # shipped 3D draw helpers

print('ledger_plus.figure applied (tie, shoulders, hands, shoes, belt)')


# ── CF-1: the tie ────────────────────────────────────────────────────────────
def _tie3d_plus(self, d, cam, neck, chest):
    s = self.scale
    tp = self.tie.pts
    if len(tp) < 4:
        return
    pts3 = [(p[0], p[1], chest[2] + 9 * s) for p in tp]
    sw = math.sin(getattr(self, 't3d', 0.0) * 1.1) * 2.2 * s
    n = len(pts3)
    pts3 = [(p[0] + sw * (i / max(1, n - 1)), p[1], p[2]) for i, p in enumerate(pts3)]
    knot = pts3[1]
    # knot: a small triangle under the collar
    k0 = (knot[0] - 5.5 * s, knot[1] - 6 * s, knot[2] + 1)
    k1 = (knot[0] + 5.5 * s, knot[1] - 6 * s, knot[2] + 1)
    k2 = (knot[0], knot[1] + 7 * s, knot[2] - 1)
    d.polygon([cam.project(k0)[:2], cam.project(k1)[:2], cam.project(k2)[:2]],
              fill=alpha(PAL['brass_deep'], 1.0))
    # blade: a tapered quad that follows the spring spine (narrower with depth)
    for i in range(1, n - 1):
        p0, p1 = pts3[i], pts3[i + 1]
        u = i / (n - 1)
        w0 = (9.0 - 5.0 * u) * s
        w1 = (9.0 - 5.0 * (i + 1) / (n - 1)) * s
        d.polygon([cam.project((p0[0] - w0, p0[1], p0[2]))[:2],
                   cam.project((p0[0] + w0, p0[1], p0[2]))[:2],
                   cam.project((p1[0] + w1, p1[1], p1[2]))[:2],
                   cam.project((p1[0] - w1, p1[1], p1[2]))[:2]],
                  fill=alpha(mix(PAL['brass'], PAL['brass_deep'], 0.25 * u), 1.0))
    # tip
    ex, ey, ez = pts3[-1]
    d.polygon([cam.project((ex - 4.5 * s, ey - 1.5 * s, ez))[:2],
               cam.project((ex + 4.5 * s, ey - 1.5 * s, ez))[:2],
               cam.project((ex, ey + 8 * s, ez))[:2]], fill=alpha(PAL['brass_deep'], 1.0))
    # subtle sheen down the left edge (reads as silk, not plastic)
    d.line([cam.project((pts3[1][0] - 6.5 * s, pts3[1][1] + 2 * s, pts3[1][2]))[:2],
            cam.project((pts3[-1][0] - 2.5 * s, pts3[-1][1] + 1 * s, pts3[-1][2]))[:2]],
           fill=alpha(PAL['brass_hi'], 0.5), width=max(1, int(1.6 * s)))


Archivist3D._tie3d = _tie3d_plus


# ── CF-2 + CF-5: shoulders, collar, belt (drawn right after the torso capsule) ─
_draw3d_orig = Archivist3D.draw3d


def _draw3d_plus(self, d, cam, ground_pool=True):
    # run the shipped draw with the torso only up to the shoulders, then add the
    # suit details; simplest correct order: draw everything, then draw details ON TOP
    _draw3d_orig(self, d, cam, ground_pool)
    s, f = self.scale, self.facing
    sh0, sh1 = self.shoulder_world(0), self.shoulder_world(1)
    # belt: a dark band across the hip top (breaks the slab)
    hx, hy = self.hip()
    beltc = lambert((hx, hy, self.z + 4 * s), _norm((0.0, 0.0, 1.0)), mix(PAL['ink'], PAL['navy3'], 0.5), k_key=0.2)
    for dxs, w in ((-30, 5.5), (-18, 7.5), (18, 7.5), (30, 5.5)):
        p0 = (hx + dxs * s - w * s, hy + 2 * s, self.z + 9 * s)
        p1 = (hx + dxs * s + w * s, hy + 2 * s, self.z + 9 * s)
        capsule(d, cam, p0, p1, 5.0 * s, beltc, 0.95, key_k=0.2, rim=False)
    buckle = (hx + f * 2 * s, hy + 2 * s, self.z + 10 * s)
    disc(d, cam, buckle, 5.5 * s, PAL['brass'], 1.0, key_k=0.35)
    # shoulder caps: short capsules along the shoulder line (the suit silhouette)
    for shx in (sh0, sh1):
        inner = (shx[0] - f * 16 * s, shx[1] - 2 * s, shx[2] + 2 * s)
        capsule(d, cam, inner, (shx[0] + f * 6 * s, shx[1] - 4 * s, shx[2] + 4 * s),
                9.0 * s, PAL['navy3'], 1.0, key_k=0.3)
    # collar wings: two ivory triangles under the chin
    nx, ny = self.neck()
    collar_y = ny + 10 * s
    for sgn in (-1, 1):
        a0 = (nx + sgn * 3 * s, collar_y, self.z + 12 * s)
        a1 = (nx + sgn * 13 * s, collar_y + 12 * s, self.z + 12 * s)
        a2 = (nx + sgn * 3 * s, collar_y + 18 * s, self.z + 12 * s)
        d.polygon([cam.project(a0)[:2], cam.project(a1)[:2], cam.project(a2)[:2]],
                  fill=alpha(PAL['ivory'], 1.0))


Archivist3D.draw3d = _draw3d_plus


# ── CF-3: hands with knuckles/thumb ──────────────────────────────────────────
_arm3d_orig = Archivist3D._arm3d


def _arm3d_plus(self, d, cam, i, alpha_v, dz=0.0):
    _arm3d_orig(self, d, cam, i, alpha_v, dz)
    s = self.scale
    sh = self.shoulder_world(i)
    h = self.hands[i]
    hz = self.target_z + 2.0 if (getattr(h, 'mode', 'touch') == 'touch' and h.gesture_to is not None) else self.z - 26 * s
    hand = (h.sx.x, h.sy.x, hz)
    col = PAL['skin']
    if h.pose in ('idle', 'hold', 'fist'):
        # knuckle row + thumb: the blob becomes a hand
        f = self.facing
        dirk = h.dir if h.pose == 'idle' else (f * 0.4, 0.6)
        for j in (-1, 0, 1):
            ang = j * 0.45
            fx = hand[0] + (dirk[0] * math.cos(ang) - dirk[1] * math.sin(ang)) * 10 * s
            fy = hand[1] + (dirk[0] * math.sin(ang) + dirk[1] * math.cos(ang)) * 10 * s - 2 * s
            capsule(d, cam, (hand[0], hand[1] - 2 * s, hand[2]),
                    (fx, fy, hand[2] + 2 * s), 2.6 * s, col, alpha_v, key_k=0.4, rim=False)
        th = (hand[0] - (8 if i == 0 else -8) * s * f, hand[1] - 4 * s, hand[2] + 3 * s)
        capsule(d, cam, hand, th, 3.0 * s, col, alpha_v, key_k=0.4, rim=False)


Archivist3D._arm3d = _arm3d_plus


# ── CF-4: shoes ──────────────────────────────────────────────────────────────
_leg3d_orig = Archivist3D._leg3d


def _leg3d_plus(self, d, cam, i, alpha_v, dz=0.0):
    _leg3d_orig(self, d, cam, i, alpha_v, dz)
    s, f = self.scale, self.facing
    ft = self.feet[i]
    foot = (ft['plant'], self.ground - 9 * s - ft['lift'], self.z + dz)
    # a rounded shoe: sole from heel to toe + a toe cap
    heel = (foot[0] - f * 12 * s, foot[1] + 3 * s, foot[2])
    toe = (foot[0] + f * 30 * s, foot[1] + 5 * s, foot[2])
    capsule(d, cam, heel, toe, 7.5 * s, PAL['oxblood'], alpha_v, key_k=0.3, rim=False)
    capsule(d, cam, (toe[0] - f * 8 * s, toe[1], toe[2]), toe, 8.5 * s, PAL['oxblood2'], alpha_v, key_k=0.25, rim=False)
    # heel block
    capsule(d, cam, heel, (heel[0], foot[1] + 7 * s, foot[2]), 4.5 * s, PAL['oxblood2'], alpha_v, key_k=0.2, rim=False)


Archivist3D._leg3d = _leg3d_plus


# ═══════════════════════ Phase 2 (review round 2) ════════════════════════════
print('ledger_plus.figure phase 2 applied (weight shift, tie glint)')


# ── F-12: visible weight shift — the upper body sways over planted feet ──────
_chest_orig = Archivist3D.chest
_neck_orig = Archivist3D.neck
_sh_orig = Archivist3D.shoulder_world


def _sway(self):
    s = self.scale
    t3 = getattr(self, 't3d', 0.0)
    wx = 2.6 * s * math.sin(2 * math.pi * t3 / 6.5)
    bob = 1.2 * s * math.sin(2 * math.pi * t3 / 3.2 + 0.4)
    return wx, bob


def _chest_sway(self):
    x, y = _chest_orig(self)
    wx, bob = _sway(self)
    return (x + wx, y + bob)


def _neck_sway(self):
    x, y = _neck_orig(self)
    wx, bob = _sway(self)
    return (x + wx * 0.85, y + bob)


def _sh_sway(self, i):
    p = _sh_orig(self, i)
    wx, bob = _sway(self)
    return (p[0] + wx, p[1] + bob) + tuple(p[2:])


Archivist3D.chest = _chest_sway
Archivist3D.neck = _neck_sway
Archivist3D.shoulder_world = _sh_sway


# ── F-23: the tie knot answers the key light (brass glint) ───────────────────
_tie_prev = Archivist3D._tie3d


def _tie3d_glint(self, d, cam, neck, chest):
    _tie_prev(self, d, cam, neck, chest)
    s = self.scale
    tp = self.tie.pts
    if len(tp) >= 2:
        knot = tp[1]
        kx, ky = knot[0] - 2.5 * s, knot[1] - 3.5 * s
        kz = chest[2] + 11 * s
        px, py, ps, _ = cam.project((kx, ky, kz))
        r = max(2.5, 3.6 * ps)
        d.ellipse([px - r, py - r, px + r, py + r], fill=alpha(PAL['brass_hi'], 1.0))


Archivist3D._tie3d = _tie3d_glint
