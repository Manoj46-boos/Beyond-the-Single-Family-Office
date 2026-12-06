"""The Archivist — the signature character of "The Private Ledger".

A rigged figure, not a sliding shape:
  hips -> spine (3 lagged segments) -> neck -> head, two-bone IK arms and legs,
  a walk cycle with foot plants and lift arcs, squash & stretch on the hips,
  anticipation + overshoot + settle on every gesture, follow-through on the tie,
  the coat tails and the pocket-watch chain, blink, breathing, look-at, and a
  mouth that opens with the narration word clock.

Signature outfit: navy three-piece suit, brass tie, round brass-rimmed glasses,
grey side-parted hair, a pocket-watch chain, and an oxblood ledger folder.

Hands work in WORLD coordinates: a scene passes the data element's position and
the hand travels there (point / palm / tap / hold).  Scenes read TAP_HIT to fire
the element's reaction on the exact frame the hand lands.
"""
from __future__ import annotations

import math

from .style import PAL, alpha, clamp01, ease_in_out, ease_out_back, ease_out_cubic, lerp, mix, pulse, ramp

TAP_HIT = 0.42          # seconds after a gesture starts that the hand reaches its target
WIND_UP = 0.16          # anticipation phase


class Spring:
    """Damped spring; slightly under-damped by default so motion settles with a small overshoot."""

    def __init__(self, x: float = 0.0, k: float = 170.0, c: float = 21.0):
        self.x = self.target = x
        self.v = 0.0
        self.k, self.c = k, c

    def step(self, dt: float):
        a = self.k * (self.target - self.x) - self.c * self.v
        self.v += a * dt
        self.x += self.v * dt
        return self.x


class Chain:
    """Verlet chain for tie / coat tails: follows its anchor with lag and gravity."""

    def __init__(self, n: int, seg: float):
        self.pts = []
        self.prev = []
        self.seg = seg
        self.n = n

    def init(self, p):
        self.pts = [(p[0], p[1] + i * self.seg) for i in range(self.n)]
        self.prev = list(self.pts)

    def step(self, anchor, dt: float, gravity: float = 1500.0, drag: float = 4.2):
        self.pts[0] = anchor
        self.prev[0] = anchor
        for i in range(1, self.n):
            x, y = self.pts[i]
            px, py = self.prev[i]
            vx, vy = (x - px) * (1 - drag * dt), (y - py) * (1 - drag * dt)
            nx, ny = x + vx, y + vy + gravity * dt * dt
            self.prev[i] = (x, y)
            self.pts[i] = (nx, ny)
        for _ in range(3):  # constraint passes keep the segment lengths
            for i in range(1, self.n):
                ax, ay = self.pts[i - 1]
                bx, by = self.pts[i]
                dx, dy = bx - ax, by - ay
                d = math.hypot(dx, dy) or 1e-6
                diff = (d - self.seg) / d
                if i == 1:
                    self.pts[i] = (bx - dx * diff, by - dy * diff)
                else:
                    self.pts[i - 1] = (ax + dx * diff * 0.5, ay + dy * diff * 0.5)
                    self.pts[i] = (bx - dx * diff * 0.5, by - dy * diff * 0.5)


