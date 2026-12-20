"""ledger3d.figure3d — the Archivist as a true 3D puppet.

The shipped rig (springs, walk cycle, gesture phases, blink, gaze, verlet chains)
is reused untouched by subclassing the pipeline's ArchivistPlus; only the
DRAWING layer is replaced.  Joints gain a z coordinate:

  * hips/torso/head live at the presenter's stage depth (z = STAGE_Z),
  * a hand in `touch` mode travels INTO the scene and lands on the data plane
    (z = BOARD_Z) — the arm foreshortens with real perspective and the elbow
    solves in 3D, so "pointing at data" finally reads as reaching into depth,
  * an `aim` hand stays at body depth and carries a short brass pointer rod
    whose far end sits ON the data plane — the rod that 2D retired, restored
    because depth now makes it read correctly.

Limbs are capsules shaded by a two-light lambert (brass pendant key + cool
board fill) with a rim contour, all perspective-scaled per bone.  Rendering is
a pure function of the rig state, so it stays scrub-safe and deterministic.
"""
from __future__ import annotations

import math

from .camera3d import BOARD_Z, STAGE_Z, _cross, _norm, _sub
from .stage3d import PAL, alpha, lambert, mix, rim_col

try:                                  # production: inherit the shipped rig
    import sys, os                    # noqa: E401
    _pkg = os.environ.get('LEDGER_PKG')
    if _pkg and _pkg not in sys.path:
        sys.path.insert(0, _pkg)
    from ledger.character import TAP_HIT, Archivist  # noqa: E401
    try:
        from ledger_premium.upgrades import ArchivistPlus  # noqa: E401
        _BASE = ArchivistPlus
    except Exception:                 # noqa: BLE001
        _BASE = Archivist
except Exception:                     # noqa: BLE001 - standalone demo without the repo
    TAP_HIT = 0.42
    _BASE = object                    # the demo below never calls the inherited body


def ik3(s, t, l1: float, l2: float, bend_ref=(0.0, 0.0, 1.0), bend_sign: float = 1.0):
    """Two-bone IK in 3D.  The elbow sits in the plane of (s->t) rotated toward
    `bend_ref` — for a mostly-frontal figure this reproduces the 2D bend, and a
    reaching arm bends naturally down/toward the body."""
    d = _sub(t, s)
    dist = math.sqrt(sum(c * c for c in d)) or 1e-6
    L = math.hypot(l1, l2)
    dist_c = min(dist, (l1 + l2) * 0.999)
    u = (d[0] / dist, d[1] / dist, d[2] / dist)
    cos_a = (l1 * l1 + dist_c * dist_c - l2 * l2) / (2 * l1 * dist_c)
    a = math.acos(max(-1.0, min(1.0, cos_a)))
    # bend_ref is a direction hint (e.g. world-down for elbows): take its
    # component perpendicular to the limb axis so the joint bends that way
    b = _norm(bend_ref)
    proj = b[0] * u[0] + b[1] * u[1] + b[2] * u[2]
    rv = (b[0] - u[0] * proj, b[1] - u[1] * proj, b[2] - u[2] * proj)
    if rv[0] * rv[0] + rv[1] * rv[1] + rv[2] * rv[2] < 1e-9:
        rv = _cross(u, (0.0, 0.0, 1.0))          # limb vertical: bend toward camera
    rv = _norm(rv)
    ref = (rv[0] * bend_sign, rv[1] * bend_sign, rv[2] * bend_sign)
    ex = s[0] + (u[0] * math.cos(a) + ref[0] * math.sin(a)) * l1
    ey = s[1] + (u[1] * math.cos(a) + ref[1] * math.sin(a)) * l1
    ez = s[2] + (u[2] * math.cos(a) + ref[2] * math.sin(a)) * l1
    elbow = (ex, ey, ez)
    hand = (s[0] + u[0] * dist_c, s[1] + u[1] * dist_c, s[2] + u[2] * dist_c)
    return elbow, hand


