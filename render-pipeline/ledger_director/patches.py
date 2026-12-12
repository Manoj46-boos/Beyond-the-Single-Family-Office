"""All director patches. Importing this module applies them."""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger.render as R
import ledger.adapter as AD
import ledger.style as S
import ledger.timeline as T
from ledger.style import (clamp01, ease_in_out, ease_out_cubic, font, lerp, ramp, text_width,
                          wrap, LABEL_FLOOR)
from ledger.character import TAP_HIT, Archivist
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X,
                           SOURCE_Y, STAGE_EDGE, fit_size, pop_k, pulse, tone_col, ease_out_back)
from ledger.scenes_a import (BarsScene, GridScene, RowsScene, StatScene, TimelineScene, VersusScene,
                             one_line, joined)
from ledger.scenes_b import (BalanceScene, ChapterCard, CurveScene, EndScene, MythScene, NetworkScene,
                             PresenterScene, PromptScene, RingScene, ScatterScene, StatementScene)
from ledger_premium.upgrades import ArchivistPlus
import ledger_premium.render_up as RU
import ledger_upgrade.fixes as FX
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
from ledger_premium.scenes_fix import plan_for_fixed, pulse_shake

# ── D-01: fit_stacked received an ABSOLUTE y but compared it to a RELATIVE height,
#         so every stacked detail collapsed to one truncated line. ────────────────
def fit_stacked_abs(text: str, family: str, weight: int, size: int, max_w: float, top: float,
                    h: float, floor: int = 30) -> tuple[int, list[str]]:
    """`top` is the absolute baseline of the first line; `h` is the ABSOLUTE bottom."""
    bottom = top + h if h < 2000 else h          # tolerate both conventions
    bottom = h if h > top else top + h
    for s in range(size, floor - 1, -2):
        f = font(family, weight, s)
        lines = wrap(text, f, max_w)
        n = len(lines)
        if top + (n - 1) * s * 1.15 + 0.45 * s <= bottom - 8:
            return s, lines
    f = font(family, weight, floor)
    lines = wrap(text, f, max_w)
    while len(lines) > 1 and top + (len(lines) - 1) * floor * 1.15 + 0.45 * floor > bottom - 8:
        lines.pop()
    if len(lines) < len(wrap(text, f, max_w)):
        FX.TRUNCATIONS.append(text[:60])
    return floor, lines


FX.fit_stacked = fit_stacked_abs
PR.fit_stacked = fit_stacked_abs


# ── D-02: kickers wrap inside the board; never overflow into the chapter chrome ──
_GHOST_KINDS = {'rows', 'timeline', 'grid', 'versus', 'network', 'scatter', 'bars', 'prompt', 'balance', 'stat'}
_GHOST_CARD_KINDS = {'stat'}   # ghost only the waiting stat CARDS, not hero text blocks


def _header(self, cv, L, t: float, title: str | None, kicker: str | None, y: float = 178.0, size: int = 64,
            x: float = BOARD_X0, max_w: float | None = None, lines_max: int = 1):
    max_w = max_w or (BOARD_X1 - x)
    k = ramp(t, 0.0, 0.6)
    if kicker:
        fsize = 40
        cap = max(300.0, max_w - 360.0)
        ks = kicker.upper()
        while fsize > 34 and text_width(ks, font('ui', 700, fsize)) > cap:
            fsize -= 2
        from ledger.scenes_a import ellipsize
        ks = ellipsize(ks, font('ui', 700, fsize), cap)      # one line, never into the chrome band
        L.text(x, 114.0 + (1 - k) * 14, ks, 'ui', 700, fsize, 'brass_hi', a=k, max_w=cap, key='kicker')
    if title:
        size, lines = fit_size(title, 'display', 700, size, max_w, floor=48)
        lines = lines[:lines_max]
        for i, ln in enumerate(lines):
            L.text(x, 178.0 + i * (size + 16) + (1 - k) * 18, ln, 'display', 700, size, 'ivory', a=k, key=f'title{i}')
    # chrome hides itself on kicker scenes: the kicker owns the top band
    self._has_kicker = bool(kicker)