def _rot(x: float, y: float, a: float) -> tuple[float, float]:
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def ik2(s, t, l1: float, l2: float, bend: float) -> tuple[tuple, tuple]:
    """Two-bone IK: returns (elbow, hand).  bend = +1/-1 picks the elbow side."""
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = math.hypot(dx, dy)
    dmax = l1 + l2 - 0.5
    d = max(1e-3, min(d, dmax))
    ux, uy = dx / max(1e-3, math.hypot(dx, dy)), dy / max(1e-3, math.hypot(dx, dy))
    cos_a = clamp01((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)) if False else (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a = math.acos(max(-1.0, min(1.0, cos_a)))
    ex, ey = _rot(ux * l1, uy * l1, a * bend)
    elbow = (s[0] + ex, s[1] + ey)
    hand = (s[0] + ux * d, s[1] + uy * d)
    return elbow, hand


class Hand:
    def __init__(self):
        self.pose = 'idle'       # idle | point | palm | hold | fist
        self.x = self.y = 0.0
        self.sx = Spring(0.0, 320.0, 26.0)   # hand position springs (world)
        self.sy = Spring(0.0, 320.0, 26.0)
        self.dir = (1.0, 0.0)                 # where an index finger points
        self.mode = 'touch'                   # touch: hand reaches the target; aim: points at it
        self.aim_at = None
        self.gesture_t0 = -1.0
        self.gesture_from = None
        self.gesture_to = None
        self.travel = 0.0


class Archivist:
    def __init__(self, x: float, ground: float, scale: float = 1.0, facing: int = 1):
        self.x, self.ground, self.scale = float(x), float(ground), float(scale)
        self.facing = facing
        self.t = 0.0
        self.lean = Spring(0.0, 90.0, 15.0)
        self.lag1 = Spring(0.0, 120.0, 14.0)    # upper spine follows the lean a frame late
        self.head_tilt = Spring(0.0, 160.0, 13.0)
        self.sqx = Spring(1.0, 260.0, 15.0)
        self.sqy = Spring(1.0, 260.0, 15.0)
        self.bob = Spring(0.0, 140.0, 13.0)
        self.move_from, self.move_to, self.move_t0, self.move_dur = self.x, self.x, -1.0, 1.0
        self.speed = 0.0
        self.phase = 0.0
        self.feet = [{'plant': self.x - 34 * scale, 'from': self.x - 34 * scale, 'to': self.x - 34 * scale, 'lift': 0.0},
                     {'plant': self.x + 34 * scale, 'from': self.x + 34 * scale, 'to': self.x + 34 * scale, 'lift': 0.0}]
        self.prev_u = [0.0, 0.0]
        self.hands = [Hand(), Hand()]   # 0 = front (toward facing), 1 = back
        self.hands[0].sx.x = self.hands[0].sx.target = x + 66 * facing * scale
        self.hands[0].sy.x = self.hands[0].sy.target = ground - 150 * scale
        self.hands[1].sx.x = self.hands[1].sx.target = x - 66 * facing * scale
        self.hands[1].sy.x = self.hands[1].sy.target = ground - 146 * scale
        self.tie = Chain(4, 15.0 * scale)
        self.tail_l = Chain(3, 16.0 * scale)
        self.tail_r = Chain(3, 16.0 * scale)
        self.chain_sway = Spring(0.0, 90.0, 9.0)
        self.expression = 'neutral'
        self.mouth = 0.0
        self.blink_t = -1.0
        self.next_blink = 2.4
        self.look = (0.0, 0.0)       # -1..1 x, y gaze offset
        self.look_x = Spring(0.0, 60.0, 12.0)
        self.look_y = Spring(0.0, 60.0, 12.0)
        self.visible = 1.0
        self.holding = None          # world anchor for a held object
        self.reaction = (None, -1.0)
        self._inited = False
        self.reach_log: list[str] = []
        self.hop_t0 = self.crouch_t0 = -1.0
        self.gesture_log: list[tuple] = []      # (t, hand, pose, mode)

    # ── commands (called by scenes) ────────────────────────────────────────
    def walk_to(self, x: float, t0: float, dur: float = 1.2):
        self.move_from, self.move_to, self.move_t0, self.move_dur = self.x, float(x), t0, dur

    def face(self, facing: int):
        self.facing = facing

    @property
    def reach(self) -> float:
        return (74 + 70 - 6) * self.scale

    def reach_point(self, hand: int, target, stop: float = 0.0):
        """Where the hand can go for `target`: the target itself when it is inside the arm's reach
        (minus `stop` px, so a fingertip stops ON an edge), otherwise a point along the line to it."""
        sh = self.shoulder(hand)
        tx, ty = float(target[0]), float(target[1])
        dx, dy = tx - sh[0], ty - sh[1]
        d = math.hypot(dx, dy) or 1e-6
        ux, uy = dx / d, dy / d
        lim = self.reach - 8
        # clearly above or below the shoulder: rising onto the toes / dipping buys another 46 units
        if d - stop <= lim or (d - stop <= lim + 46 * self.scale and abs(dy) > 110):
            return 'touch', (tx - ux * stop, ty - uy * stop)
        k = max(0.0, d - stop - self.reach * 0.14)
        return 'aim', (sh[0] + ux * min(k, self.reach * 0.9), sh[1] + uy * min(k, self.reach * 0.9))

    def gesture(self, hand: int, pose: str, target, t0: float, stop: float = 0.0):
        """Start a point / palm / hold / fist gesture of `hand` (0 front, 1 back) toward a world point.
        The hand travels to the target when the arm can reach it, otherwise it aims along the line to it."""
        h = self.hands[hand]
        mode, pt = self.reach_point(hand, target, stop)
        h.pose = pose
        h.mode = mode
        h.aim_at = (float(target[0]), float(target[1]))
        h.gesture_t0 = t0
        h.gesture_from = (h.sx.x, h.sy.x)
        h.gesture_to = pt
        h.travel = 0.0
        h.warned = False
        self.gesture_log.append((round(self.t, 2), hand, pose, mode))
        # out-of-band targets: rise onto the toes (hop) or dip (crouch) so the hand gets closer
        sh = self.shoulder(hand)
        dy = target[1] - sh[1]
        if mode == 'touch' and dy < -110:
            self.hop_t0 = t0 + 0.1
        elif mode == 'touch' and dy > 110:
            self.crouch_t0 = t0 + 0.1

    def release(self, hand: int):
        h = self.hands[hand]
        h.pose = 'idle'
        h.gesture_to = None

    def react(self, kind: str, t0: float):
        self.reaction = (kind, t0)

    def look_at(self, x: float, y: float):
        hx, hy = self.head()
        dx, dy = x - hx, y - hy
        self.look_x.target = max(-1.0, min(1.0, dx / 420.0))
        self.look_y.target = max(-1.0, min(1.0, dy / 300.0))

    # ── simulation ─────────────────────────────────────────────────────────
    def step(self, dt: float, talking: float = 0.0):
        self.t += dt
        t = self.t
        # locomotion
        if self.move_t0 >= 0 and t >= self.move_t0:
            u = clamp01((t - self.move_t0) / self.move_dur)
            nx = lerp(self.move_from, self.move_to, ease_in_out(u))
            self.speed = (nx - self.x) / max(dt, 1e-6)
            self.x = nx
            if u >= 1:
                self.move_t0 = -1.0
                self.speed = 0.0
        else:
            self.speed *= 0.8
        v = abs(self.speed)
        if v > 6:
            self.phase += dt * (v / (92.0 * self.scale)) * math.pi      # stride length ~ 92 px
            self.bob.target = -3.0 * self.scale * math.sin(self.phase * 2) ** 2
            self.lean.target = 0.16 if self.move_to >= self.move_from else -0.16
        else:
            self.bob.target = 0.0
            if self.reaction[0] is None:
                self.lean.target = 0.0
        period = 2 * math.pi / max(1e-6, (v / (92.0 * self.scale)) * math.pi) if v > 6 else 0.0
        for i, f in enumerate(self.feet):
            u = ((self.phase / (2 * math.pi)) + i * 0.5) % 1.0
            if v > 6:
                if u < self.prev_u[i]:          # a new swing starts: remember where the foot was
                    f['from'] = f['plant']
                    f['to'] = self.x + (0.5 * period * v) * (0.92 if i == 0 else 0.92) * (1 if self.move_to >= self.move_from else -1) * 1.0
                if u < 0.5:
                    p = ease_in_out(u / 0.5)
                    f['plant'] = lerp(f['from'], f['to'], p)
                    f['lift'] = math.sin(math.pi * p) * 20.0 * self.scale
                else:
                    f['plant'] = f['to']
                    f['lift'] = 0.0
            else:
                f['lift'] *= 0.7
                home = self.x + (-34 if i == 1 else 34) * self.scale
                f['plant'] = lerp(f['plant'], home, 0.25)
            self.prev_u[i] = u
        # reactions: anticipation coil, strike, settle
        kind, t0 = self.reaction
        if kind and t >= t0:
            e = t - t0
            if kind == 'recoil':
                self.lean.target = -0.02 if e < 0.12 else -0.26 if e < 0.6 else 0.0
                self.sqy.target = 1.06 if e < 0.12 else 1.0
                self.head_tilt.target = -0.12 if e < 0.7 else 0.0
            elif kind == 'nod':
                self.head_tilt.target = 0.22 if 0.1 < e < 0.35 else -0.05 if 0.35 <= e < 0.6 else 0.0
            elif kind == 'slam':
                if e < 0.1:
                    self.sqy.target = 1.07
                elif e < 0.3:
                    self.sqy.target = 0.93
                    self.sqx.target = 1.05
                    self.lean.target = 0.22
                else:
                    self.sqy.target = self.sqx.target = 1.0
                    self.lean.target = 0.0
            elif kind == 'shrug':
                self.lean.target = -0.05 if e < 1.2 else 0.0
            if e > 1.4:
                self.reaction = (None, -1.0)
                self.sqx.target = self.sqy.target = 1.0
        if self.hop_t0 >= 0 and t >= self.hop_t0:          # rise onto the toes to reach a high target
            e = t - self.hop_t0
            if e < 0.14:                       # anticipation: dip and compress
                self.sqy.target, self.sqx.target, self.bob.target = 0.94, 1.05, 8 * self.scale
            elif e < 0.34:                     # push off: stretch up
                self.sqy.target, self.sqx.target, self.bob.target = 1.06, 0.97, -34 * self.scale
            elif e < 1.1:                      # stay on the toes while the hand taps
                self.sqy.target, self.sqx.target, self.bob.target = 1.0, 1.0, -26 * self.scale
            else:                              # settle with a small overshoot from the springs
                self.sqy.target = self.sqx.target = 1.0
                self.bob.target = 0.0
                self.hop_t0 = -1.0
        if self.crouch_t0 >= 0 and t >= self.crouch_t0:    # dip to reach a low target
            e = t - self.crouch_t0
            if e < 1.3:
                self.sqy.target, self.sqx.target, self.bob.target = 0.9, 1.05, 12 * self.scale
                self.lean.target = 0.12
            else:
                self.sqy.target = self.sqx.target = 1.0
                self.bob.target = 0.0
                self.crouch_t0 = -1.0
        self.lean.step(dt)
        self.lag1.target = self.lean.x
        self.lag1.step(dt)
        self.sqx.step(dt)
        self.sqy.step(dt)
        self.bob.step(dt)
        self.head_tilt.step(dt)
        # hands: gesture phases (wind-up -> strike -> hold) else idle sway
        for i, h in enumerate(self.hands):
            if h.gesture_to is not None and h.gesture_t0 >= 0:
                e = t - h.gesture_t0
                hipx, hipy = self.hip()
                sh = self.shoulder(i)
                if e < 0:
                    pass
                elif e < WIND_UP:                                   # anticipation: pull back toward the shoulder
                    k = ease_out_cubic(e / WIND_UP)
                    h.sx.target = lerp(h.gesture_from[0], sh[0] + (h.gesture_from[0] - sh[0]) * 0.35, k)
                    h.sy.target = lerp(h.gesture_from[1], sh[1] + (h.gesture_from[1] - sh[1]) * 0.35 + 10, k)
                else:                                               # strike with overshoot, then settle on the target
                    k = ease_out_back(clamp01((e - WIND_UP) / (TAP_HIT - WIND_UP)), 1.1)
                    h.sx.target = lerp(h.gesture_from[0], h.gesture_to[0], k)
                    h.sy.target = lerp(h.gesture_from[1], h.gesture_to[1], k)
                aim = h.aim_at or h.gesture_to
                dx, dy = aim[0] - sh[0], aim[1] - sh[1]
                d = math.hypot(dx, dy) or 1e-6
                h.dir = (dx / d, dy / d)
            else:
                hx0 = self.x + (66 if i == 0 else -66) * self.facing * self.scale
                hy0 = self.ground - (150 if i == 0 else 146) * self.scale + math.sin(t * 1.7 + i) * 2.5
                h.sx.target = lerp(h.sx.x, hx0, 0.5)
                h.sy.target = hy0
            h.sx.step(dt)
            h.sy.step(dt)
        # follow-through chains
        self.chain_sway.target = -self.speed * 0.02
        self.chain_sway.step(dt)
        self.look_x.step(dt)
        self.look_y.step(dt)
        self.mouth = talking
        # blink clock
        if self.blink_t < 0 and t >= self.next_blink:
            self.blink_t = t
        if self.blink_t >= 0 and t - self.blink_t > 0.13:
            self.blink_t = -1.0
            self.next_blink = t + 2.2 + ((int(t * 7) * 37) % 27) / 10.0
        self._step_chains(dt)

    # ── skeleton (world coordinates) ───────────────────────────────────────
    def hip(self):
        return (self.x, self.ground - 168.0 * self.scale * self.sqy.x + self.bob.x)

    def shoulder(self, i: int):
        cx, cy = self.chest()
        off = 44.0 * self.scale * self.sqx.x
        return (cx + (off if i == 0 else -off), cy + (0 if i == 0 else 3))

    def chest(self):
        hx, hy = self.hip()
        tx, ty = _rot(0.0, -118.0 * self.scale * self.sqy.x, self.lag1.x * self.facing)
        return (hx + tx, hy + ty)

    def neck(self):
        cx, cy = self.chest()
        tx, ty = _rot(0.0, -14.0 * self.scale * self.sqy.x, self.lag1.x * self.facing)
        return (cx + tx, cy + ty)

    def head(self):
        nx, ny = self.neck()
        a = self.lag1.x * 0.55 * self.facing + self.head_tilt.x
        tx, ty = _rot(0.0, -58.0 * self.scale * self.sqy.x, a)
        return (nx + tx, ny + ty)

    def _step_chains(self, dt: float):
        nx, ny = self.neck()
        if not self._inited:
            self.tie.init((nx, ny + 4))
            self.tail_l.init((self.x - 22 * self.scale, self.ground - 166 * self.scale))
            self.tail_r.init((self.x + 22 * self.scale, self.ground - 166 * self.scale))
            self._inited = True
        dt = max(1e-3, min(dt, 1 / 20))
        self.tie.pts[0] = (nx + 4 * self.facing, ny + 6)
        self.tie.step(self.tie.pts[0], dt, gravity=900.0, drag=6.0)
        hx, hy = self.hip()
        self.tail_l.step((hx - 24 * self.scale, hy + 4), dt, gravity=1400.0, drag=5.0)
        self.tail_r.step((hx + 24 * self.scale, hy + 4), dt, gravity=1400.0, drag=5.0)

    # ── drawing ────────────────────────────────────────────────────────────
    def draw(self, L, a: float = 1.0, claim_key: str | None = None):
        """Two passes: a light rim silhouette (separates the navy suit from the navy wall), then colour."""
        if a <= 0.01:
            return
        s, f = self.scale, self.facing
        hx, hy = self.hip()
        cx, cy = self.chest()
        nx, ny = self.neck()
        hdx, hdy = self.head()
        k = s
        # ground shadow
        L.ellipse(hx - 62 * k * self.sqx.x, self.ground - 9 * k, hx + 62 * k * self.sqx.x, self.ground + 9 * k, fill='paper_shadow', a=0.42 * a)
        strokes: list[tuple] = []       # (pts, width, colour, alpha)
        # coat tails (behind the legs)
        for chain in (self.tail_l, self.tail_r):
            if len(chain.pts) >= 3:
                strokes.append((chain.pts, 30 * k, 'navy3', a))
        legs = [(1, a * 0.9), (0, a)]
        arms = [(1, a * 0.9), (0, a)]
        for i, al in legs:
            strokes += self._leg_strokes(i, al)
        strokes.append(([(hx, hy + 6 * k), (cx, cy)], 84 * k * self.sqx.x, 'navy', a))
        for i, al in arms:
            strokes += self._arm_strokes(i, al)
        # pass 1: rim
        for pts, w, col, al in strokes:
            L.line(pts, 'rim', width=w + 7 * k, a=0.42 * al)
        rx, ry = 36 * k * self.sqx.x, 43 * k * self.sqy.x
        L.ellipse(hdx - rx - 4 * k, hdy - ry - 4 * k, hdx + rx + 4 * k, hdy + ry + 4 * k, fill='rim', a=0.42 * a)
        # pass 2: colour (back to front)
        for i, al in legs:
            if i == 1:
                self._leg(L, i, al)
        for i, al in arms:
            if i == 1:
                self._arm(L, i, al)
        for chain in (self.tail_l, self.tail_r):
            if len(chain.pts) >= 3:
                L.line(chain.pts, 'navy3', width=30 * k, a=a)
        L.line([(hx, hy + 6 * k), (cx, cy)], 'navy', width=84 * k * self.sqx.x, a=a)
        shx0, shy0 = self.shoulder(0)
        shx1, shy1 = self.shoulder(1)
        mx, my = (shx0 + shx1) / 2, (shy0 + shy1) / 2
        # shirt wedge, lapels, vest buttons
        L.poly([(mx + (shx0 - shx1) * 0.2, my - 2), (mx - (shx0 - shx1) * 0.2, my - 2), (cx, cy + 72 * k)], fill='ivory', a=a)
        L.poly([(shx0, shy0 - 4), (shx0 - f * 12 * k, shy0 + 8 * k), (cx + f * 24 * k, cy + 64 * k), (cx + f * 8 * k, cy + 74 * k), (shx0, shy0 + 20 * k)], fill='navy3', a=a)
        L.poly([(shx1, shy1 - 4), (shx1 + f * 12 * k, shy1 + 8 * k), (cx - f * 24 * k, cy + 64 * k), (cx - f * 8 * k, cy + 74 * k), (shx1, shy1 + 20 * k)], fill='navy3', a=a)
        for i in range(2):
            L.circle(cx + f * 2 * k, cy + 50 * k + i * 20 * k, 3.2 * k, fill='brass', a=a)
        # pocket-watch chain (sways with the walk)
        sway = self.chain_sway.x * 60.0
        p0 = (cx - f * 22 * k, cy + 26 * k)
        p1 = (cx - f * 2 * k + sway * 0.4, cy + 52 * k)
        p2 = (cx + f * 20 * k, cy + 40 * k)
        pts = []
        for i in range(13):
            u = i / 12
            pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                        (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]))
        L.line(pts, 'brass_hi', width=3.4 * k, a=0.95 * a)
        L.circle(p2[0], p2[1], 5.2 * k, fill='brass_hi', a=a)
        # tie (follow-through chain)
        if len(self.tie.pts) >= 4:
            L.line(self.tie.pts, 'brass', width=13 * k, a=a)
            L.circle(self.tie.pts[0][0], self.tie.pts[0][1], 7.5 * k, fill='brass_deep', a=a)
            ex, ey = self.tie.pts[-1]
            L.poly([(ex - 8 * k, ey - 2 * k), (ex + 8 * k, ey - 2 * k), (ex, ey + 13 * k)], fill='brass', a=a)
        # neck + head
        L.line([(nx, ny), (hdx, hdy + 30 * k)], 'skin', width=18 * k, a=a)
        self._head(L, a)
        # front leg and arm on top
        self._leg(L, 0, a)
        self._arm(L, 0, a)
        if claim_key:
            L.canvas.claim(claim_key, (self.x - 84 * k, self.ground - 404 * k, self.x + 84 * k, self.ground + 4 * k), allow_caption=False)

    def _leg_geo(self, i: int):
        s, f = self.scale, self.facing
        hx, hy = self.hip()
        hip = (hx + (-15 if i else 15) * s, hy)
        ft = self.feet[i]
        ankle = (ft['plant'], self.ground - 9 * s - ft['lift'])
        l1, l2 = 92 * s, 84 * s
        dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
        raw = math.hypot(dx, dy) or 1e-6
        d = min(raw, l1 + l2 - 1.0)
        knee, foot = ik2(hip, (hip[0] + dx / raw * d, hip[1] + dy / raw * d), l1, l2, -f)
        toe = (foot[0] + f * 34 * s, foot[1] + 2 * s)
        return hip, knee, foot, toe

    def _leg_strokes(self, i: int, a: float):
        s = self.scale
        hip, knee, foot, toe = self._leg_geo(i)
        return [([hip, knee, foot], 19 * s, 'navy2', a), ([(foot[0] - self.facing * 8 * s, foot[1] + 3 * s), toe], 13 * s, 'oxblood2', a)]

    def _leg(self, L, i: int, a: float):
        for pts, w, col, al in self._leg_strokes(i, a):
            L.line(pts, col, width=w, a=al)

    def _arm_geo(self, i: int):
        s = self.scale
        sh = self.shoulder(i)
        h = self.hands[i]
        elbow, hand = ik2(sh, (h.sx.x, h.sy.x), 74 * s, 70 * s, 1 if i == 0 else -1)
        return sh, elbow, hand

    def _arm_strokes(self, i: int, a: float):
        s = self.scale
        sh, elbow, hand = self._arm_geo(i)
        col = 'navy3' if i else 'navy2'
        return [([sh, elbow], 17 * s, col, a), ([elbow, hand], 15 * s, col, a), ([(elbow[0], elbow[1]), (elbow[0] + 0.01, elbow[1] + 0.01)], 15 * s, col, a)]

    def _arm(self, L, i: int, a: float):
        s = self.scale
        sh, elbow, hand = self._arm_geo(i)
        sleeve = 'navy3' if i else 'navy2'
        L.line([sh, elbow], sleeve, width=17 * s, a=a)
        L.line([elbow, hand], sleeve, width=15 * s, a=a)
        h = self.hands[i]
        # hand: a skin disc with an ink edge; the pose adds fingers
        if h.pose == 'point':
            dx, dy = h.dir
            L.line([hand, (hand[0] + dx * 27 * s, hand[1] + dy * 27 * s)], 'ink', width=12 * s, a=a)
            L.line([hand, (hand[0] + dx * 27 * s, hand[1] + dy * 27 * s)], 'skin', width=9 * s, a=a)
            L.circle(hand[0], hand[1], 12 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 10.5 * s, fill='skin', a=a)
        elif h.pose == 'palm':
            for j in range(4):
                ang = -0.75 + j * 0.5
                tip = (hand[0] + math.sin(ang) * 22 * s, hand[1] - math.cos(ang) * 22 * s)
                L.line([hand, tip], 'ink', width=9.5 * s, a=a)
                L.line([hand, tip], 'skin', width=7 * s, a=a)
            L.circle(hand[0], hand[1], 14.5 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 13 * s, fill='skin', a=a)
        elif h.pose == 'hold':
            L.circle(hand[0], hand[1], 15 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 13.5 * s, fill='skin', a=a)
        elif h.pose == 'fist':
            L.circle(hand[0], hand[1], 14 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 12 * s, fill='skin', a=a)
        else:
            L.circle(hand[0], hand[1], 13.5 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 12 * s, fill='skin', a=a)

    def _head(self, L, a: float):
        s, f = self.scale, self.facing
        hx, hy = self.head()
        rx, ry = 36 * s * self.sqx.x, 43 * s * self.sqy.x
        tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
        # hair cap (behind the face) then the face
        L.ellipse(hx - rx - 3 * s, hy - ry - 5 * s, hx + rx + 3 * s, hy + ry * 0.55, fill='hair', a=a)
        L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, fill='skin', a=a)
        # side part: a swept lock on the facing side
        L.poly([(hx - f * rx * 0.95, hy - ry * 0.35), (hx - f * rx * 0.2, hy - ry * 1.08), (hx + f * rx * 0.55, hy - ry * 0.95),
                (hx + f * rx * 0.1, hy - ry * 0.55)], fill='hair', a=a)
        # ear
        L.circle(hx - f * rx * 0.92, hy + 2 * s, 7 * s, fill='skin', outline='ink_soft', width=1.6, a=a)
        # glasses
        lx = f * 7 * s
        lookx, looky = self.look_x.x * 4 * s, self.look_y.x * 3 * s
        blink = self.blink_t >= 0
        for side in (-1, 1):
            gx, gy = hx + lx + side * 14 * s + tilt * 10, hy - 4 * s
            L.circle(gx, gy, 12 * s, outline='brass', width=3.2 * s, a=a)
            if blink:
                L.line([(gx - 6 * s, gy), (gx + 6 * s, gy)], 'ink', width=2.4 * s, a=a)
            else:
                L.circle(gx + lookx, gy + looky, 3.4 * s, fill='ink', a=a)
        L.line([(hx + lx - 2 * s, hy - 4 * s), (hx + lx + 2 * s, hy - 4 * s)], 'brass', width=3.0 * s, a=a)
        L.line([(hx + lx - 26 * s, hy - 4 * s), (hx - f * rx * 0.92, hy - 2 * s)], 'brass', width=2.6 * s, a=a)
        # brows
        b = 0.0
        if self.expression == 'aha' or self.expression == 'happy':
            b = -5 * s
        elif self.expression == 'concerned':
            b = 3 * s
        for side in (-1, 1):
            gx = hx + lx + side * 14 * s
            gy = hy - 21 * s + b + (2 * s if self.expression == 'concerned' and side == f else 0)
            L.line([(gx - 9 * s, gy + (2 * s if self.expression == 'stern' else 0)), (gx + 9 * s, gy - (2 * s if self.expression == 'stern' else 0))], 'hair', width=3.6 * s, a=a)
        # nose + mouth (opens with the narration)
        L.line([(hx + lx + f * 2 * s, hy + 8 * s), (hx + lx + f * 6 * s, hy + 12 * s)], 'ink_soft', width=2.2 * s, a=a)
        mw, mo = 15 * s, (3 + 15 * self.mouth) * s
        if self.expression == 'happy' or self.expression == 'aha':
            L.arc(hx + lx - mw, hy + 15 * s - mo, hx + lx + mw, hy + 15 * s + mo + 6 * s, 10, 170, 'ink', width=3.0 * s, a=a)
        else:
            L.ellipse(hx + lx - mw / 2, hy + 19 * s - mo / 2, hx + lx + mw / 2, hy + 19 * s + mo / 2, fill='ink', a=a)
