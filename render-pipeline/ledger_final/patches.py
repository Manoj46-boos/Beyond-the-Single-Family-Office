"""ledger_final.patches — character/rig level fixes (review Part 2 C1-C3, H1-H2, M2, M6; Part 3 R1-R4, R9).

Owns, from this layer on:
  * Scene.follow      — a started gesture is never re-queued (grip verb works: F-C1)
  * Archivist.gesture — h.dir aims at the target on frame 1 (no off-frame rod: F-C3)
  * RT._beats         — staged scenes never walk; walk targets keep claims off the board (F-C2/C4)
  * legs              — soft knees, near-parallel rest feet (F-H1) + walk smear (R9)
  * arm               — rod reaches the aimed edge (R2), honest idle hand glyph (R3/F-M6)
  * head/draw         — head v5 (46/56 + ink contour + stronger side part), viseme mouth (R3/R4/H2)
  * ghosts            — network previews are circles (F-M2)
"""
from __future__ import annotations

import math

import ledger.scenes as SC
from ledger.character import Archivist, TAP_HIT
from ledger.scenes import Scene
from ledger_premium.upgrades import ArchivistPlus
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
import ledger_director_v2.patches as V2P

# ── F-C1 + F-C3: follow() keeps gesture_t0 >= 0; frame-1 dir is honest ────────
_orig_place = Scene._place


def _follow_final(self, key: str, hand: int, pose: str, target, t: float):
    ch = self.ch
    if ch is None:
        return
    h = ch.hands[hand]
    stop = (SC._STOP[pose] + 2) * ch.scale
    mode, pt = _orig_place(self, hand, target, stop)
    if getattr(self, '_follow_key', None) != key or h.gesture_to is None:
        ch.gesture(hand, pose, target, ch.t, stop=stop)
        sh = ch.shoulder(hand)
        dx, dy = target[0] - sh[0], target[1] - sh[1]
        d = math.hypot(dx, dy) or 1e-6
        h.dir = (dx / d, dy / d)
        self._follow_key = key
        self.events.append((self.run.start + t, 'tap' if mode == 'touch' else 'aim'))
        ch.look_at(*target)
    else:
        h.gesture_to = pt
        h.aim_at = (float(target[0]), float(target[1]))
    h.mode = mode
    h.gesture_t0 = min(h.gesture_t0, ch.t - TAP_HIT - 0.01)
    if h.gesture_t0 < 0:                       # F-C1: a started gesture is not a pending one
        h.gesture_t0 = 0.0
    self.last_gesture = ch.t


Scene.follow = _follow_final

_orig_gesture = Archivist.gesture


def _gesture_final(self, hand: int, pose: str, target, t0: float, stop: float = 0.0):
    _orig_gesture(self, hand, pose, target, t0, stop)
    h = self.hands[hand]
    sh = self.shoulder(hand)
    dx, dy = float(target[0]) - sh[0], float(target[1]) - sh[1]
    d = math.hypot(dx, dy) or 1e-6
    h.dir = (dx / d, dy / d)                   # F-C3: no default (1, 0) frame


Archivist.gesture = _gesture_final
ArchivistPlus.gesture = _gesture_final

# ── F-C2 + F-C4: beat engine v6 = final owner (staged guard + walk clamp 448) ─
_STAGED = ('statement', 'presenter', 'end', 'myth')