KICKER_Y = 114.0
Scene.header = _header


# ── D-03: ghost structure — unrevealed elements show as faint dashed outlines ────
def _dashes(L, rect, color='ink_soft', a: float = 0.16):
    x0, y0, x1, y1 = rect
    r = 14.0
    L.rrect(x0, y0, x1, y1, r, outline=color, width=2, a=a)


def _ghosts(self, cv, L, t: float):
    if self.plan.get('kind') not in _GHOST_KINDS:
        return
    card_only = self.plan.get('kind') in _GHOST_CARD_KINDS
    for e in self.els:
        if e['t'] <= t:
            continue
        if card_only and not e['key'].startswith('card'):
            continue
        x0, y0, x1, y1 = e['rect']
        if x1 - x0 < 60 or y1 - y0 < 40:
            continue
        a = 0.20 + 0.06 * math.sin(t * 2.0 + x0)          # breathing ghost
        _dashes(L, e['rect'], a=a)


# ── Scene.draw v3: production v2 + ghosts between content and presenter ──────────
def _scene_draw3(self, cv, t_abs: float):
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
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)
        L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    self._ghosts = self._ghosts if hasattr(self, '_ghosts') else None
    _ghosts(self, cv, L, t)
    if self.ch is not None:
        self.ch.draw(L, claim_key='presenter')
    self.source(L, t)
    L.commit()


Scene.draw = _scene_draw3


# ── D-04: character v4 ───────────────────────────────────────────────────────────
def _head_v4(self, L, a: float):
    s, f = self.scale, self.facing
    hx, hy = self.head()
    rx, ry = 43 * s * self.sqx.x, 51 * s * self.sqy.x
    tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
    # hair mass behind + face
    L.ellipse(hx - rx - 3 * s, hy - ry - 6 * s, hx + rx + 3 * s, hy + ry * 0.62, fill='hair', a=a)
    L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, fill='skin', a=a)
    # side-part swept lock + a wisp on the far side
    L.poly([(hx - f * rx * 0.98, hy - ry * 0.30), (hx - f * rx * 0.30, hy - ry * 1.06),
            (hx + f * rx * 0.72, hy - ry * 0.90), (hx + f * rx * 0.18, hy - ry * 0.44)], fill='hair', a=a)
    L.poly([(hx + f * rx * 0.2, hy - ry * 1.0), (hx + f * rx * 0.75, hy - ry * 0.72),
            (hx + f * rx * 0.55, hy - ry * 0.9)], fill='hair', a=a)
    # ear
    L.circle(hx - f * rx * 0.94, hy + 3 * s, 8 * s, fill='skin', outline='ink_soft', width=1.6, a=a)
    # jaw hint
    L.arc(hx - rx * 0.55, hy + ry * 0.25, hx + rx * 0.55, hy + ry * 1.02, 25, 155, 'ink_soft', width=1.6 * s, a=0.5 * a)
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
    # nose + mouth
    L.line([(hx + lx + f * 2 * s, hy + 9 * s), (hx + lx + f * 6 * s, hy + 13 * s)], 'ink_soft', width=2.2 * s, a=a)
    mw, mo = 17 * s, (3 + 15 * self.mouth) * s
    if self.expression in ('happy', 'aha'):
        L.arc(hx + lx - mw, hy + 14 * s - mo, hx + lx + mw, hy + 14 * s + mo + 6 * s, 10, 170, 'ink', width=3.0 * s, a=a)
    elif self.expression == 'concerned':
        L.arc(hx + lx - mw, hy + 22 * s + mo, hx + lx + mw, hy + 24 * s - mo + 4 * s, 190, 350, 'ink', width=2.6 * s, a=a)
    else:
        L.ellipse(hx + lx - mw / 2, hy + 19 * s - mo / 2, hx + lx + mw / 2, hy + 19 * s + mo / 2, fill='ink', a=a)