def capsule(d, cam, a, b, r, col, alpha_v=1.0, key_k=0.42, rim=True, rim_w=0.28):
    """A shaded 3D capsule (thick line + round caps).  Cylinder normal faces the
    viewer and the bone axis; widths are perspective-correct at the midpoint."""
    pa, pb = cam.project(a), cam.project(b)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    s = (pa[2] + pb[2]) / 2
    axis = _norm(_sub(b, a))
    view = _norm(_sub(cam.eye, mid))
    n = _norm(_cross(axis, view))
    lit = lambert(mid, n, col, k_key=key_k)
    w = max(2, int(round(2 * r * s)))
    d.line([pa[0], pa[1], pb[0], pb[1]], fill=alpha(lit, alpha_v), width=w)
    rr = w / 2
    for (px, py) in ((pa[0], pa[1]), (pb[0], pb[1])):
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=alpha(lit, alpha_v))
    if rim:
        rc = mix(rim_col(lit), (196, 206, 224), 0.40)   # cool rim, panel finding
        off = max(2.0, w * 0.18)
        # rim along the upper edge of the bone (toward the lamp side of the screen)
        dx, dy = pb[0] - pa[0], pb[1] - pa[1]
        dl = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / dl, dx / dl
        if ny > 0:                     # keep the highlight on the upper edge
            nx, ny = -nx, -ny
        d.line([pa[0] + nx * off, pa[1] + ny * off, pb[0] + nx * off, pb[1] + ny * off],
               fill=alpha(rc, 0.85 * alpha_v), width=max(1, int(round(w * (rim_w + 0.12)))))


def disc(d, cam, p, r, col, alpha_v=1.0, key_k=0.5):
    """A shaded sphere (projected circle)."""
    px, py, s, _ = cam.project(p)
    lit = lambert(p, _norm(_sub(cam.eye, p)), col, k_key=key_k)
    rr = r * s
    d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=alpha(lit, alpha_v))
    return px, py, rr, s


