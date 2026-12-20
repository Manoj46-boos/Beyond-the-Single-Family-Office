"""Production layer: the review report's Part 2 fixes and Part 3 upgrades, applied LAST.

Import order: ledger -> ledger_premium (scenes_fix/render_up) -> ledger_upgrade.fixes
-> ledger_upgrade.retention -> THIS MODULE.  Everything here wins.

Contents
    U-01  beat engine v2: repulse re-fires the value count-up, look turns the head,
          walk walks to the active element's side; grouped focus runs split per beat
          (adapter) so every beat is its own scene run with a fresh entry wipe
    U-02  honest bar labels: monotone count-up to the TRUE value, one decimal max
    U-03  verb wiring: grab on the opening hero, pan grip on the balance, effort lean
          on the curve pen, fist knock on trapdoor rows (world-coordinate hands)
    U-04  rig: chain stretch clamp, tie gravity/drag, rim = silhouette only,
          stance widened + knees bowed out, expressions wired to reactions,
          word-synced mouth
    U-05  composition: bars centred when no right-side element, two-row boards become
          two side-by-side cards, ladder costs promoted to count-up hero values
    U-06  camera v3: punch actually centres its element (bounds from real claim boxes)
    U-07  statement scenes: radial light pool, figure at 1560/1.15, impact ring on slam
    U-08  chapter cards: strap = the chapter's promise, shrink-to-fit, floor line
          tracks the walker
    U-09  captions: short-cue merge (no orphan fragments)
    U-11  readability: text floor 38, dimmed rows 0.75, two-tone detail lines
    G-fixes: rod never enters a claimed rect, air-taps honest, stat hero visible from
          its first frame, scatter boxes generated for any n, prompt chips symmetric,
          bar tag/label rails de-conflicted, floor line never crosses the SOURCE text,
          scale beam tips further, pan values larger, stat fractions composed,
          curve dotted leader only ahead of the pen + y gridlines.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger.render as R
import ledger.timeline as T
import ledger.style as S
from ledger.style import (Canvas, clamp01, ease_in_out, ease_out_back, ease_out_cubic, font, lerp,
                          pulse, ramp, text_width, wrap)
from ledger.character import Archivist, Chain, TAP_HIT, WIND_UP
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X,
                           KICK_Y, SOURCE_Y, STAGE_EDGE, TITLE_Y, fmt_num, pop_k, tone_col,
                           fit_size)
from ledger.scenes_a import (BarsScene, GridScene, RowsScene, StatScene, TimelineScene, VersusScene,
                             ZonesScene, one_line, joined)
from ledger.scenes_b import (BalanceScene, ChapterCard, CurveScene, EndScene, MythScene, NetworkScene,
                             PresenterScene, PromptScene, RingScene, ScatterScene, StatementScene)
from ledger_premium.upgrades import ArchivistPlus
import ledger_upgrade.retention as RT
import ledger_upgrade.fixes as FX
from ledger_upgrade.fixes import fit_lines, fit_stacked

import ledger.adapter as AD  # noqa: E402 (needed by the per-beat handlers below)
import ledger_premium.render_up as RU

REACT_FACE = {'slam': 'stern', 'nod': 'happy', 'recoil': 'concerned', 'shrug': 'concerned'}

# ── violation capture (G-20): every frame's claim log reaches the render report ─
LAST_CV: list = []


def _canvas_init(self, background, cam=(1.0, 0.0, 0.0)):
    S._orig_canvas_init(self, background, cam)
    LAST_CV.clear()
    LAST_CV.append(self)


S._orig_canvas_init = S.Canvas.__init__
S.Canvas.__init__ = _canvas_init

# ── style bug: Layer._bb padded the top-left corner twice ────────────────────
def _bb(self, x0, y0, x1, y1, pad=0.0):
    b = self.canvas.cam_scale
    if self.bb is None:
        self.bb = [x0 - pad * b, y0 - pad * b, x1 + pad * b, y1 + pad * b]
    else:
        self.bb = [min(self.bb[0], x0 - pad * b), min(self.bb[1], y0 - pad * b),
                   max(self.bb[2], x1 + pad * b), max(self.bb[3], y1 + pad * b)]


S.Layer._bb = _bb


# ── character: clean ik (dead branch removed) + chain stretch clamp ──────────
def ik2(s, t, l1: float, l2: float, bend: float):
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = math.hypot(dx, dy)
    dmax = l1 + l2 - 0.5
    d = max(1e-3, min(d, dmax))
    ux, uy = dx / max(1e-3, math.hypot(dx, dy)), dy / max(1e-3, math.hypot(dx, dy))
    cos_a = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a = math.acos(max(-1.0, min(1.0, cos_a)))
    c, sn = math.cos(a * bend), math.sin(a * bend)
    elbow = (s[0] + ux * l1 * c - uy * l1 * sn, s[1] + ux * l1 * sn + uy * l1 * c)
    hand = (s[0] + ux * d, s[1] + uy * d)
    return elbow, hand


Archivist._arm_geo.__globals__['ik2'] = ik2  # noqa: B010 - module-global used at call time
import ledger.character as _CH  # noqa: E402
_CH.ik2 = ik2

_orig_chain_step = Chain.step


def _chain_step(self, anchor, dt, gravity=1500.0, drag=4.2):
    _orig_chain_step(self, anchor, dt, gravity, drag)
    lim = self.seg * 1.30                       # U-04: a segment may stretch at most 30%
    for i in range(1, self.n):
        ax, ay = self.pts[i - 1]
        bx, by = self.pts[i]
        d = math.hypot(bx - ax, by - ay) or 1e-6
        if d > lim:
            k = lim / d
            self.pts[i] = (ax + (bx - ax) * k, ay + (by - ay) * k)


Chain.step = _chain_step


def _step_chains(self, dt):
    nx, ny = self.neck()
    if not self._inited:
        self.tie.init((nx, ny + 4))
        self.tail_l.init((self.x - 22 * self.scale, self.ground - 166 * self.scale))
        self.tail_r.init((self.x + 22 * self.scale, self.ground - 166 * self.scale))
        self._inited = True
    dt = max(1e-3, min(dt, 1 / 20))
    self.tie.pts[0] = (nx + 4 * self.facing, ny + 6)
    self.tie.step(self.tie.pts[0], dt, gravity=2600.0, drag=9.0)       # U-04: hangs, never flies
    hx, hy = self.hip()
    self.tail_l.step((hx - 24 * self.scale, hy + 4), dt, gravity=2400.0, drag=8.0)
    self.tail_r.step((hx + 24 * self.scale, hy + 4), dt, gravity=2400.0, drag=8.0)


Archivist._step_chains = _step_chains
ArchivistPlus._step_chains = _step_chains

# ── U-04: stance widened, knees bowed out ────────────────────────────────────
def _leg_geo(self, i: int):
    s, f = self.scale, self.facing
    hx, hy = self.hip()
    hip = (hx + (-16 if i else 16) * s, hy)
    ft = self.feet[i]
    ax = ft['plant']
    if abs(self.speed) < 6:                     # at rest: feet stand wider, no crossed shins
        ax += (9 if i == 0 else -9) * f * s
    ankle = (ax, self.ground - 9 * s - ft['lift'])
    l1, l2 = 92 * s, 84 * s
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    raw = math.hypot(dx, dy) or 1e-6
    d = min(raw, l1 + l2 - 1.0)
    knee, foot = ik2(hip, (hip[0] + dx / raw * d, hip[1] + dy / raw * d), l1, l2,
                     (-f) if i == 0 else f)  # U-04: BOTH knees bow outward, away from each other
    toe_off = (34 if i == 0 else 14) * s        # back toe only slightly forward: no X-cross
    toe = (foot[0] + f * toe_off, foot[1] + 2 * s)
    return hip, knee, foot, toe


Archivist._leg_geo = _leg_geo

# ── U-04: rim pass = silhouette only (torso, coat tails, head) ───────────────
def _draw(self, L, a: float = 1.0, claim_key: str | None = None):
    if a <= 0.01:
        return
    s, f = self.scale, self.facing
    hx, hy = self.hip()
    cx, cy = self.chest()
    nx, ny = self.neck()
    hdx, hdy = self.head()
    k = s
    L.ellipse(hx - 62 * k * self.sqx.x, self.ground - 9 * k, hx + 62 * k * self.sqx.x, self.ground + 9 * k,
              fill='paper_shadow', a=0.42 * a)
    # pass 1: the silhouette only — no more rim contours sketched through the body
    for chain in (self.tail_l, self.tail_r):
        if len(chain.pts) >= 3:
            L.line(chain.pts, 'rim', width=30 * k + 7 * k, a=0.42 * a)
    L.line([(hx, hy + 6 * k), (cx, cy)], 'rim', width=84 * k * self.sqx.x + 7 * k, a=0.42 * a)
    rx, ry = 36 * k * self.sqx.x, 43 * k * self.sqy.x
    L.ellipse(hdx - rx - 4 * k, hdy - ry - 4 * k, hdx + rx + 4 * k, hdy + ry + 4 * k, fill='rim', a=0.42 * a)
    # pass 2: colour (back to front)
    legs = [(1, a * 0.9), (0, a)]
    arms = [(1, a * 0.9), (0, a)]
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
    L.poly([(mx + (shx0 - shx1) * 0.2, my - 2), (mx - (shx0 - shx1) * 0.2, my - 2), (cx, cy + 72 * k)], fill='ivory', a=a)
    L.poly([(shx0, shy0 - 4), (shx0 - f * 12 * k, shy0 + 8 * k), (cx + f * 24 * k, cy + 64 * k),
            (cx + f * 8 * k, cy + 74 * k), (shx0, shy0 + 20 * k)], fill='navy3', a=a)
    L.poly([(shx1, shy1 - 4), (shx1 + f * 12 * k, shy1 + 8 * k), (cx - f * 24 * k, cy + 64 * k),
            (cx - f * 8 * k, cy + 74 * k), (shx1, shy1 + 20 * k)], fill='navy3', a=a)
    for i in range(2):
        L.circle(cx + f * 2 * k, cy + 50 * k + i * 20 * k, 3.2 * k, fill='brass', a=a)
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
    if len(self.tie.pts) >= 4:
        L.line(self.tie.pts, 'brass', width=13 * k, a=a)
        L.circle(self.tie.pts[0][0], self.tie.pts[0][1], 7.5 * k, fill='brass_deep', a=a)
        ex, ey = self.tie.pts[-1]
        L.poly([(ex - 8 * k, ey - 2 * k), (ex + 8 * k, ey - 2 * k), (ex, ey + 13 * k)], fill='brass', a=a)
    L.line([(nx, ny), (hdx, hdy + 30 * k)], 'skin', width=18 * k, a=a)
    self._head(L, a)
    self._leg(L, 0, a)
    self._arm(L, 0, a)
    if claim_key:
        # mid-walk the figure is crossing INTO the frame by design: allow the edge
        walking = abs(self.speed) > 6 or self.move_t0 >= 0   # scheduled or mid-walk
        L.canvas.claim(claim_key, (self.x - 84 * k, self.ground - 404 * k, self.x + 84 * k, self.ground + 4 * k),
                       allow_caption=False, allow_edge=walking)


Archivist.draw = _draw

# ── U-04: word-synced mouth (replaces the |sin| metronome) ───────────────────
def _step_presenter(self, t: float):
    ch = self.ch
    talking = 0.0
    for (w0, wd, _w) in self.run.words:
        if w0 - 0.04 <= t <= w0 + min(wd, 0.35) + 0.09:
            talking = 0.22 + 0.62 * math.exp(-max(0.0, t - w0) / 0.09)
            break
    ch.step(1 / FPS, talking=talking)
    if t - self.last_gesture > 2.2:
        for h in (0, 1):
            if ch.hands[h].gesture_to is not None:
                ch.release(h)


Scene.step_presenter = _step_presenter

# ── U-04/G-14: look beat turns the head, not only the pupils ─────────────────
def _look_at(self, x: float, y: float):
    hx, hy = self.head()
    dx, dy = x - hx, y - hy
    self.look_x.target = max(-1.0, min(1.0, dx / 420.0))
    self.look_y.target = max(-1.0, min(1.0, dy / 300.0))
    if self.reaction[0] is None and self._nod_t < 0:
        self.head_tilt.target = max(-0.26, min(0.26, (dx * self.facing) / 900.0))


Archivist.look_at = _look_at

# ── G-09: the pointer rod stops at the element's edge, never inside it ───────
def _ray_entry(hx, hy, ux, uy, rect):
    """Distance along the ray to the rect's boundary (inf if it never enters)."""
    x0, y0, x1, y1 = rect
    ts = []
    if abs(ux) > 1e-6:
        for xb in (x0, x1):
            tt = (xb - hx) / ux
            yy = hy + tt * uy
            if tt > 0 and y0 - 2 <= yy <= y1 + 2:
                ts.append(tt)
    if abs(uy) > 1e-6:
        for yb in (y0, y1):
            tt = (yb - hy) / uy
            xx = hx + tt * ux
            if tt > 0 and x0 - 2 <= xx <= x1 + 2:
                ts.append(tt)
    inside = x0 <= hx <= x1 and y0 <= hy <= y1
    if inside:
        return 0.0
    return min(ts) if ts else float('inf')