ArchivistPlus._head = _head_v4
Archivist._head = _head_v4


def _arm_v4(self, L, i: int, a: float):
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
    # D-05: dashed brass sight-line toward far (aim) targets
    if getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm') and h.gesture_to is not None:
        rect = getattr(h, 'target_rect', None)
        dxx, dyy = h.dir
        far = 320 * s
        if rect and len(rect) == 4:
            ent = PR._ray_entry(hand[0], hand[1], dxx, dyy, rect)
            if ent < far:
                far = max(0.0, ent - 24 * s)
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
            L.line([(hand[0] - 6 * s, hand[1] + 7 * s), (hand[0] + 6 * s, hand[1] + 7 * s)], 'ink_soft', width=2.0 * s, a=0.6 * a)
    else:
        # relaxed idle: two soft fingers hanging
        L.circle(hand[0], hand[1], 11 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 9.5 * s, fill='skin', a=a)
        L.line([(hand[0], hand[1] + 4 * s), (hand[0] + self.facing * 2 * s, hand[1] + 13 * s)], 'skin', width=5 * s, a=a)


ArchivistPlus._arm = _arm_v4
Archivist._arm = _arm_v4


# idle hand home: hands hang at the sides, not clasped at the pelvis
_orig_plus_step = ArchivistPlus.step


def _step_v4(self, dt: float, talking: float = 0.0):
    _orig_plus_step(self, dt, talking=talking)
    t = self.t
    for i, h in enumerate(self.hands):
        if h.gesture_to is None:                      # idle: hang at the sides
            hx0 = self.x + (80 if i == 0 else -80) * self.facing * self.scale
            hy0 = self.ground - (118 if i == 0 else 114) * self.scale + math.sin(t * 1.7 + i) * 2.5
            h.sx.target = lerp(h.sx.x, hx0, 0.5)
            h.sy.target = hy0


ArchivistPlus.step = _step_v4


def _draw_v4(self, L, a: float = 1.0, claim_key: str | None = None):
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
    # silhouette pass
    for chain in (self.tail_l, self.tail_r):
        if len(chain.pts) >= 3:
            L.line(chain.pts, 'rim', width=20 * k + 7 * k, a=0.42 * a)
    L.line([(hx, hy + 6 * k), (cx, cy)], 'rim', width=64 * k * self.sqx.x + 7 * k, a=0.42 * a)
    rx, ry = 43 * k * self.sqx.x, 51 * k * self.sqy.x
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
    L.poly([(mx + (shx0 - shx1) * 0.22, my - 2), (mx - (shx0 - shx1) * 0.22, my - 2), (cx, cy + 66 * k)], fill='ivory', a=a)
    # rounded shoulder caps (no more jutting pads)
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


Archivist.draw = _draw_v4
ArchivistPlus.draw = Archivist.draw

# shoulder offset narrower so the torso mass matches the new width
_orig_shoulder = Archivist.shoulder


def _shoulder(self, i: int):
    cx, cy = self.chest()
    off = 36.0 * self.scale * self.sqx.x
    return (cx + (off if i == 0 else -off), cy + (0 if i == 0 else 3))


Archivist.shoulder = _shoulder


# ── D-05b: contact ripples stay on the touched edge ──────────────────────────────
def _ripple2(self, L, e: dict, t: float, color='brass_hi'):
    if e.get('mode') != 'touch' or 'tip' not in e:
        return
    u = (t - e.get('pop_t', e['t'])) / 0.5
    if 0 <= u <= 1:
        x0, y0, x1, y1 = e['rect']
        tx = min(max(e['tip'][0], x0 + 10), x1 - 10)
        ty = min(max(e['tip'][1], y0 + 10), y1 - 10)
        L.circle(tx, ty, 10 + 46 * ease_out_cubic(u), outline=color, width=5, a=1 - u)