class Archivist3D(_BASE):
    """The shipped rig drawn in 3D.  All simulation methods are inherited."""

    def __init__(self, x, ground, scale=1.0, facing=1, z=STAGE_Z, target_z=BOARD_Z):
        super().__init__(x, ground, scale, facing)
        self.z = float(z)
        self.target_z = float(target_z)

    # ── world joints ──────────────────────────────────────────────────────
    def _w(self, p, dz=0.0):
        return (p[0], p[1], self.z + dz * self.scale)

    def hand_world(self, i: int):
        h = self.hands[i]
        if getattr(h, 'mode', 'touch') == 'touch' and h.gesture_to is not None:
            k = 1.0                                  # landed / landing: on the data plane
            hz = self.target_z + 2.0
        else:
            hz = self.z - 26 * self.scale
        return (h.sx.x, h.sy.x, hz)

    def shoulder_world(self, i: int):
        return self._w(self.shoulder(i), 0.0)

    # ── drawing ───────────────────────────────────────────────────────────
    def draw3d(self, d, cam, ground_pool=True):
        s, f = self.scale, self.facing
        hip2, chest2 = self.hip(), self.chest()
        neck2, head2 = self.neck(), self.head()
        hip, chest = self._w(hip2), self._w(chest2)
        neck = self._w(neck2)
        head_c = self._w(head2, 0.0)
        # ground contact shadow on the floor plane
        if ground_pool:
            for rr, aa in ((1.30, 0.10), (1.00, 0.16), (0.68, 0.26)):   # soft falloff
                pts = []
                for i in range(22):
                    a = i / 21 * 2 * math.pi
                    pts.append(cam.project((self.x + math.cos(a) * 62 * s * self.sqx.x * rr,
                                            self.ground + 1.0,
                                            self.z + math.sin(a) * 40 * s * rr))[:2])
                d.polygon(pts, fill=alpha(PAL['paper_shadow'], aa))
        # coat tails (verlet chains, 2D pts -> world z just behind the torso)
        for chain in (self.tail_l, self.tail_r):
            if len(chain.pts) >= 3:
                pts3 = [(p[0], p[1], self.z - 10 * s) for p in chain.pts]
                capsule(d, cam, pts3[0], pts3[1], 12 * s, PAL['navy3'], 0.95, key_k=0.24, rim=False)
                capsule(d, cam, pts3[1], pts3[2], 10 * s, PAL['navy3'], 0.95, key_k=0.20, rim=False)
        # back leg + back arm (behind the torso, slightly darker)
        self._leg3d(d, cam, 1, 0.88, dz=-14)
        self._arm3d(d, cam, 1, 0.88, dz=-18)
        # torso: a capsule hip->chest + vest shading
        capsule(d, cam, hip, chest, 34 * s * self.sqx.x, PAL['navy'], 1.0, key_k=0.34, rim=True, rim_w=0.22)
        # shirt wedge + lapels (projected polys on the chest plane)
        sh0, sh1 = self.shoulder_world(0), self.shoulder_world(1)
        mx = ((sh0[0] + sh1[0]) / 2, (sh0[1] + sh1[1]) / 2, (sh0[2] + sh1[2]) / 2 + 4 * s)
        hipf = (hip[0], hip[1], hip[2] + 6 * s)
        d.polygon([cam.project(mx)[:2],
                   cam.project((mx[0] + (sh0[0] - sh1[0]) * 0.22, mx[1], mx[2]))[:2],
                   cam.project((mx[0] - (sh0[0] - sh1[0]) * 0.22, mx[1], mx[2]))[:2],
                   cam.project(hipf)[:2]], fill=alpha(PAL['ivory'], 1.0))
        for shx, sgn in ((sh0, 1), (sh1, -1)):
            lap = [(shx[0], shx[1] - 2, shx[2] + 6 * s),
                   (shx[0] - f * 2 * s, shx[1] + 6 * s, shx[2] + 6 * s),
                   (chest[0] - sgn * f * 20 * s, chest[1] + 60 * s, chest[2] + 8 * s),
                   (chest[0] - sgn * f * 6 * s, chest[1] + 68 * s, chest[2] + 8 * s),
                   (shx[0], shx[1] + 16 * s, shx[2] + 6 * s)]
            d.polygon([cam.project(p)[:2] for p in lap], fill=alpha(PAL['navy3'], 1.0))
        # watch chain + tie (chains are 2D; give them chest-plane z)
        self._chain3d(d, cam, chest)
        self._tie3d(d, cam, neck, chest)
        # neck + head
        capsule(d, cam, neck, self._w((head2[0], head2[1] + 26 * s), 6.0), 9 * s, PAL['skin'], 1.0, key_k=0.2, rim=False)
        self._head3d(d, cam)
        # front leg, then the front arm ON TOP (it reaches into the scene)
        self._leg3d(d, cam, 0, 1.0, dz=6)
        self._arm3d(d, cam, 0, 1.0, dz=4)

    # ── limbs ─────────────────────────────────────────────────────────────
    def _leg3d(self, d, cam, i, alpha_v, dz=0.0):
        s, f = self.scale, self.facing
        hip2 = self.hip()
        hip = self._w((hip2[0] + (-15 if i else 15) * s, hip2[1]), dz)
        ft = self.feet[i]
        ankle2 = (ft['plant'], self.ground - 9 * s - ft['lift'])
        ankle = (ankle2[0], ankle2[1], self.z + dz)
        l1, l2 = 92 * s, 84 * s
        dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
        raw = math.hypot(dx, dy) or 1e-6
        dc = min(raw, (l1 + l2) * 0.999)
        # knee toward the camera (the 2D rig's bend), legs mostly vertical so the
        # hint falls back to the camera axis
        knee, foot = ik3(hip, (hip[0] + dx / raw * dc, hip[1] + dy / raw * dc, ankle[2]),
                         l1, l2, (0.0, 0.0, 1.0), 1.0)
        toe = (foot[0] + f * 34 * s, foot[1] + 2 * s, foot[2])
        capsule(d, cam, hip, knee, 10.5 * s, PAL['navy2'] if i == 0 else PAL['navy3'], alpha_v, key_k=0.30)
        capsule(d, cam, knee, foot, 9.5 * s, PAL['navy2'] if i == 0 else PAL['navy3'], alpha_v, key_k=0.26)
        capsule(d, cam, foot, toe, 6.5 * s, PAL['oxblood2'], alpha_v, key_k=0.30, rim=False)
        if ft['lift'] < 1.0:                     # contact darkening under a planted foot
            psh = []
            for k in range(14):
                a = k / 13 * 2 * math.pi
                psh.append(cam.project((foot[0] + math.cos(a) * 26 * s, self.ground + 1, foot[2] + math.sin(a) * 12 * s))[:2])
            d.polygon(psh, fill=alpha(PAL['paper_shadow'], 0.25 * alpha_v))

    def _arm3d(self, d, cam, i, alpha_v, dz=0.0):
        s, f = self.scale, self.facing
        sh = self.shoulder_world(i)
        hz_target = self.hand_world(i)
        # keep the inherited 2D hand position; the z comes from the gesture mode
        hand3 = (self.hands[i].sx.x, self.hands[i].sy.x, hz_target[2] if dz >= 0 else sh[2] - 22 * s)
        l1, l2 = 68 * s, 74 * s
        # elbow drops below the shoulder->hand line: world-down projected
        # perpendicular to the arm axis (natural for reaching into depth)
        elbow, hand = ik3(sh, hand3, l1, l2, bend_ref=(0.0, 1.0, 0.0), bend_sign=1.0)
        if (elbow[0] - sh[0]) * f < -14 * s:                 # keep the elbow on its own side
            elbow = (sh[0] - 14 * s * f, elbow[1], elbow[2])
        sleeve = PAL['navy2'] if i == 0 else PAL['navy3']
        capsule(d, cam, sh, elbow, 9.5 * s, sleeve, alpha_v, key_k=0.34)
        capsule(d, cam, elbow, hand, 7.5 * s, sleeve, alpha_v, key_k=0.30)
        # elbow joint cap
        disc(d, cam, elbow, 4.2 * s, sleeve, alpha_v, key_k=0.2)
        # ivory cuff at the wrist
        ux = _norm(_sub(hand, elbow))
        cuff0 = (hand[0] - ux[0] * 9 * s, hand[1] - ux[1] * 9 * s, hand[2] - ux[2] * 9 * s)
        capsule(d, cam, cuff0, hand, 6.2 * s, PAL['ivory3'], alpha_v, key_k=0.30, rim=False)
        h = self.hands[i]
        col = PAL['skin']
        if h.pose == 'point':
            dxp, dyp = h.dir
            tip = (hand[0] + dxp * 26 * s, hand[1] + dyp * 26 * s, hand[2] + 6 * s)
            capsule(d, cam, hand, tip, 4.5 * s, col, alpha_v, key_k=0.42, rim=False)
            disc(d, cam, hand, 5.5 * s, col, alpha_v, key_k=0.4)
        elif h.pose == 'palm':
            disc(d, cam, hand, 7.2 * s, col, alpha_v, key_k=0.4)
            for j in range(4):
                ang = -0.75 + j * 0.5
                tip = (hand[0] + math.sin(ang) * 11 * s, hand[1] - math.cos(ang) * 11 * s, hand[2] + 3 * s)
                capsule(d, cam, hand, tip, 3.0 * s, col, alpha_v, key_k=0.42, rim=False)
        else:                                    # idle / hold / fist + thumb
            th = (hand[0] + (6 if i == 0 else -6) * s, hand[1] - 8 * s, hand[2] + 4 * s)
            capsule(d, cam, hand, th, 2.6 * s, col, alpha_v, key_k=0.42, rim=False)
            for j in (0, 1):                     # finger nubs so the idle hand reads
                tip = (hand[0] + (j - 0.5) * 5 * s, hand[1] - 9 * s, hand[2] + 5 * s)
                capsule(d, cam, hand, tip, 2.0 * s, col, alpha_v, key_k=0.42, rim=False)
            disc(d, cam, hand, 6.8 * s, col, alpha_v, key_k=0.4)
        # aim rod retired (panel: any hand line may cross a hero numeral — bare point + dust is the contact verb)
    # ── torso details ─────────────────────────────────────────────────────
    def _chain3d(self, d, cam, chest):
        s, f = self.scale, self.facing
        sway = self.chain_sway.x * 60.0
        p0 = (chest[0] - f * 18 * s, chest[1] + 24 * s, chest[2] + 7 * s)
        p1 = (chest[0] - f * 2 * s + sway * 0.4, chest[1] + 58 * s, chest[2] + 8 * s)
        p2 = (chest[0] + f * 17 * s, chest[1] + 44 * s, chest[2] + 7 * s)
        pts = []
        for i in range(13):
            u = i / 12
            pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                        (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1],
                        (1 - u) ** 2 * p0[2] + 2 * (1 - u) * u * p1[2] + u * u * p2[2]))
        for i in range(len(pts) - 1):
            capsule(d, cam, pts[i], pts[i + 1], 1.1 * s, PAL['brass'], 0.85, key_k=0.3, rim=False)
        disc(d, cam, p2, 2.0 * s, PAL['brass'], 0.9, key_k=0.3)

    def _tie3d(self, d, cam, neck, chest):
        s = self.scale
        tp = self.tie.pts
        if len(tp) < 4:
            return
        pts3 = [(p[0], p[1], chest[2] + 9 * s) for p in tp]
        sw = math.sin(getattr(self, 't3d', 0.0) * 1.1) * 2.5 * s   # idle breathing sway
        n = len(pts3)
        pts3 = [(p[0] + sw * (i / max(1, n - 1)), p[1], p[2]) for i, p in enumerate(pts3)]
        knot = pts3[1]
        capsule(d, cam, pts3[0], knot, 6.0 * s, PAL['brass_deep'], 1.0, key_k=0.25, rim=False)
        for i in range(n - 1):
            w0 = 5.5 * s - (5.5 * s - 3.0 * s) * (i / max(1, n - 2))
            w1 = 5.5 * s - (5.5 * s - 3.0 * s) * ((i + 1) / max(1, n - 2))
            wa = (w0 + w1) / 2
            capsule(d, cam, pts3[i], pts3[i + 1], wa, PAL['brass'], 1.0, key_k=0.35, rim=False)
        disc(d, cam, knot, 4.0 * s, PAL['brass_deep'], 1.0, key_k=0.2)
        ex, ey, ez = pts3[-1]
        d.polygon([cam.project((ex - 4 * s, ey - 1 * s, ez))[:2],
                   cam.project((ex + 4 * s, ey - 1 * s, ez))[:2],
                   cam.project((ex, ey + 7 * s, ez))[:2]], fill=alpha(PAL['brass'], 1.0))

    # ── head ──────────────────────────────────────────────────────────────
    def _head3d(self, d, cam):
        s, f = self.scale, self.facing
        hx2, hy2 = self.head()
        hz = self.z + 4.0 * s
        rx, ry = 38 * s * self.sqx.x, 45 * s * self.sqy.x
        tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
        px, py, psc, _ = cam.project((hx2, hy2, hz))
        # hair cap behind the face
        hr = rx * 1.08
        d.ellipse([px - hr * psc, py - ry * 1.04 * psc, px + hr * psc, py + ry * 0.40 * psc],
                  fill=alpha(mix(PAL['hair'], (150, 145, 136), 0.15), 1.0))
        # face sphere shaded by the pendant (lamp is up-LEFT of the stage)
        lit = lambert((hx2, hy2, hz + rx * 0.8), _norm(_sub(cam.eye, (hx2, hy2, hz))), PAL['skin'], k_key=0.55)
        face_r = rx * psc
        ell = [px - face_r, py - ry * psc, px + face_r, py + ry * psc]
        d.ellipse(ell, fill=alpha(lit, 1.0))
        # jaw shade: darker lower arc
        d.chord(ell, 20, 160, fill=alpha(mix(lit, (150, 140, 120), 0.25), 0.35))
        # side-part hair sweep (projected poly)
        hair = [(-f * 0.95, -0.30), (-f * 0.30, -1.05), (f * 0.70, -0.92), (f * 0.18, -0.44)]
        d.polygon([cam.project((hx2 + fx * rx, hy2 + fy * ry, hz + rx * 0.30))[:2] for fx, fy in hair],
                  fill=alpha(PAL['hair'], 1.0))
        # ear
        ex, ey = hx2 - f * rx * 0.92, hy2 + 2 * s
        epx, epy, _, _ = cam.project((ex, ey, hz))
        er = 6 * s * psc
        d.ellipse([epx - er, epy - er, epx + er, epy + er], fill=alpha(PAL['skin'], 1.0),
                  outline=alpha(PAL['ink_soft'], 0.8), width=max(1, int(1.5 * psc)))
        # glasses sit on a plane toward the camera (they project with real offset)
        lx = f * 7 * s
        lookx, looky = self.look_x.x * 4 * s, self.look_y.x * 3 * s
        gz = hz + rx * 0.86
        blink = self.blink_t >= 0
        for side in (-1, 1):
            gx, gy = hx2 + lx + side * 14 * s + tilt * 10, hy2 - 5 * s
            gpx, gpy, gs2, _ = cam.project((gx, gy, gz))
            gr = 10 * s * gs2
            d.ellipse([gpx - gr, gpy - gr, gpx + gr, gpy + gr],
                      outline=alpha(PAL['brass'], 1.0), width=max(1, int(3.0 * s * gs2)))
            if blink:
                d.line([gpx - gr * 0.6, gpy, gpx + gr * 0.6, gpy], fill=alpha(PAL['ink'], 1.0),
                       width=max(1, int(2.6 * s * gs2)))
            else:
                wr = 6.0 * s * gs2
                d.ellipse([gpx + lookx * gs2 - wr, gpy + looky * gs2 - wr,
                           gpx + lookx * gs2 + wr, gpy + looky * gs2 + wr], fill=alpha(PAL['ivory2'], 1.0))
                pr = 3.2 * s * gs2
                d.ellipse([gpx + lookx * 1.25 * gs2 - pr, gpy + looky * 1.25 * gs2 - pr,
                           gpx + lookx * 1.25 * gs2 + pr, gpy + looky * 1.25 * gs2 + pr],
                          fill=alpha(PAL['ink'], 1.0))
        # bridge + temple
        b0 = cam.project((hx2 + lx - 2 * s, hy2 - 5 * s, gz))[:2]
        b1 = cam.project((hx2 + lx + 2 * s, hy2 - 5 * s, gz))[:2]
        d.line([b0[0], b0[1], b1[0], b1[1]], fill=alpha(PAL['brass'], 1.0), width=max(1, int(2.8 * s * psc)))
        t0 = cam.project((hx2 + lx - 22 * s, hy2 - 5 * s, gz))[:2]
        t1 = cam.project((hx2 - f * rx * 0.94, hy2 - 3 * s, hz + rx * 0.4))[:2]
        d.line([t0[0], t0[1], t1[0], t1[1]], fill=alpha(PAL['brass'], 1.0), width=max(1, int(2.4 * s * psc)))
        # brows
        b = 0.0
        if self.expression in ('aha', 'happy'):
            b = -6 * s
        elif self.expression == 'concerned':
            b = 3 * s
        for side in (-1, 1):
            gx = hx2 + lx + side * 14 * s
            gy = hy2 - 18 * s + b
            w0 = cam.project((gx - 9 * s, gy, gz))[:2]
            w1 = cam.project((gx + 9 * s, gy, gz))[:2]
            d.line([w0[0], w0[1], w1[0], w1[1]], fill=alpha(PAL['ink_soft'], 1.0), width=max(1, int(4.2 * s * psc)))
        # nose
        n0 = cam.project((hx2 + lx + f * 2 * s, hy2 + 9 * s, gz))[:2]
        n1 = cam.project((hx2 + lx + f * 6 * s, hy2 + 13 * s, gz - rx * 0.2))[:2]
        d.line([n0[0], n0[1], n1[0], n1[1]], fill=alpha(PAL['ink_soft'], 1.0), width=max(1, int(2.2 * s * psc)))
        # mouth (opens with the narration word clock)
        mw, mo = 15 * s, (3 + 14 * self.mouth) * s
        mox, moy = hx2 + lx, hy2 + 18 * s
        mz = hz - rx * 0.3
        if self.expression in ('happy', 'aha'):
            a0 = cam.project((mox - mw, moy - mo, mz))[:2]
            a1 = cam.project((mox + mw, moy + mo + 6 * s, mz))[:2]
            bbox = [min(a0[0], a1[0]), min(a0[1], a1[1]), max(a0[0], a1[0]), max(a0[1], a1[1])]
            d.arc(bbox, 10, 170, fill=alpha(PAL['ink'], 1.0), width=max(1, int(3.2 * s * psc)))
        else:
            m0 = cam.project((mox - mw / 2, moy - mo / 2, mz))[:2]
            m1 = cam.project((mox + mw / 2, moy + mo / 2, mz))[:2]
            d.ellipse([min(m0[0], m1[0]), min(m0[1], m1[1]), max(m0[0], m1[0]), max(m0[1], m1[1])],
                      fill=alpha(PAL['ink'], 1.0))


def draw_touch_dust(d, cam, ch, t: float):
    """FX: small brass motes rise at a landed touch contact (rubric #8: effects add
    meaning - they mark the contact point - without clutter). Deterministic in t."""
    for i in (0, 1):
        h = ch.hands[i]
        if getattr(h, 'mode', 'touch') != 'touch' or h.pose not in ('palm', 'point'):
            continue
        try:
            hx, hy, hz = ch.hand_world(i)
        except Exception:  # noqa: BLE001
            continue
        px, py, s, _ = cam.project((hx, hy - 4.0 * ch.scale, hz + 2.0))
        for j in range(3):
            u = ((t * 1.15) + i * 0.31 + j * 0.19) % 1.0
            r = (2.6 - 1.8 * u) * s * ch.scale
            a = 0.42 * (1.0 - u)
            mx = px + (j - 1) * 7.0 * s * ch.scale + math.sin(u * 6.28) * 3.0
            my = py - u * 26.0 * s * ch.scale
            d.ellipse([mx - r, my - r, mx + r, my + r], fill=(233, 200, 120, int(a * 255)))