def _beats_v6(self, t: float):
    if self.plan.get('kind') in _STAGED:
        ch = self.ch
        if ch is None or not self.els:
            return
        if t < 1.2:
            self._beat_i = 0
            self._last_beat = -2.0
            return
        if t - getattr(self, '_last_beat', -2.0) < RT.BEAT_GAP:
            return
        self._last_beat = float(t)
        kind = V2P._CYCLE_V2[getattr(self, '_beat_i', 0) % len(V2P._CYCLE_V2)]
        self._beat_i = getattr(self, '_beat_i', 0) + 1
        act = self.els[self.active(t)]
        if kind == 'repulse':
            if act['t'] <= t:
                act.setdefault('repulses', []).append(t)
                act['pop_t'] = t
        elif kind == 'gesture':
            if t - self.last_gesture > 2.3 and act['t'] <= t:
                again = dict(act, t=t + TAP_HIT, g=False)
                again['pop_t'] = act.get('pop_t', act['t'])
                self.interact(again)
        elif kind == 'look':
            others = [e for e in self.els if e is not act and e['t'] <= t]
            if others:
                x0, y0, x1, y1 = others[(self._beat_i // 2) % len(others)]['rect']
                ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
        # 'walk' excluded: staged scenes keep their staging
        return
    ch = self.ch
    if ch is None or not self.els:
        return
    if t < 1.2:
        self._beat_i = 0
        self._last_beat = -2.0
        return
    if t - getattr(self, '_last_beat', -2.0) < RT.BEAT_GAP:
        return
    self._last_beat = float(t)
    act = self.els[self.active(t)]
    kind = V2P._CYCLE_V2[getattr(self, '_beat_i', 0) % len(V2P._CYCLE_V2)]
    self._beat_i = getattr(self, '_beat_i', 0) + 1
    if kind == 'repulse':
        if act['t'] <= t:
            act.setdefault('repulses', []).append(t)
            act['pop_t'] = t
    elif kind == 'gesture':
        if t - self.last_gesture > 2.3:
            again = dict(act, t=t + TAP_HIT, g=False)
            again['pop_t'] = act.get('pop_t', act['t'])
            self.interact(again)
    elif kind == 'look':
        others = [e for e in self.els if e is not act and e['t'] <= t]
        if others:
            x0, y0, x1, y1 = others[(self._beat_i // 2) % len(others)]['rect']
            ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
    elif kind == 'walk':
        x0 = act['rect'][0]
        target = max(250.0, min(448.0, x0 - 220.0))   # claim 448+109=557 < board edge 560
        if abs(ch.x - target) > 40:
            ch.walk_to(target, ch.t, 1.15)


RT._beats = _beats_v6

# ── F-H1: soft knees, near-parallel rest feet ─────────────────────────────────
def _leg_geo_final(self, i: int):
    s, f = self.scale, self.facing
    hx, hy = self.hip()
    hip = (hx + (-15 if i else 15) * s, hy)
    ft = self.feet[i]
    ax = ft['plant']
    if abs(self.speed) < 6:
        ax += (2 if i == 0 else -2) * f * s            # near-parallel rest feet
    ankle = (ax, self.ground - 9 * s - ft['lift'])
    l1, l2 = 92 * s, 84 * s
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    raw = math.hypot(dx, dy) or 1e-6
    d = min(raw, l1 + l2 - 1.0)
    cos_a = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a = math.acos(max(-1.0, min(1.0, cos_a)))
    bend = (-f) if i == 0 else f
    c, sn = math.cos(a * bend * 0.18), math.sin(a * bend * 0.18)   # near-straight at rest
    ux, uy = dx / raw, dy / raw
    knee = (hip[0] + ux * l1 * c - uy * l1 * sn, hip[1] + ux * l1 * sn + uy * l1 * c)
    foot = (hip[0] + ux * d, hip[1] + uy * d)
    toe = (foot[0] + f * (34 if i == 0 else 14) * s, foot[1] + 2 * s)
    return hip, knee, foot, toe


Archivist._leg_geo = _leg_geo_final
ArchivistPlus._leg_geo = _leg_geo_final

# ── R9: motion smear on the swinging leg (follow-through at feed scale) ───────
_orig_leg_strokes = Archivist._leg_strokes


def _leg_strokes_final(self, i: int, a: float):
    strokes = _orig_leg_strokes(self, i, a)
    v = abs(self.speed)
    if v > 160 and i == (0 if self.speed > 0 else 1):
        hip, knee, foot, _toe = self._leg_geo(i)
        dxs = -self.facing * min(20.0, v * 0.05) * self.scale
        strokes.append(([(knee[0] + dxs, knee[1]), (foot[0] + dxs, foot[1] + 2 * self.scale)],
                        10.0 * self.scale, 'navy2', 0.42 * a))
    return strokes


Archivist._leg_strokes = _leg_strokes_final
ArchivistPlus._leg_strokes = _leg_strokes_final

# ── R2 + R3/F-M6: arm final — rod reaches the aimed edge; honest idle hand ────
def _arm_final(self, L, i: int, a: float):
    s = self.scale
    sh, elbow, hand = self._arm_geo(i)
    sleeve = 'navy3' if i else 'navy2'
    L.line([sh, elbow], sleeve, width=16 * s, a=a)
    L.line([elbow, hand], sleeve, width=13.5 * s, a=a)
    ux, uy = hand[0] - elbow[0], hand[1] - elbow[1]
    dl = math.hypot(ux, uy) or 1e-6
    ux, uy = ux / dl, uy / dl
    cw = 15 * s
    L.line([(hand[0] - ux * 16 * s - uy * cw / 2, hand[1] - uy * 16 * s + ux * cw / 2),
            (hand[0] - ux * 16 * s + uy * cw / 2, hand[1] - uy * 16 * s - ux * cw / 2)],
           'ivory', width=5.0 * s, a=a)
    h = self.hands[i]
    # D-05/R2: dashed brass sight-line; the rod now runs to the aimed edge (entry - 4)
    if getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm') and h.gesture_to is not None:
        rect = getattr(h, 'target_rect', None)
        dxx, dyy = h.dir
        far = 320 * s
        if rect and len(rect) == 4:
            ent = PR._ray_entry(hand[0], hand[1], dxx, dyy, rect)
            if ent < 1100 * s:
                far = max(0.0, ent - 4 * s)            # R2/F-L3: the rod spans to the aimed edge
        if far > 12 * s:
            seg = 9 * s
            d = 12 * s
            while d < far:
                e2 = min(d + seg, far)
                L.line([(hand[0] + dxx * d, hand[1] + dyy * d), (hand[0] + dxx * e2, hand[1] + dyy * e2)],
                       'brass_hi', width=3.2 * s, a=0.75 * a)
                d = e2 + 6 * s
    if h.pose == 'point':
        dx, dy = h.dir
        L.line([hand, (hand[0] + dx * 25 * s, hand[1] + dy * 25 * s)], 'ink', width=10 * s, a=a)
        L.line([hand, (hand[0] + dx * 25 * s, hand[1] + dy * 25 * s)], 'skin', width=7.5 * s, a=a)
        L.circle(hand[0], hand[1], 11 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 9.5 * s, fill='skin', a=a)
    elif h.pose == 'palm':
        for j in range(4):
            ang = -0.72 + j * 0.48
            tip = (hand[0] + math.sin(ang) * 20 * s, hand[1] - math.cos(ang) * 20 * s)
            L.line([hand, tip], 'ink', width=7.5 * s, a=a)
            L.line([hand, tip], 'skin', width=5.5 * s, a=a)
        L.circle(hand[0], hand[1], 12.5 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 11 * s, fill='skin', a=a)
    elif h.pose in ('hold', 'fist'):
        L.circle(hand[0], hand[1], 12 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 10.5 * s, fill='skin', a=a)
        if h.pose == 'hold':
            L.line([(hand[0] - 6 * s, hand[1] + 7 * s), (hand[0] + 6 * s, hand[1] + 7 * s)], 'ink_soft',
                   width=2.0 * s, a=0.6 * a)
    else:
        # R3/F-M6: relaxed idle — smaller palm, two soft fingers hanging
        L.circle(hand[0], hand[1], 9.6 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 8.2 * s, fill='skin', a=a)
        for ddx in (-2.6, 2.6):
            L.line([(hand[0] + ddx * s, hand[1] + 2 * s),
                    (hand[0] + self.facing * (ddx + 1.4) * s, hand[1] + 12.5 * s)],
                   'skin', width=4.4 * s, a=a)


Archivist._arm = _arm_final
ArchivistPlus._arm = _arm_final

# ── R3 + R4/F-H2: head v5 (ink contour, stronger part) + viseme mouth ─────────
def _head_final(self, L, a: float):
    s, f = self.scale, self.facing
    hx, hy = self.head()
    rx, ry = 46 * s * self.sqx.x, 56 * s * self.sqy.x
    tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
    # hair mass behind + face
    L.ellipse(hx - rx - 3 * s, hy - ry - 6 * s, hx + rx + 3 * s, hy + ry * 0.62, fill='hair', a=a)
    L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, fill='skin', a=a)
    # R3: ink contour on the silhouette (readable at feed scale)
    L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, outline='ink', width=2.6 * s, a=0.55 * a)
    # stronger side-part swept lock + far-side wisp
    L.poly([(hx - f * rx * 1.0, hy - ry * 0.28), (hx - f * rx * 0.26, hy - ry * 1.08),
            (hx + f * rx * 0.78, hy - ry * 0.92), (hx + f * rx * 0.14, hy - ry * 0.42)], fill='hair', a=a)
    L.poly([(hx + f * rx * 0.2, hy - ry * 1.02), (hx + f * rx * 0.8, hy - ry * 0.70),
            (hx + f * rx * 0.58, hy - ry * 0.92)], fill='hair', a=a)
    # ear
    L.circle(hx - f * rx * 0.94, hy + 3 * s, 8 * s, fill='skin', outline='ink_soft', width=1.6, a=a)
    # jaw hint
    L.arc(hx - rx * 0.55, hy + ry * 0.25, hx + rx * 0.55, hy + ry * 1.02, 25, 155, 'ink_soft',
          width=1.6 * s, a=0.5 * a)
    lx = f * 7 * s
    lookx, looky = self.look_x.x * 4 * s, self.look_y.x * 3 * s
    blink = self.blink_t >= 0
    for side in (-1, 1):
        gx, gy = hx + lx + side * 15 * s + tilt * 10, hy - 5 * s
        if blink:
            L.circle(gx, gy, 10.5 * s, outline='brass', width=3.0 * s, a=a)
            L.line([(gx - 6 * s, gy), (gx + 6 * s, gy)], 'ink', width=2.6 * s, a=a)
        else:
            L.circle(gx, gy, 10.5 * s, outline='brass', width=3.0 * s, a=a)
            L.circle(gx + lookx, gy + looky, 6.4 * s, fill='ivory2', a=a)          # sclera
            L.circle(gx + lookx * 1.25, gy + looky * 1.25, 3.4 * s, fill='ink', a=a)
    L.line([(hx + lx - 2 * s, hy - 5 * s), (hx + lx + 2 * s, hy - 5 * s)], 'brass', width=2.8 * s, a=a)
    L.line([(hx + lx - 24 * s, hy - 5 * s), (hx - f * rx * 0.94, hy - 3 * s)], 'brass', width=2.4 * s, a=a)
    # brows: angle with the expression
    b = 0.0
    if self.expression in ('aha', 'happy'):
        b = -6 * s
    elif self.expression == 'concerned':
        b = 3 * s
    for side in (-1, 1):
        gx = hx + lx + side * 15 * s
        gy = hy - 22 * s + b + (2 * s if self.expression == 'concerned' and side == f else 0)
        r1 = 2 * s if self.expression == 'stern' else 0
        L.line([(gx - 10 * s, gy + r1), (gx + 10 * s, gy - r1)], 'ink_soft', width=5.0 * s, a=a)
    # nose
    L.line([(hx + lx + f * 2 * s, hy + 9 * s), (hx + lx + f * 6 * s, hy + 13 * s)], 'ink_soft',
           width=2.2 * s, a=a)
    # R4/F-H2: viseme mouth — closed / mid / open / wide from the word clock (self._vis)
    vis = clamp01(getattr(self, '_vis', 0.0))
    mw = 17 * s
    my = hy + 20 * s
    if self.expression in ('happy', 'aha') and vis < 0.2:
        mo = (3 + 15 * self.mouth) * s
        L.arc(hx + lx - mw, my - 6 * s - mo, hx + lx + mw, my - 6 * s + mo + 6 * s, 10, 170, 'ink',
              width=3.0 * s, a=a)
    elif self.expression == 'concerned' and vis < 0.2:
        L.arc(hx + lx - mw, my + 4 * s, hx + lx + mw, my + 7 * s, 190, 350, 'ink', width=2.6 * s, a=a)
    elif vis < 0.08:                                                    # closed: thin lips line
        L.line([(hx + lx - mw * 0.85, my + 2 * s), (hx + lx + mw * 0.85, my + 2 * s)],
               'ink', width=3.0 * s, a=a)
    else:                                                               # mid / open / wide
        mh = (3.5 + 12.0 * vis) * s
        wsc = 1.0 + 0.22 * vis
        L.ellipse(hx + lx - mw * wsc / 2, my - mh / 2, hx + lx + mw * wsc / 2, my + mh / 2,
                  fill='ink', a=a)
        if vis > 0.55:                                                  # teeth on open words
            L.line([(hx + lx - mw * 0.55, my - mh * 0.28), (hx + lx + mw * 0.55, my - mh * 0.28)],
                   'ivory3', width=2.0 * s, a=0.9 * a)


from ledger.style import clamp01  # noqa: E402

Archivist._head = _head_final
ArchivistPlus._head = _head_final

# ── R3: silhouette pass matches the v5 head ──────────────────────────────────
def _draw_final(self, L, a: float = 1.0, claim_key: str | None = None):
    if a <= 0.01:
        return
    s, f = self.scale, self.facing
    hx, hy = self.hip()
    cx, cy = self.chest()
    nx, ny = self.neck()
    hdx, hdy = self.head()
    k = s
    L.ellipse(hx - 58 * k * self.sqx.x, self.ground - 9 * k, hx + 58 * k * self.sqx.x, self.ground + 9 * k,
              fill='paper_shadow', a=0.40 * a)
    for chain in (self.tail_l, self.tail_r):
        if len(chain.pts) >= 3:
            L.line(chain.pts, 'rim', width=20 * k + 7 * k, a=0.42 * a)
    L.line([(hx, hy + 6 * k), (cx, cy)], 'rim', width=64 * k * self.sqx.x + 7 * k, a=0.42 * a)
    rx, ry = 46 * k * self.sqx.x, 56 * k * self.sqy.x
    L.ellipse(hdx - rx - 4 * k, hdy - ry - 5 * k, hdx + rx + 4 * k, hdy + ry + 4 * k, fill='rim', a=0.42 * a)
    legs = [(1, a * 0.9), (0, a)]
    for i, al in legs:
        if i == 1:
            self._leg(L, i, al)
    self._arm(L, 1, a * 0.9)
    for chain in (self.tail_l, self.tail_r):
        if len(chain.pts) >= 3:
            L.line(chain.pts, 'navy3', width=20 * k, a=a)
    L.line([(hx, hy + 6 * k), (cx, cy)], 'navy', width=64 * k * self.sqx.x, a=a)
    shx0, shy0 = self.shoulder(0)
    shx1, shy1 = self.shoulder(1)
    mx, my = (shx0 + shx1) / 2, (shy0 + shy1) / 2
    L.poly([(mx + (shx0 - shx1) * 0.22, my - 2), (mx - (shx0 - shx1) * 0.22, my - 2), (cx, cy + 66 * k)],
           fill='ivory', a=a)
    for shx, shy in ((shx0, shy0), (shx1, shy1)):
        L.line([(shx - f * 6 * k, shy + 2 * k), (shx + f * 10 * k, shy - 8 * k)], 'navy2', width=17 * k, a=a)
    L.poly([(shx0, shy0 - 2), (shx0 - f * 10 * k, shy0 + 10 * k), (cx + f * 20 * k, cy + 60 * k),
            (cx + f * 6 * k, cy + 68 * k), (shx0, shy0 + 16 * k)], fill='navy3', a=a)
    L.poly([(shx1, shy1 - 2), (shx1 + f * 10 * k, shy1 + 10 * k), (cx - f * 20 * k, cy + 60 * k),
            (cx - f * 6 * k, cy + 68 * k), (shx1, shy1 + 16 * k)], fill='navy3', a=a)
    for i in range(2):
        L.circle(cx + f * 2 * k, cy + 46 * k + i * 18 * k, 3.0 * k, fill='brass', a=a)
    sway = self.chain_sway.x * 60.0
    p0 = (cx - f * 18 * k, cy + 24 * k)
    p1 = (cx - f * 2 * k + sway * 0.4, cy + 48 * k)
    p2 = (cx + f * 17 * k, cy + 38 * k)
    pts = []
    for i in range(13):
        u = i / 12
        pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                    (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]))
    L.line(pts, 'brass_hi', width=3.2 * k, a=0.95 * a)
    L.circle(p2[0], p2[1], 5 * k, fill='brass_hi', a=a)
    if len(self.tie.pts) >= 4:
        L.line(self.tie.pts, 'brass', width=11 * k, a=a)
        L.circle(self.tie.pts[0][0], self.tie.pts[0][1], 7 * k, fill='brass_deep', a=a)
        ex, ey = self.tie.pts[-1]
        L.poly([(ex - 7 * k, ey - 2 * k), (ex + 7 * k, ey - 2 * k), (ex, ey + 12 * k)], fill='brass', a=a)
    L.line([(nx, ny), (hdx, hdy + 26 * k)], 'skin', width=16 * k, a=a)
    self._head(L, a)
    self._leg(L, 0, a)
    self._arm(L, 0, a)
    if claim_key:
        walking = abs(self.speed) > 6 or self.move_t0 >= 0
        L.canvas.claim(claim_key, (self.x - 84 * k, self.ground - 404 * k, self.x + 84 * k, self.ground + 4 * k),
                       allow_caption=False, allow_edge=walking)


Archivist.draw = _draw_final
ArchivistPlus.draw = _draw_final

# ── F-M2: network ghost previews are circles, like the satellites ─────────────
_orig_ghosts = V2P._ghosts_v2


def _ghosts_final(self, cv, L, t: float):
    if self.plan.get('kind') == 'network':
        for e in self.els[1:]:
            if e['t'] <= t:
                continue
            x0, y0, x1, y1 = e['rect']
            a = 0.34 + 0.05 * math.sin(t * 2.0 + x0)
            for j in range(14):
                a0 = j * (360 / 14)
                L.arc(x0, y0, x1, y1, a0, a0 + 8, 'brass', width=3, a=a)
        return
    _orig_ghosts(self, cv, L, t)


V2P._ghosts_v2 = _ghosts_final

print('ledger_final.rig applied')