Scene.ripple = _ripple2


# ── D-06: the hand grips the pan rim for the whole run ───────────────────────────
_orig_balance_tick = BalanceScene.tick


def _balance_tick4(self, t: float):
    _orig_balance_tick(self, t)
    if self.ch is None or t < self.els[0]['t'] - TAP_HIT - 0.2:
        return
    lx, ly = self.pan(-1, self.ang(t))
    self.follow('pan', 0, 'hold', (lx - 78, ly + 122), t)


BalanceScene.tick = _balance_tick4


# ── D-07: camera v4 — 1.07 punch (chrome-safe), presenter-aware clamp ───────────
def _cam_v4(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    t = t_abs - tl.runs[i].start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.4)
            v = clamp01((t1 - t) / 0.55)
            k = ease_in_out(min(u, v))
            best = (1.0 + 0.07 * k, cx, cy)
            break
    if best is None:
        return (1.0 + 0.006 * math.sin(t_abs * 2 * math.pi / 21.0), 0.0, 0.0)
    s, cx, _cy = best
    sc = R._G['scenes'].get(i)
    ch = getattr(sc, 'ch', None)
    ch_left = (ch.x - 109.0) if ch is not None else 331.0
    dx_hi = 888.0 - 824.0 * s                       # board's right edge stays inside the safe area
    dx_lo = 72.0 - 960.0 - (ch_left - 960.0) * s    # presenter's claim stays inside
    dx = 960.0 - cx * s
    dx = max(min(dx_lo, dx_hi), min(dx, dx_hi))
    return (s, dx, 0.0)


RU._cam_for = _cam_v4


# ── D-08a: restore the trapdoor fist knock (production's later _trap overwrote it) ─
def _trap_knock(run, p):
    items = PR._split_focus(run, AD.TRAP,
                            lambda i, t, ft: {'n': t[0], 'title': t[1], 'lines': [t[2]], 'tone': 'down',
                                              'focus_t': ft, 'pose': 'fist', 'knock': True})
    return {'kind': 'rows', 'title': 'THE TRAPDOOR', 'items': items}


AD.HANDLERS['trapdoorList'] = _trap_knock


# ── D-08b: chapter-card strap always carries the chapter's promise ───────────────
_orig_card_at = R.card_at


def _card_at4(tl, t: float):
    card = _orig_card_at(tl, t)
    if card is not None and not getattr(card, 'strap_director', False):
        card.strap_director = True
        nxt = next((c for c in tl.chapters if c['index'] == card.card['index']), None)
        if nxt is not None:
            promise = nxt.get('promise') or nxt['title']
            card.strap = 'UP NEXT  ·  ' + promise.upper()
        else:
            card.strap = None
    return card


R.card_at = _card_at4


# ── D-09: versus / two-column panels reveal 0.9 s apart ──────────────────────────
_orig_versus_build = VersusScene.build


def _versus_build2(self):
    _orig_versus_build(self)
    if len(self.els) >= 2:
        self.els[1]['t'] = self.els[0]['t'] + 0.9          # panels never wait a sentence apart
        for e in self.els[2:]:
            e['t'] = max(e['t'], self.els[1]['t'] + 1.0)


VersusScene.build = _versus_build2

_prev_rows_build = RowsScene.build


def _rows_build4(self):
    _prev_rows_build(self)
    if getattr(self, 'two_col', False) and len(self.els) == 2:
        self.els[1]['t'] = max(self.els[1]['t'], self.els[0]['t'] + 0.9)


RowsScene.build = _rows_build4


# ── D-10: statement scenes — bigger punch, earlier entrance ──────────────────────
_orig_statement_build = StatementScene.build