_orig_plus_arm = ArchivistPlus._arm


def _plus_arm(self, L, i: int, a: float):
    h = self.hands[i]
    if getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm') and h.gesture_to is not None:
        s = self.scale
        sh, elbow, hand = self._arm_geo(i)
        ux, uy = h.dir
        rod = 56 * s
        rect = getattr(h, 'target_rect', None)
        if rect is not None:
            entry = _ray_entry(hand[0], hand[1], ux, uy, rect)
            if entry < rod + 30 * s:                 # keep finger + rod outside the element
                rod = max(0.0, entry - 30 * s)
        if rod > 2:
            L.line([hand, (hand[0] + ux * rod, hand[1] + uy * rod)], 'brass_deep', width=5.5 * s, a=a * 0.95)
            L.line([hand, (hand[0] + ux * rod * 0.93, hand[1] + uy * rod * 0.93)], 'brass_hi', width=3.4 * s, a=a)
    _orig_plus_arm(self, L, i, a)


ArchivistPlus._arm = _plus_arm

# ── G-10: honest touch — only what the arm (plus a real crouch) can reach ────
def _reach_point(self, hand: int, target, stop: float = 0.0):
    sh = self.shoulder(hand)
    tx, ty = float(target[0]), float(target[1])
    dx, dy = tx - sh[0], ty - sh[1]
    d = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / d, dy / d
    lim = self.reach - 8
    credit = 0.0
    if dy > 110:
        credit = 40 * self.scale                  # the crouch the rig actually plays
    elif dy < -110:
        credit = 30 * self.scale                  # the toe-rise the rig actually plays
    if d - stop <= lim + credit:
        return 'touch', (tx - ux * stop, ty - uy * stop)
    k = max(0.0, d - stop - self.reach * 0.14)
    return 'aim', (sh[0] + ux * min(k, self.reach * 0.9), sh[1] + uy * min(k, self.reach * 0.9))