def _statement_build4(self):
    _orig_statement_build(self)
    t2 = getattr(self, 't2', 1.9)
    self.punch = self.el('punch', (150.0, 560.0, 1480.0, 780.0), t2, pose=None)
    self.punch['g'] = True
    self.presenter(1560.0, 1.3, facing=-1, enter_from=2120.0)
    self.ch.move_t0 = max(0.05, t2 - 2.0)
    self.ch.move_dur = 1.2
    self.reaction = self.plan.get('reaction')


StatementScene.build = _statement_build4

_orig_statement_draw = StatementScene.draw_content


def _statement_draw4(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.35, 0.8)
    size, lines = fit_size(p['lines'][0], 'display', 700, 140, 1240, floor=96)
    for j, ln in enumerate(lines[:2]):
        L.text(150, 300 + j * (size + 16) + (1 - k) * 26, ln, 'display', 700, size, 'ivory', a=k)
    if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.4:
        px = self.ch.x
        for r in range(210, 20, -8):
            aa = 0.014 * (1.0 - r / 230.0)
            L.circle(px, GROUND + 4, r, fill='brass_hi', a=aa)
    e = self.punch
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a > 0:
        kk = ease_out_back(clamp01((t - e['t'] + 0.2) / 0.5), 1.2)
        f = font('ui', 800, 88)
        ls = wrap(p['lines'][1], f, 1240, 2)          # never reaches the presenter's zone
        step = 104
        with cv.container('punch', (128, 520, 1492, 832)):
            for j, ln in enumerate(ls):
                L.text(150 + (1 - kk) * -20, 620 + j * step, ln, 'ui', 800, 88, 'brass_hi', a=a)
            uw = min(1330, max(text_width(x, f) for x in ls)) * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7))
            uy = 630 + (len(ls) - 1) * step + 20
            L.rrect(150, uy, 150 + uw, uy + 10, 5, fill='brass', a=a)
        if self.reaction and not getattr(self, '_reacted', False) and t >= e['t'] - 0.1 and self.ch is not None:
            self._reacted = True
            self.ch.react(self.reaction, self.ch.t)
            self.ch.expression = PR.REACT_FACE.get(self.reaction, 'stern')
        if self.reaction == 'slam' and 0 <= (t - e['t']) <= 0.55:
            u2 = (t - e['t']) / 0.55
            L.circle(150 + min(1330, max(text_width(x, f) for x in ls)) + 24, uy + 5,
                     12 + 44 * ease_out_cubic(u2), outline='brass_hi', width=5, a=(1 - u2) * 0.85)


StatementScene.draw_content = _statement_draw4


# ── adapter fix: the lock-up quote kicker had doubled quote marks ────────────────
def _lockup2(run, p):
    q = str(p['quote']).strip('“”" ')
    kicker = f'“{q}”' + (f"  ·  {p['quote_src']}" if p.get('quote_src') else '')
    return {'kind': 'stat', 'title': p.get('title'), 'kicker': kicker,
            'cards': [p['stat'], p['stat2']],
            'bar': {'pct': float(p['stat']['big'].rstrip('%')), 'label': f"{p['companies']:,} buyout-backed companies",
                    'pct_label': 'held for more than 4 years', 'tone': 'down'}}


AD.HANDLERS['lockupVisual'] = _lockup2


# ── scatter: connectors start at the node's edge, not through its text ───────────
def _edge_to(rect, cx, cy):
    x0, y0, x1, y1 = rect
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = cx - mx, cy - my
    ts = []
    if abs(dx) > 1e-6:
        ts.append((x1 - mx) / dx if dx > 0 else (x0 - mx) / dx)
    if abs(dy) > 1e-6:
        ts.append((y1 - my) / dy if dy > 0 else (y0 - my) / dy)
    tt = max(0.0, min(ts))
    return mx + dx * tt, my + dy * tt


_orig_scatter_draw = ScatterScene.draw_content


def _scatter_draw2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    n = len(p['items'])
    cx, cy = 1172, 460
    for e, s in zip(self.els[:n], p['items']):
        a = self.card(cv, L, e, t, fill='ivory', radius=16)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            ex, ey = _edge_to(e['rect'], cx, cy)
            L.line([(ex, ey), (cx, cy)], 'down_hi', width=4, a=0.6 * ramp(t, e['t'] + 0.3, 0.6))
            with cv.container(e['key'], e['rect']):
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                L.text(mx, my + 16, s['title'], 'ui', 800, 44, 'ink2', anchor='mm', a=a)
    e = self.els[n]
    a = ramp(t, e['t'], 0.5)
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        cv.claim(e['key'], e['rect'])
        L.rrect(x0, y0, x1, y1, 18, fill='navy3', outline='brass', width=5, a=a)
        with cv.container(e['key'], e['rect']):
            _cs = 48                                 # shrink to fit: never ellipsise (V-08, final layer)
            while len(wrap(p['centre'], font('ui', 800, _cs), x1 - x0 - 60)) > 2 and _cs > 28:
                _cs -= 2
            _clines = wrap(p['centre'], font('ui', 800, _cs), x1 - x0 - 60)
            for j, ln in enumerate(_clines[:3]):
                L.text(cx, cy + 17 - 26 + j * (_cs + 10), ln, 'ui', 800, _cs, 'ivory', anchor='mm', a=a)
    e = self.els[n + 1]
    a = self.card(cv, L, e, t, fill='down', radius=16)
    if a > 0:
        with cv.container(e['key'], e['rect']):
            s1, _ = one_line(p['drag'], 'ui', 800, 56, BOARD_X1 - BOARD_X0 - 60)
            L.text(BOARD_X0 + 40, 760, p['drag'], 'ui', 800, s1, 'ivory', a=a)


ScatterScene.draw_content = _scatter_draw2


# ── production bug: the 'walk' beat walked statement-scene presenters into the title ──
_orig_beats_v2 = RT._beats


def _beats_v3(self, t: float):
    if self.plan.get('kind') in ('statement', 'presenter', 'end', 'myth'):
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
        kind = RT._CYCLE[getattr(self, '_beat_i', 0) % len(RT._CYCLE)]
        self._beat_i = getattr(self, '_beat_i', 0) + 1
        act = self.els[self.active(t)]
        if kind == 'repulse' and act['t'] <= t:
            act.setdefault('repulses', []).append(t)
            act['pop_t'] = t
        elif kind == 'gesture':
            if t - self.last_gesture > 2.3 and act['t'] <= t:
                again = dict(act, t=t + TAP_HIT, g=False)
                again['pop_t'] = act.get('pop_t', act['t'])
                self.interact(again)
        return
    _orig_beats_v2(self, t)


RT._beats = _beats_v3


# ── chapter chrome must not ride the camera: at punch scale it clipped off the top ──
_orig_frame_up = RU.frame_up


def _frame_up2(tl, t: float, chrome: bool = True):
    cv_pre = None
    # replicate frame_up but draw the chrome layer with an identity camera
    from ledger.style import Canvas, PAL, W, background, font, wrap, text_width
    from ledger import render as _R
    from bisect import bisect_right
    from PIL import ImageDraw
    import ledger.scenes as _SC

    cv = Canvas(background('neutral'))
    s, dx, dy = _cam_v4(tl, t)
    card = _R.card_at(tl, t)
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
    t_rel = t - tl.runs[i].start
    sc_kind = None
    if card is not None:
        card.draw(cv, t)
        img = cv.rgb()
    else:
        sc = _R.scene_at(tl, t)
        sc_kind = getattr(sc, 'plan', {}).get('kind')
        sc._cam_override = (s, dx, dy) if (s, dx, dy) != (1.0, 0.0, 0.0) else None
        sc.draw(cv, t)
        sc._cam_override = None
        img = cv.rgb()
        img = RU.entry_wipe(img, t_rel)
    if chrome:
        if card is None and sc_kind not in ('statement', 'end') and not getattr(sc, '_has_kicker', False):
            ch = next((c for c in tl.chapters if c['start'] <= t < c['end']), tl.chapters[-1])
            d = ImageDraw.Draw(img)
            d.text((1848, 60), f"CHAPTER {ch['index'] + 1} / 9  ·  {ch['title']}".upper(),
                   font=font('ui', 700, 40), fill=PAL['ink_faint'], anchor='rs')
        img = RU.light_sweep(img, t)
        RU._caption(img, t)
    else:
        img = RU.light_sweep(img, t)
    return img