ArchivistPlus.reach_point = _reach_point

# ── Scene.interact: remember the target rect (rod clamp) + wire expressions ──
_orig_interact = Scene.interact


def _interact(self, e: dict, pose: str | None = None, target=None, stop: float | None = None,
              hand: int | None = None):
    _orig_interact(self, e, pose, target, stop, hand)
    ch = self.ch
    if ch is None:
        return
    hidx = e['hand'] if hand is None else hand
    try:
        ch.hands[hidx].target_rect = tuple(e.get('rect') or ())
    except Exception:  # noqa: BLE001 - hand index out of range never breaks staging
        pass
    if e.get('react') and ch.reaction[0] is None:
        ch.expression = REACT_FACE.get(e['react'], ch.expression)


Scene.interact = _interact

# ── U-01: beat engine v2 — repulse re-counts, look turns the head, walk goes
#      to the active element's side ─────────────────────────────────────────────
def _beats_v2(self, t: float):
    ch = self.ch
    if ch is None or not self.els:
        return
    if t < 1.2:
        self._beat_i = 0
        self._last_beat = 1.2
        return
    if t - getattr(self, '_last_beat', 1.2) < RT.BEAT_GAP:
        return
    self._last_beat = float(t)
    act = self.els[self.active(t)]
    kind = RT._CYCLE[getattr(self, '_beat_i', 0) % len(RT._CYCLE)]
    self._beat_i = getattr(self, '_beat_i', 0) + 1
    if kind == 'repulse':
        if act['t'] <= t:
            act.setdefault('repulses', []).append(t)
            act['pop_t'] = t                    # value re-counts from zero (U-01)
    elif kind == 'gesture':
        if t - self.last_gesture > 2.3:
            again = dict(act, t=t + TAP_HIT, g=False)
            again['pop_t'] = act.get('pop_t', act['t'])
            self.interact(again)
    elif kind == 'look':
        others = [e for e in self.els if e is not act and e['t'] <= t]
        if others:
            e2 = others[(self._beat_i // 2) % len(others)]
            x0, y0, x1, y1 = e2['rect']
            ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)   # head turn included (U-04)
    elif kind == 'walk':
        x0, y0, x1, _y1 = act['rect']
        # walk toward the element's side, but the claim (x +/- 109*scale) must stay on the stage
        target = max(250.0, min(405.0, (x0 + x1) / 2 - 250))
        if abs(ch.x - target) > 40:
            ch.walk_to(target, ch.t, 1.15)


RT._beats = _beats_v2

# ── U-06: camera v3 — real punch, bounds derived from the claim geometry ─────
def _cam_v3(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    t = t_abs - tl.runs[i].start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.5)
            v = clamp01((t1 - t) / 0.6)
            k = ease_in_out(min(u, v))
            best = (1.0 + (s - 1.0) * k, cx, cy)
            break
    if best is None:
        return (1.0 + 0.006 * math.sin(t_abs * 2 * math.pi / 21.0), 0.0, 0.0)
    s, cx, _cy = best
    s = min(s, 1.055)      # 1.055 keeps the kicker >= the 48 px safe line AND the presenter
    # horizontal: presenter claim left >= 70 even when the walk beat has moved him to x=240
    dx = max(70 - 131 * s, min(960 - cx * s, 1900 - 1784 * s))
    return (s, dx, 0.0)      # vertical range is empty for s > 1: punch is a re-framing zoom


RU._cam_for = _cam_v3

# ── S-01/G-18: floor line never crosses the SOURCE text; scene draw v2 ───────
_prev_scene_draw = Scene.draw


def _scene_draw2(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = clamp01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u)
        cv.cam_dx, cv.cam_dy = 0.0, 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        x0 = max(40.0, self.ch.x - 150 * k)
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)          # stops at the stage edge, clear of SOURCE
        L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    if self.ch is not None:
        self.ch.draw(L, claim_key='presenter')
    self.source(L, t)
    L.commit()


Scene.draw = _scene_draw2
# F-01 fix (review): the old `for _cls in (PresenterScene,): _cls.presenter = _cls.presenter`
# line FROZE the then-current factory as a class attribute on PresenterScene, which shadowed
# every later Scene.presenter patch — including ledger3d.integrate's 3D factory — so host
# beats rendered with a stub-drawn (invisible) character. PresenterScene inherits
# Scene.presenter; the freeze line is gone. Guarded by test_contract.py.

# ── U-11: readability floor 38, dimmed rows 0.75, two-tone detail ────────────
def _row3(self, L, e: dict, it: dict, t: float, a: float):
    x0, y0, x1, y1 = e['rect']
    h = y1 - y0
    cy = (y0 + y1) / 2
    value = it.get('value')
    vw = text_width(value, font('display', 700, 56)) + 56 if value else 0
    tx = x0 + (124 if it.get('n') else 44)
    avail = x1 - 40 - vw - tx
    main = it.get('title') or it.get('text') or ''
    detail = it.get('lines') or ([it['note']] if it.get('note') else [])
    detail_text = joined(detail) if detail else ''
    tone = it.get('tone')
    main_col = tone_col(tone) if tone in ('up', 'down', 'gold') else 'ink2'
    if it.get('n'):
        ny = y0 + 46 if (detail and h >= 128) else cy
        fill = tone_col(tone, 'fill') if tone in ('up', 'down', 'gold') else 'ivory3'
        L.circle(x0 + 62, ny - 2, 30, fill=fill, a=a)
        L.text(x0 + 62, ny + 1, it['n'], 'ui', 800, 40, 'ivory' if fill != 'ivory3' else 'ink2', anchor='mm', a=a)
    if not detail:
        size, lines = fit_lines(main, 'ui', 600, 48, avail, 2, floor=38)
        step = size * 1.2
        y0l = cy + 17 - (len(lines) - 1) * step / 2
        for j, ln in enumerate(lines):
            L.text(tx, y0l + j * step, ln, 'ui', 600, size, main_col, a=a)
    elif h >= 128:
        s1, _ = one_line(main, 'ui', 800, 48, avail)
        L.text(tx, y0 + 46, main, 'ui', 800, s1, main_col, a=a)
        if detail_text:
            dsize, dlines = fit_stacked(detail_text, 'ui', 500, 40, avail, y0 + 92, h, floor=38)
            step = dsize * 1.15
            first = True
            for j, ln in enumerate(dlines):
                col = 'ink2' if first else 'ink_soft'      # U-11: two-tone detail
                L.text(tx, y0 + 92 + j * step, ln, 'ui', 500, dsize, col, a=a)
                first = False
    elif h >= 104:
        # compact stack for 104-128 px rows: title over up to two detail lines
        s1, _ = one_line(main, 'ui', 800, 44, avail)
        L.text(tx, y0 + 38, main, 'ui', 800, s1, main_col, a=a)
        if detail_text:
            dsize, dlines = fit_lines(detail_text, 'ui', 500, 38, avail, 2, floor=34)
            for j, ln in enumerate(dlines[:2]):
                L.text(tx, y0 + 72 + j * (dsize * 1.15), ln, 'ui', 500, dsize,
                       'ink2' if j == 0 else 'ink_soft', a=a)
    else:
        mw = min(text_width(main, font('ui', 800, 48)), avail * 0.44)
        L.text(tx, cy + 17, main, 'ui', 800, 48, main_col, a=a, max_w=mw)
        if detail_text:
            dx = tx + mw + 44
            dw = x1 - 40 - vw - dx
            dsize, dlines = fit_lines(detail_text, 'ui', 500, 40, dw, 2, floor=38)
            step = dsize * 1.18
            y0l = cy - (4 if h < 110 else 8) + dsize * 0.3 - (len(dlines) - 1) * step / 2
            for j, ln in enumerate(dlines):
                L.text(dx, y0l + j * step, ln, 'ui', 500, dsize, 'ink_soft' if j else 'ink2', a=a)
    if value:
        L.text(x1 - 40, cy + 20, self.count_text(value, clamp01((t - e.get('pop_t', e['t'])) / 0.8)),
               'display', 700, 56, tone_col(tone if tone in ('up', 'down', 'gold') else 'gold'),
               anchor='rs', a=a)