RU.frame_up = _frame_up2


# ── P-14: stat cards reveal 0.9 s apart (a captured card is never half-faded) ────
_prev_stat_build = StatScene.build


def _stat_build4(self):
    _prev_stat_build(self)
    if len(getattr(self, 'els', [])) >= 2:
        self.els[1]['t'] = min(max(self.els[1]['t'], self.els[0]['t'] + 0.9), self.els[0]['t'] + 3.0)


StatScene.build = _stat_build4


# ── P-11: the ring-fence must READ as a fence — brass posts + rails inside ──────
_prev_ring_draw = RingScene.draw_content


def _ring_draw4(self, cv, L, t: float):
    _prev_ring_draw(self, cv, L, t)
    a = ramp(t, getattr(self, 't_draw', 1.0), 0.7)
    if a > 0:
        x0, y0, x1, y1 = self.box
        ix0, iy0, ix1, iy1 = x0 + 10, y0 + 10, x1 - 10, y1 - 10
        for i in range(6):                          # fence posts
            px = ix0 + (ix1 - ix0) * i / 5
            L.line([(px, iy0 + 6), (px, iy1 - 6)], 'brass', width=5, a=0.55 * a)
        for yy in (iy0 + (iy1 - iy0) * 0.33, iy0 + (iy1 - iy0) * 0.66):
            L.line([(ix0, yy), (ix1, yy)], 'brass', width=3, a=0.35 * a)


RingScene.draw_content = _ring_draw4


# ── D-08 fix 2: plan item pose/knock never reached the els — copy them across ────
_rows_build5_prev = RowsScene.build


def _rows_build6(self):
    _rows_build5_prev(self)
    for e, it in zip(self.els, self.plan.get('items', [])):
        if it.get('pose'):
            e['pose'] = it['pose']
        if it.get('knock'):
            e['knock'] = True


RowsScene.build = _rows_build6


# ── P-11 fix 2: fence posts ride the ring element's own reveal time ─────────────
def _ring_draw5(self, cv, L, t: float):
    _prev_ring_draw(self, cv, L, t)
    t0 = self.els[0]['t'] if self.els else 1.0
    a = ramp(t, t0, 0.7)
    if a > 0:
        x0, y0, x1, y1 = self.box
        ix0, iy0, ix1, iy1 = x0 + 10, y0 + 10, x1 - 10, y1 - 10
        for i in range(6):
            px = ix0 + (ix1 - ix0) * i / 5
            L.line([(px, iy0 + 6), (px, iy1 - 6)], 'brass_hi', width=6, a=0.8 * a)
        for yy in (iy0 + (iy1 - iy0) * 0.33, iy0 + (iy1 - iy0) * 0.66):
            L.line([(ix0, yy), (ix1, yy)], 'brass_hi', width=3, a=0.5 * a)


RingScene.draw_content = _ring_draw5


# ── P-4 fix 2: make the row shiver read on video (6 px was sub-frame at feed scale) ──
_prev_rows_draw_shake = RowsScene.draw_content


def _rows_draw_shake2(self, cv, L, t: float):
    for e in self.els:
        if e.get('knock'):
            e['shake_amp'] = 10
    _prev_rows_draw_shake(self, cv, L, t)


RowsScene.draw_content = _rows_draw_shake2