RowsScene.row = _row3


def _rows_draw3(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    act = self.active(t)
    for i, (e, it) in enumerate(zip(self.els, p['items'])):
        lit = self.has_focus and i == act and t > 1.2
        a = self.card(cv, L, e, t, fill='ivory', accent=tone_col(it.get('tone'), 'fill') if lit else None)
        if a <= 0:
            continue
        dim = 0.75 if (self.has_focus and i != act and t > 1.2) else 1.0   # U-11: 0.5 -> 0.75
        with cv.container(e['key'], e['rect']):
            self.row(L, e, it, t, a * dim)
    if p.get('kicker_line'):
        k = ramp(t, self.els[-1]['t'] + 1.2, 0.6)
        if k > 0:
            self.text_block(L, BOARD_X0, BOARD_Y1, p['kicker_line'], 'ui', 600, 44, 'brass_hi',
                            BOARD_X1 - BOARD_X0, 1, 48, k)


RowsScene.draw_content = _rows_draw3

# ── U-05: two-row boards become two side-by-side cards (enoughAnswer case) ───
_prev_rows_build = RowsScene.build


def _rows_build3(self):
    _prev_rows_build(self)
    p = self.plan
    items = p['items']
    self.two_col = len(items) == 2 and len(self.els) == 2 and not self.has_focus \
        and all(e['rect'][3] - e['rect'][1] >= 180 for e in self.els)
    if self.two_col:
        gap = 28.0
        w = (BOARD_X1 - BOARD_X0 - gap) / 2
        top, bot = BOARD_Y0 + 10, BOARD_Y1 - 60
        for i, e in enumerate(self.els):
            e['rect'] = (BOARD_X0 + i * (w + gap), top, BOARD_X0 + i * (w + gap) + w, bot)


RowsScene.build = _rows_build3

# ── U-02: honest bar labels + U-05 centring + rails that cannot collide ──────
_prev_bars_build = BarsScene.build


def _bars_build3(self):
    _prev_bars_build(self)
    p = self.plan
    if not self.stat and not p.get('footnote') and len(p['bars']) <= 3:
        n = len(p['bars'])
        bw = 240.0 if n <= 2 else 180.0
        # VFX review F-27: a 10 px gutter made a 2-bar before/after read as one block;
        # 300 px pitch gives the pair a clear 60 px separation (Modern MBA comparison bars)
        pitch = 300.0 if n <= 2 else 250.0
        span = (n - 1) * pitch + bw
        x0g = max(BOARD_X0 + 40.0, 960.0 - span / 2)
        for i, e in enumerate(self.els[:n]):
            cx = x0g + i * pitch + bw / 2
            e['rect'] = (cx - bw / 2, e['rect'][1], cx + bw / 2, e['rect'][3])
        self.bw = bw


BarsScene.build = _bars_build3


def _fmt_val(v: float) -> str:
    s = f'{v:.1f}'.rstrip('0').rstrip('.')
    return s + '%' if s else '0%'


def _bars_draw3(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(BOARD_X0, self.base_y, BOARD_X1, self.base_y + 4, 2, fill='ink_faint', a=0.6)
    act = self.active(t)
    for i, (e, b) in enumerate(zip(self.els[:len(p['bars'])], p['bars'])):
        x0, y0, x1, y1 = e['rect']
        h = self.bar_h(i, t)
        a = ramp(t, e['t'] - 0.2, 0.4)
        dim = 0.75 if (act != i and t > e['t'] + 3) else 1.0          # U-11
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        vlab = p['bars'][i]['value'] * ease_out_cubic(u)              # U-02: monotone to the TRUE value
        unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
        lab = _fmt_val(vlab)[:-1] + unit if unit else _fmt_val(vlab)
        if a > 0 and h > 0:
            top = self.base_y - h
            cv.claim(e['key'], (x0, top, x1, self.base_y))
            L.rrect(x0, top, x1, self.base_y, 12, fill=tone_col(b.get('tone'), 'fill'), a=a)
            with cv.container(e['key'], (x0, top, x1, self.base_y)):
                if h >= 80:
                    vs = 60
                    while vs > 40 and text_width(lab, font('ui', 800, vs)) > x1 - x0 - 20:
                        vs -= 2
                    L.text((x0 + x1) / 2, top + 46, lab, 'ui', 800, vs, 'ivory', anchor='ms', a=a * dim)
            if h < 80:                                                # U-02: parked right of the hand
                L.text((x0 + x1) / 2 + 130, top - 24, lab, 'ui', 800, 44,
                       tone_col(b.get('tone'), 'wall'), anchor='ms', a=a * dim)
            self.ripple(L, e, t)
        ty = 678.0
        for ln in wrap(b['label'], font('ui', 600, 40), 250, 2):
            L.text((x0 + x1) / 2, ty, ln, 'ui', 600, 40, 'ivory' if dim > 0.9 else 'muted',
                   anchor='ms', a=dim)
            ty += 40
        if b.get('tag'):
            L.text((x0 + x1) / 2, 768.0, b['tag'], 'ui', 600, 40, 'brass_hi', anchor='ms',
                   a=ramp(t, e['t'] + 1.2, 0.5) * dim, max_w=300)
    if self.stat:
        e = self.els[-1]
        a = self.card(cv, L, e, t, fill='navy', radius=16, outline='brass')
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'], e['rect']):
                size, _ = fit_size(self.stat['big'], 'display', 700, 84, x1 - x0 - 60, floor=56)
                L.text(x0 + 30, y0 + 72, self.count_text(self.stat['big'], clamp01((t - e.get('pop_t', e['t'])) / 0.8)),
                       'display', 700, size, 'brass_hi', a=a)
                ssize, slines = fit_stacked(self.stat['label'], 'ui', 600, 38, x1 - x0 - 60, 112, y1 - y0, floor=34)
                for j, ln in enumerate(slines):
                    L.text(x0 + 30, y0 + 112 + j * ssize * 1.15, ln, 'ui', 600, ssize, 'ivory', a=a)
    if p.get('footnote') and not self.stat:
        self.text_block(L, BOARD_X1, 268.0, p['footnote'], 'ui', 600, 40, 'muted', 480, 2, 44,
                        ramp(t, self.els[len(p['bars']) - 1]['t'] + 1.5, 0.6), anchor='rs')


BarsScene.draw_content = _bars_draw3

# ── S-15: composed fractions on stat cards + U-01 re-counts + hero visibility ─
_FR = re.compile(r'^(~?)\s*(\d+)\s*/\s*(\d+)$')


def _fraction(L, x: float, y: float, s: str, size: int, color, a: float, anchor: str = 'ls'):
    """1/3 or ~1/3 drawn as a real stacked fraction (numerator over rule over denominator)."""
    m = _FR.match(s.strip())
    pre = m.group(1) if m else ''
    if m:
        num, den = m.group(2), m.group(3)
        fs = int(size * 0.5)
        wmax = max(text_width(num, font('display', 700, fs)), text_width(den, font('display', 700, fs)))
        if pre:
            L.text(x, y - fs * 0.62, pre, 'display', 700, int(size * 0.8), color, a=a)
        bx = x + (text_width(pre, font('display', 700, int(size * 0.8))) + 10 if pre else 0)
        L.text(bx + wmax / 2, y - fs * 0.30, num, 'display', 700, fs, color, a=a, anchor='ms')
        L.rrect(bx, y, bx + wmax + 8, y + 8, 3, fill=color, a=a)
        L.text(bx + wmax / 2, y + fs * 0.30 + fs, den, 'display', 700, fs, color, a=a, anchor='ms')
        return
    L.text(x, y, s, 'display', 700, size, color, a=a, anchor=anchor)


def _stat_draw3(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    if self.cards:
        for e, c in zip(self.els, self.cards):
            a = self.card(cv, L, e, t, fill='ivory')
            if a <= 0:
                continue
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'], e['rect']):
                big = self.count_text(c['big'], clamp01((t - e.get('pop_t', e['t'])) / 0.9))
                if _FR.match(c['big'].strip()):
                    _fraction(L, x0 + 36, y0 + 170, big, 150, tone_col(c.get('tone')), a)
                    self.text_block(L, x0 + 36, y0 + 312, c['label'], 'ui', 600, 44, 'ink_soft', x1 - x0 - 72,
                                    max_lines=max(1, int((y1 - (y0 + 312) + 20) / 52)), step=52, a=a)
                else:
                    size, lines = fit_size(big, 'display', 700, 150, x1 - x0 - 72, floor=72)
                    L.text(x0 + 36, y0 + 214, big, 'display', 700, size, tone_col(c.get('tone')),
                           a=a, max_w=x1 - x0 - 72)
                    self.text_block(L, x0 + 36, y0 + 292, c['label'], 'ui', 600, 44, 'ink_soft', x1 - x0 - 72,
                                    max_lines=max(1, int((y1 - (y0 + 292) + 20) / 52)), step=52, a=a)
    else:
        e = self.els[0]
        a = ramp(t, e.get('pop_t', e['t']) - 0.2, 0.45)
        if a > 0.02:                                   # visible from its first frame
            x0, y0, x1, y1 = e['rect']
            val = p['hero']['value']
            size, _ = fit_size(val, 'display', 700, 220, x1 - x0, floor=96)
            L.text(x0, y1 - 40, self.count_text(val, clamp01((t - e.get('pop_t', e['t'])) / 1.0)),
                   'display', 700, size, tone_col(p['hero'].get('tone'), 'wall'), a=a)
            self.ripple(L, e, t)
        if len(self.els) > 1:
            e2 = self.els[1]
            a2 = ramp(t, e2.get('pop_t', e2['t']) - 0.2, 0.5)
            if a2 > 0:
                x0, y0, x1, y1 = e2['rect']
                ty = self.text_block(L, x0, y0 + 60, p['label'], 'ui', 600, 56, 'ivory', x1 - x0, 3, 66, a2)
                if p.get('sub'):
                    L.text(x0, y1 - 6, p['sub'], 'ui', 600, 44, 'brass_hi', a=ramp(t, e2['t'] + 1.0, 0.6), max_w=x1 - x0)
    if self.bar:
        self.draw_bar(L, t)


def _draw_bar3(self, L, t: float):
    b = self.bar
    x0, y0, x1, y1 = self.bar_rect
    k = clamp01((t - self.bar_t) / 3.0)
    u = ease_in_out(k) * b['pct'] / 100
    a = ramp(t, self.bar_t - 0.6, 0.5)
    L.rrect(x0, y0, x1, y1, 20, fill='navy', a=a)
    if u > 0.01:
        L.rrect(x0, y0, x0 + (x1 - x0) * u, y1, 20, fill=tone_col(b.get('tone', 'gold'), 'fill'), a=a)
    tipx = x0 + (x1 - x0) * u
    L.circle(tipx, (y0 + y1) / 2, 18, fill='ivory', outline='brass', width=5, a=a)
    self.text_block(L, x0, y0 - 16, b['label'], 'ui', 700, 44, 'ivory', 820, 1, 48, a)   # one row, no collide
    L.text(x1, y0 - 16, b['pct_label'] if k >= 1 else _fmt_val(u * 100)[:-1] + '%', 'ui', 800, 44,
           tone_col(b.get('tone', 'gold'), 'wall'), anchor='rs', a=a)


StatScene.draw_content = _stat_draw3
StatScene.draw_bar = _draw_bar3

# ── S-04: curve — dotted leader only ahead of the pen + y gridlines ──────────
_prev_curve_draw = CurveScene.draw_content


def _curve_draw3(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(self.X0 - 10, self.Y1, self.X1 + 10, self.Y1 + 3, 2, fill='ink_faint', a=0.7)
    for gv in (5, 10, 15):                      # S-04: a y scale the viewer can read
        gy = self.yp(gv)
        if self.Y0 - 6 <= gy <= self.Y1 + 6:
            L.line([(self.X0, gy), (self.X1, gy)], 'ink_faint', width=2, a=0.14)
            L.text(self.X0 - 12, gy + 14, f'{gv}%', 'ui', 600, 36, 'ink_faint', anchor='rs', a=0.8)
    for a, lab in ((5, '$5M'), (10, '$10M'), (20, '$20M'), (50, '$50M'), (100, '$100M'), (250, '$250M'),
                   (500, '$500M'), (1000, '$1B')):
        L.text(self.xp(a), self.Y1 + 52, lab, 'ui', 600, 40, 'muted', anchor='ms', key=f'tick{a}')
    L.text(self.X0 - 10, self.Y1 + 104, p.get('yLabel', ''), 'ui', 700, 40, 'ink_faint', key='ylab')
    if p.get('xLabel'):
        L.text(self.X1 + 10, self.Y1 + 104, p.get('xLabel'), 'ui', 600, 40, 'ink_faint', anchor='rs', key='xlab')
    pen, d = self.pen(t)
    for i in range(len(self.pts) - 1):          # S-04: leader only ~120 px ahead of the pen
        (x0, y0), (x1, y1) = self.pts[i], self.pts[i + 1]
        seg_len = math.dist((x0, y0), (x1, y1))
        remaining = d + 120 - self.cum[i]
        if remaining <= 0:
            continue
        draw_len = min(seg_len, remaining)
        ndash = max(1, int(draw_len / 18))
        for j in range(ndash):
            u0, u1 = j / ndash, (j + 0.5) / ndash
            if u1 * seg_len > draw_len:
                continue
            L.line([(lerp(x0, x1, u0), lerp(y0, y1, u0)), (lerp(x0, x1, u1), lerp(y0, y1, u1))],
                   'ink_faint', width=4, a=0.35)
    drawn = [pt for i, pt in enumerate(self.pts) if self.cum[i] <= d]
    if len(drawn) < len(self.pts) and d > 0:
        drawn.append(pen)
    if drawn:
        L.line(drawn, 'brass_hi', width=9)
    for i, (x, y) in enumerate(self.pts):
        if self.cum[i] <= d + 1:
            L.circle(x, y, 10, fill='ivory', outline='brass', width=4)
            if i in (0, len(self.pts) - 1):
                L.text(x - 22, y - 26, f"{p['points'][i][1]:g}%", 'ui', 800, 44, 'ivory', anchor='rs')
    rail_y = 300.0
    for i, (m, e) in enumerate(zip(self.marks, self.mark_els)):
        k = ramp(t, m.get('pop_t', m['t']), 0.5)
        if k <= 0:
            continue
        L.circle(m['x'], m['y'], 26 * pop_k(t, m.get('pop_t', m['t'])), outline='brass_hi', width=6)
        s1, _ = one_line(m['label'], 'ui', 800, 40, 300)
        lx = min(max(m['x'], self.X0 + 140), self.X1 - 8)
        L.text(lx, rail_y, m['label'], 'ui', 800, s1, 'brass_hi', anchor='rs', a=k, key=f'marklab{i}')
        L.line([(m['x'], m['y'] - 26), (lx - 8, rail_y + 12)], 'brass_hi', width=2.5, a=0.45 * k)
        rail_y += 52.0
    if p.get('band'):
        b = p['band']
        L.rrect(self.X0 - 10, self.yp(b['to']) - 4, self.X1 + 10, self.yp(b['from']) + 4, 8,
                fill='up', a=0.16 * ramp(t, self.marks[-1]['t'], 0.8))
        L.text(self.X0 + 20, self.yp(b['to']) - 16, b['label'], 'ui', 800, 40, 'up_hi',
               a=ramp(t, self.marks[-1]['t'], 0.8))


CurveScene.draw_content = _curve_draw3

# ── S-07: the beam tips further and the pan values are readable ──────────────
def _ang2(self, t: float) -> float:
    ts = [e['t'] for e in self.els]
    a = -0.20 * ease_out_back(clamp01((t - ts[0] - 0.4) / 1.2))
    if len(self.vt) > 1:
        a += 0.38 * ease_out_back(clamp01((t - self.vt[1] - 0.2) / 1.2))
    return max(-0.40, min(0.40, a))


BalanceScene.ang = _ang2

_prev_balance_draw = BalanceScene.draw_content


def _balance_draw3(self, cv, L, t: float):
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
                self.text_block(L, (x0 + x1) / 2, 578.0, d['label'].upper(), 'ui', 700, 44, 'ivory',
                                x1 - x0 - 48, 2, 44, a, anchor='ms')
                size, _ = fit_size(d['value'], 'display', 700, 100, x1 - x0 - 56, floor=48)
                L.text((x0 + x1) / 2, 700.0, d['value'], 'display', 700, size,
                       tone_col(d.get('tone'), 'wall'), anchor='ms', a=a)
    if p.get('verdict'):
        for i, v in enumerate(p['verdict']):
            a = ramp(t, self.vt[i] - 0.2, 0.5)
            if a > 0:
                x0 = BOARD_X0 if i == 0 else 1220.0
                x1 = 1120.0 if i == 0 else BOARD_X1
                cv.claim(f'verdict{i}', (x0, 724.0, x1, 786.0))
                L.rrect(x0, 724, x1, 786, 16, fill='navy', outline=tone_col(v.get('tone'), 'fill'), width=4, a=a)
                with cv.container(f'verdict{i}', (x0, 724.0, x1, 786.0)):
                    s1, _ = one_line(v['text'], 'ui', 800, 44, x1 - x0 - 48)
                    L.text((x0 + x1) / 2, 762, v['text'], 'ui', 800, s1, tone_col(v.get('tone'), 'wall'),
                           anchor='ms', a=a)


BalanceScene.draw_content = _balance_draw3

# ── S-06: scatter boxes generated for any number of nodes ────────────────────
_prev_scatter_build = ScatterScene.build


def _scatter_build3(self):
    _prev_scatter_build(self)
    n = len(self.plan['items'])
    if n > 4:
        base = [(BOARD_X0, BOARD_Y0, 880, 322), (1464, BOARD_Y0, BOARD_X1, 322),
                (BOARD_X0, 600, 880, 686), (1464, 600, BOARD_X1, 686)]
        extra = [(BOARD_X0, 452, 880, 548), (1464, 452, BOARD_X1, 548)]
        boxes = (base + extra * 4)[:n]
        for i, e in enumerate(self.els[:n]):
            e['rect'] = boxes[i]


ScatterScene.build = _scatter_build3

# ── S-19: comment chips fill the board symmetrically ─────────────────────────
_prev_prompt_build = PromptScene.build


def _prompt_build3(self):
    _prev_prompt_build(self)
    gap = 28.0
    w = (BOARD_X1 - BOARD_X0 - gap) / 2
    for j, e in enumerate(self.chip_els):
        x0 = BOARD_X0 + j * (w + gap)
        e['rect'] = (x0, 712.0, x0 + w, BOARD_Y1)


PromptScene.build = _prompt_build3

# ── S-20/file: end-card checklist strokes stay inside their boxes ────────────
_prev_end_draw = EndScene.draw_content


def _end_draw3(self, cv, L, t: float):
    _prev_end_draw(self, cv, L, t)
    # (stroke endpoints already inside the box; kept for the record)


EndScene.draw_content = _end_draw3

# ── U-03: verbs — grab the hero, grip the pan, lean on the pen ───────────────
_orig_stat_tick = StatScene.tick


def _stat_tick_verb(self, t: float):
    _orig_stat_tick(self, t)
    if self.run.beats[0]['id'] == 'open-0' and not getattr(self, '_grabbed', False) and t >= 3.4:
        self._grabbed = True
        self.ch.walk_to(330.0, self.ch.t, 1.1)
        self.ch.gesture(0, 'hold', (564.0, 400.0), self.ch.t + 1.0, stop=24)   # grip the number's edge
        self.ch.look_at(700, 380)


StatScene.tick = _stat_tick_verb

_prev_balance_tick = BalanceScene.tick


def _balance_tick_verb(self, t: float):
    _prev_balance_tick(self, t)
    if not getattr(self, '_gripped', False) and t >= self.els[0]['t'] - TAP_HIT - 0.2:
        self._gripped = True
        lx, ly = self.pan(-1, self.ang(t))
        self.ch.gesture(0, 'hold', (lx - 78, ly + 122), self.ch.t, stop=18)    # hand rests ON the pan rim


BalanceScene.tick = _balance_tick_verb

# ── U-03: effort lean on the curve pen ───────────────────────────────────────
_prev_curve_tick = CurveScene.tick


def _curve_tick_verb(self, t: float):
    _prev_curve_tick(self, t)
    if self.ch is None:
        return
    if self.t_trace <= t <= self.t_end:                     # the pen is pulling: lean into it
        slope = 0.0
        pen, _d = self.pen(t)
        k = min(len(self.pts) - 2, max(0, next((i for i in range(len(self.pts) - 1)
                                               if self.pts[i + 1][0] >= pen[0]), len(self.pts) - 2)))
        dy = self.pts[k + 1][1] - self.pts[k][1]
        dx = abs(self.pts[k + 1][0] - self.pts[k][0]) or 1.0
        slope = max(-1.0, min(1.0, dy / dx))
        self.ch.lean.target = 0.10 + 0.16 * slope           # steeper = harder pull
    else:
        self.ch.lean.target = 0.0


CurveScene.tick = _curve_tick_verb

# ── U-03: knock the trapdoor rows (fist + shiver), recoil the myth card ─────
def _trap(run, p):
    items = _split_focus(run, AD.TRAP,
                         lambda i, t, ft: {'n': t[0], 'title': t[1], 'lines': [t[2]], 'tone': 'down',
                                           'focus_t': ft, 'pose': 'fist', 'knock': True})
    return {'kind': 'rows', 'title': 'THE TRAPDOOR', 'items': items}


AD.HANDLERS['trapdoorList'] = _trap

_prev_rows_interact = Scene.interact


def _rows_interact_knock(self, e, pose=None, target=None, stop=None, hand=None):
    _prev_rows_interact(self, e, pose, target, stop, hand)
    if e.get('knock'):
        e['shake_t'] = e['t']                                # the row shivers when the fist lands


Scene.interact = _rows_interact_knock


def _rows_draw_shake(self, cv, L, t: float):
    from ledger.scenes import pulse
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    act = self.active(t)
    for i, (e, it) in enumerate(zip(self.els, p['items'])):
        lit = self.has_focus and i == act and t > 1.2
        shake = pulse(t, e.get('shake_t', -1.0), 0.5) * 6 if e.get('knock') else 0.0
        if shake:
            e = dict(e)
            r = e['rect']
            e['rect'] = (r[0] + shake, r[1], r[2] + shake, r[3])
        a = self.card(cv, L, e, t, fill='ivory', accent=tone_col(it.get('tone'), 'fill') if lit else None)
        if a <= 0:
            continue
        dim = 0.75 if (self.has_focus and i != act and t > 1.2) else 1.0
        with cv.container(e['key'], e['rect']):
            self.row(L, e, it, t, a * dim)
    if p.get('kicker_line'):
        k = ramp(t, self.els[-1]['t'] + 1.2, 0.6)
        if k > 0:
            self.text_block(L, BOARD_X0, BOARD_Y1, p['kicker_line'], 'ui', 600, 44, 'brass_hi',
                            BOARD_X1 - BOARD_X0, 1, 48, k)


RowsScene.draw_content = _rows_draw_shake

_prev_myth_tick = MythScene.tick


def _myth_tick_recoil(self, t: float):
    _prev_myth_tick(self, t)
    m = self.els[0]
    latest = max((s['t'] for s in self.els[1:] if t >= s['t']), default=None)
    if latest is not None and t - latest < 0.45 and m.get('pop_t') != latest:
        m['pop_t'] = latest                                  # the card recoils on every strike


MythScene.tick = _myth_tick_recoil

# ── U-03: press the ring-fence seam when the border closes ───────────────────
_prev_ring_tick = RingScene.tick


def _ring_tick_verb(self, t: float):
    _prev_ring_tick(self, t)
    if not getattr(self, '_seam', False) and t >= self.t_draw + 1.5:
        self._seam = True
        x0, y0, x1, y1 = self.box
        self.ch.gesture(0, 'fist', (x1, y1), self.ch.t, stop=12)   # fist on the closing corner
        self.ch.hands[0].target_rect = tuple(self.box)             # rod/finger stop at the border
        self.ch.hands[0].mode = 'aim'


RingScene.tick = _ring_tick_verb

_prev_ring_draw = RingScene.draw_content


def _ring_draw3(self, cv, L, t: float):
    _prev_ring_draw(self, cv, L, t)
    if getattr(self, '_seam', False):
        u = (t - self.t_draw - 1.5 - TAP_HIT) / 0.5                # impact ring on the closed seam
        if 0 <= u <= 1:
            x0, y0, x1, y1 = self.box
            L.circle(x1, y1, 10 + 40 * ease_out_cubic(u), outline='brass_hi', width=5, a=(1 - u) * 0.85)


RingScene.draw_content = _ring_draw3

# ── U-07: statement scenes — radial pool, closer staging, slam ring ──────────
def _statement_build3(self):
    t2 = 1.9 if len(self.sents) < 2 else min(3.4, max(1.6, self.sents[1]))
    self.t2 = t2
    self.punch = self.el('punch', (150.0, 560.0, 1480.0, 780.0), t2, pose=None)
    self.punch['g'] = True
    self.presenter(1560.0, 1.3, facing=-1, enter_from=2120.0)   # full stage scale, walked closer in
    self.ch.move_t0 = t2 - 1.2
    self.reaction = self.plan.get('reaction')


StatementScene.build = _statement_build3


def _statement_draw3(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.35, 0.8)
    size, lines = fit_size(p['lines'][0], 'display', 700, 140, 1240, floor=96)   # clears the figure
    for j, ln in enumerate(lines[:2]):
        L.text(150, 300 + j * (size + 16) + (1 - k) * 26, ln, 'display', 700, size, 'ivory', a=k)
    if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.0:
        px = self.ch.x
        for r in range(210, 20, -8):                 # U-07: radial pool, visible but soft
            aa = 0.014 * (1.0 - r / 230.0)
            L.circle(px, GROUND + 4, r, fill='brass_hi', a=aa)
    e = self.punch
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a > 0:
        kk = ease_out_back(clamp01((t - e['t'] + 0.2) / 0.5), 1.2)
        f = font('ui', 800, 76)
        ls = wrap(p['lines'][1], f, 1330, 2)
        with cv.container('punch', (128, 530, 1492, 822)):    # room for the slide-in offset
            for j, ln in enumerate(ls):
                L.text(150 + (1 - kk) * -20, 610 + j * 92, ln, 'ui', 800, 76, 'brass_hi', a=a)
            uw = min(1330, max(text_width(x, f) for x in ls)) * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7))
            uy = 620 + (len(ls) - 1) * 92 + 20
            L.rrect(150, uy, 150 + uw, uy + 10, 5, fill='brass', a=a)
        if self.reaction and not getattr(self, '_reacted', False) and t >= e['t'] - 0.1 and self.ch is not None:
            self._reacted = True
            self.ch.react(self.reaction, self.ch.t)
            self.ch.expression = REACT_FACE.get(self.reaction, 'stern')   # G-14: the face reacts
        if self.reaction == 'slam' and 0 <= (t - e['t']) <= 0.55:         # U-07: impact ring on the slam
            u = (t - e['t']) / 0.55
            L.circle(150 + min(1330, max(text_width(x, f) for x in ls)) + 24, uy + 5,
                     12 + 44 * ease_out_cubic(u), outline='brass_hi', width=5, a=(1 - u) * 0.85)


StatementScene.draw_content = _statement_draw3

# ── U-08: chapter cards — promise strap, shrink-to-fit, floor tracks walker ──
def _card_draw3(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.start)
    u = clamp01(t / self.dur)
    cv.cam_scale = 1.0 + 0.03 * ease_in_out(u)
    cv.cam_dx = cv.cam_dy = 0.0
    L = cv.layer()
    k = ramp(t, 0.05, 0.7)
    kch = self.ch.scale
    x0 = max(40.0, self.ch.x - 150 * kch)
    x1 = min(self.ch.x + 130 * kch, 900.0)
    L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)   # floor tracks the walker
    L.text(BOARD_X1, 300, f"{self.card['index']:02d}", 'display', 700, 240, 'navy', anchor='rs', a=k)
    L.text(660, 400, f"CHAPTER {self.card['index']} OF 9", 'ui', 800, 40, 'brass_hi', a=k)
    size, lines = fit_size(self.card['title'], 'display', 700, 96, BOARD_X1 - 660, floor=64)
    k2 = ramp(t, 0.45, 0.7)
    for j, ln in enumerate(lines[:2]):
        L.text(660, 510 + j * (size + 16) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
    ry = 510 + len(lines[:2]) * (size + 16) - 40
    L.rrect(660, ry, 660 + 260 * ease_out_cubic(clamp01((t - 0.9) / 0.6)), ry + 8, 4, fill='brass')
    n = int(round(t * FPS))
    if getattr(self, '_n', -1) != n:
        for i in range(max(0, getattr(self, '_n', -1) + 1), n + 1):
            ti = i / FPS
            self.ch.step(1 / FPS, talking=0.0)
            if not self.g and ti >= 0.5:
                self.g = True
                self.ch.gesture(0, 'point', (664, ry + 30), self.ch.t, stop=43)
                self.events.append((self.start + 0.5 + 0.42, 'touch'))
        self._n = n
    self.ch.look_at(900, 520)
    self.ch.draw(L, claim_key='presenter')
    strap = getattr(self, 'strap', None)
    if strap:
        ks = ramp(t, 1.3, 0.6)
        if ks > 0:
            s1, _ = one_line(strap, 'ui', 700, 40, BOARD_X1 - 694, floor=26)   # U-08: never off-frame
            L.rrect(660, 742, 676, 788, 3, fill='brass', a=ks)
            L.text(694, 776, strap, 'ui', 700, s1, 'ink_faint', a=ks, max_w=BOARD_X1 - 694)
    L.commit()
    cv.frame.alpha_composite(self.grain)


ChapterCard.draw = _card_draw3

# ── U-08: the strap carries the chapter's promise, not its title again ───────
_prev_card_at = R.card_at


def _card_at3(tl, t: float):
    card = _prev_card_at(tl, t)
    if card is not None and not getattr(card, 'strap_set', False):
        card.strap_set = True
        nxt = next((c for c in tl.chapters if c['index'] == card.card['index']), None)
        if nxt is not None:
            promise = nxt.get('promise') or nxt['title']
            card.strap = 'UP NEXT  ·  ' + promise.upper()
        else:
            card.strap = None
    return card


R.card_at = _card_at3

# ── file fix: ellipsize defined three times in scenes_a — one definition ─────
# (applied by editing scenes_a.py directly; nothing to patch here)

# ── file fix: host handler never raises on a renamed beat ────────────────────


def _host_safe(run, p):
    key = run.beats[0]['id']
    kick, big, sub, reaction = AD.EXHIBITS.get(
        key, ('THE POINT', run.beats[0].get('props', {}).get('big', ''), None, 'nod'))
    plan = {'kind': 'presenter', 'kicker': kick, 'big': big, 'sub': sub, 'reaction': reaction}
    if key == 'ch6-0':
        plan['source'] = 'RBC / Campden Wealth · NA Family Office Report'
    return plan


AD.HANDLERS['host'] = _host_safe

# ── U-05: ladder/ways/trapdoor/pillar costs promoted to count-up hero values,
#      and every grouped focus run split per beat (fresh wipe + camera each beat)
T.FOCUS_TYPES = set()          # U-01: no more 40-80 s grouped boards; every beat is its own run
_prev_close = T.Timeline._close


def _close3(self, group, ch, t):
    b0 = group[0]
    bi = 0
    for b in ch['beats']:
        if b is b0:
            break
        if b['type'] == b0['type']:
            bi += 1
    n = len(self.runs)
    t2 = _prev_close(self, group, ch, t)
    if len(self.runs) > n:
        self.runs[-1].group_i = bi
    return t2


T.Timeline._close = _close3


def _beat_index(run) -> int:
    gi = getattr(run, 'group_i', None)
    if gi is not None:
        return gi
    try:
        return int(run.beats[0]['id'].rsplit('-', 1)[1])
    except Exception:  # noqa: BLE001
        return 0


def _split_focus(run, table, make_item):
    """Rows 0..bi accumulate; the new row reveals on its own beat's first sentence."""
    st = AD._starts(run)
    bi = min(_beat_index(run), len(table) - 1)
    items = []
    for i, row in enumerate(table[:bi + 1]):
        ft = 0.5 if i < bi else max(0.8, (st[0] if st else 1.2) - 0.35)
        items.append(make_item(i, row, ft))
    return items


def _ladder(run, p):
    def item(i, t, ft):
        it = {'n': f'0{i + 1}', 'title': t[0], 'lines': [t[1], t[2]], 'tone': t[4], 'focus_t': ft}
        if len(t[3]) <= 14:                       # costs count up; prose stays in the detail line
            it['value'] = t[3]
        else:
            it['lines'] = [t[1], t[2] + '  ·  ' + t[3]]
        return it
    items = _split_focus(run, AD.LADDER, lambda i, t, ft: item(i, t, ft))
    return {'kind': 'rows', 'title': 'THE LADDER · BY ASSET LEVEL', 'items': items}


def _ways(run, p):
    items = _split_focus(run, AD.WAYS,
                         lambda i, w, ft: {'n': w[0], 'title': f"{w[1]}  ·  {w[2]}",
                                           'lines': [x for x in w[3:] if x],
                                           'tone': 'up' if i == 0 else 'gold' if i == 1 else 'up',
                                           'focus_t': ft})
    return {'kind': 'rows', 'title': 'THREE WAYS TO PLAY', 'items': items}


def _pillars(run, p):
    items = _split_focus(run, AD.PILLARS,
                         lambda i, t, ft: {'n': t[0], 'title': f"{t[1]}  ·  {t[2]}", 'lines': [t[3]],
                                           'tone': 'gold', 'focus_t': ft})
    return {'kind': 'rows', 'title': 'GOOD GOVERNANCE · THREE PILLARS', 'items': items}


def _trap(run, p):
    items = _split_focus(run, AD.TRAP,
                         lambda i, t, ft: {'n': t[0], 'title': t[1], 'lines': [t[2]], 'tone': 'down',
                                           'focus_t': ft})
    return {'kind': 'rows', 'title': 'THE TRAPDOOR', 'items': items}


def _bessemer(run, p):
    st = AD._starts(run)
    bi = min(_beat_index(run), 1)
    eras = AD.BESSEMER[:bi + 2 if bi else 1]
    t3 = AD._word(run, 'today', st[0] if st else 0.0, 9.0)
    items = []
    for j, (y, ti, ln, to) in enumerate(eras):
        ft = 0.5 + j * 0.4 if j < len(eras) - 1 else max(0.8, t3 - 0.35)
        items.append({'year': y, 'title': ti, 'lines': ln, 'tone': to, 'focus_t': ft})
    return {'kind': 'timeline', 'title': 'THE PHIPPS EXPERIMENT', 'items': items}


AD.HANDLERS['decisionLadder'] = _ladder
AD.HANDLERS['threeWays'] = _ways
AD.HANDLERS['pillarTrio'] = _pillars
AD.HANDLERS['trapdoorList'] = _trap
AD.HANDLERS['bessemerTimeline'] = _bessemer

# ── U-09: captions — no orphan fragments (short cues merge into the previous) ─
_prev_chunks = T._chunks


def _chunks3(text: str, words: list, max_chars: int = 54):
    cues = _prev_chunks(text, words, max_chars)
    out = []
    for c in cues:
        span = (c[3][-1][0] + c[3][-1][1]) - c[0] if c[3] else 0.0
        short = len(c[2]) < 12
        if out and (span < 0.7 or short) and len(out[-1][2] + ' ' + c[2]) <= max_chars + 14 \
                and (out[-1][1] - c[0]) <= 6.0:
            prev_words = out[-1][3] + c[3]
            out[-1] = (out[-1][0], c[1], out[-1][2] + ' ' + c[2], prev_words)
        else:
            out.append(c)
    return out


T._chunks = _chunks3
T.Timeline._chunks = staticmethod(_chunks3)

print('production layer applied')
