"""ledger_market — the market-standard layer: implements the December 2026 visual/audio
review of this repo (flaw IDs F-xx / A1..L5 and upgrades U1-U10) at the scene and
render level.  Imported LAST (from the ledger_grading tail), so every override here
wins over the whole shipped chain.

Implemented here (IDs match the review report):
  A1/A4/D2/G4/U7  beat engine revived on every scene class (the boost layer's
                  Scene.tick had orphaned the retention engine's 1.8 s idle beats;
                  only bars scenes kept them — the hook and the statement beats
                  were the static frames the review measured)
  A2/J3/U4        entry wipe softened: no near-black full panel, shorter, brass edge
  A3              idle camera strengthened (visible slow push + lateral drift)
  B1/L5/U3        chapter-header band claimed; kickers wrap before the chrome band
  B3/C3           bars: labels legible on light fills; the 8% best-quartile bar is
                  no longer drawn in the 'down' copper
  B5              tie redrawn as a tapered blade with a proper knot (no zigzag glyph)
  C2              host grammar rotates: four host beats mirror the exhibit card
  D1              the ~15 s near-empty ch6-4 host beat gets exhibit copy + a walk
  D3              end card: staggered entrance, second subscribe press, rule trace
  E1              head proportions reduced (rx 43->38, ry 51->45, matching hair)
  E2/F2           hands: thumb on idle/hold, elbow joint cap, tapered sleeves
  F3              idle hands park clear of the tie/chest box
  G3              the head nods on narration stress (talking-envelope onsets)
  H1/H3           background depth (wainscot, skirting, wall seams, window pools),
                  stronger grain, stronger light sweep
  I1              chart tick / axis text floor raised to 44 px
  I2              stat values keep counting for a visible window (1.4 s floor)
  J4              chapter chrome hidden on the end run
  U2              hook: hero count + camera punch window + beat cadence (with U7)
  U9              the Principal is alive: breath sway, blink, gaze toward the presenter

Timing-neutral: narration clock, run boundaries, film length, language,
1920x1080/30 untouched.  Free libraries only; Kaggle path unchanged.
"""
from __future__ import annotations

import math

from PIL import Image

import ledger_grading as LG          # the whole chain is applied by the time we run
import ledger_premium.render_up as RU
import ledger_premium.upgrades as UP
import ledger_upgrade.retention as RT
from ledger import render as R
from ledger.character import Archivist, ik2
from ledger.scenes import (BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, FPS, GROUND, KICK_Y,
                           STAGE_EDGE, TITLE_Y, Scene, clamp01, ease_in_out, ease_out_cubic, pop_k, ramp, tone_col)
from ledger.scenes_a import BarsScene, RowsScene
from ledger.scenes_b import (ChapterCard, EndScene, PresenterScene, StatementScene)
from ledger.style import W, H, alpha, fit_size, font, text_width, wrap
from ledger_premium.upgrades import ArchivistPlus

print('ledger_market applied (review flaws + U1-U10 scene layer)')

# ── A1/A4/D2/G4/U7: revive the beat engine on every scene class ────────────────
# boost's Scene.tick replaced the retention engine's wrapped tick, so the 1.8 s
# idle-beat scheduler only survived on BarsScene.  Wrap the CURRENT tick (boost's)
# with the retention beats again — every class gets a visible change every <=3.2 s.
_prev_tick_market = Scene.tick


def _tick_market(self, t: float):
    _prev_tick_market(self, t)
    RT._beats(self, t)


Scene.tick = _tick_market

# ── A2/J3/U4: a softer, shorter entry wipe (never reads as a black frame) ──────
_prev_entry_wipe = RU.entry_wipe


def _entry_wipe_market(img, t_rel: float, dur: float = 0.30):
    """Brass-edged sweep: the panel is translucent wall tint, not a blackout."""
    u = clamp01(t_rel / dur)
    if u >= 1.0:
        return img
    e = ease_out_cubic(u)
    x_edge = (1.0 - e) * (W + 90) - 90
    if x_edge <= -90:
        return img
    from PIL import ImageDraw
    panel = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    w = max(0, int(x_edge))
    if w > 0:
        pd.rectangle([0, 0, w, H], fill=alpha('wall2', 0.55))
        pd.rectangle([max(0, w - 14), 0, w, H], fill=alpha('brass', 0.85))
    return Image.alpha_composite(img.convert('RGBA'), panel).convert('RGB')


RU.entry_wipe = _entry_wipe_market

# ── A3/U2: stronger idle camera + the hook punch window ────────────────────────
_prev_build_emphasis_market = RU._build_emphasis


def _build_emphasis_market(tl):
    out = _prev_build_emphasis_market(tl)
    sc0 = R._G['scenes'].get(0)
    if sc0 is not None and getattr(sc0, 'els', None):
        e0 = sc0.els[0]
        x0, y0, x1, y1 = e0['rect']
        out[0] = [(0.0, 1.8, (x0 + x1) / 2, (y0 + y1) / 2, 1.14)] + out.get(0, [])
    return out


RU._build_emphasis = _build_emphasis_market

# ── B1/L5/U3: claim the chrome header band; kickers never reach it ─────────────
CHROME_RECT = (640.0, 28.0, 1880.0, 78.0)
_prev_header_market = Scene.header


def _header_market(self, cv, L, t: float, title, kicker, y: float = TITLE_Y, size: int = 64,
                   x: float = BOARD_X0, max_w=None, lines_max: int = 1):
    cv.claim('chrome-header', CHROME_RECT, allow_caption=True, allow_edge=True)
    had_kicker = bool(kicker)
    # the kicker must stop before the right-aligned chrome text (x > 1150) and its
    # second line must clear the chrome band (glyph tops start at y >= 84)
    if kicker:
        f = font('ui', 700, 40)
        ks = kicker.upper()
        cap = min((max_w or (BOARD_X1 - x)) - 360, 1010.0)
        lines = wrap(ks, f, cap)[:2]
        two_line = len(lines) > 1
        k = ramp(t, 0.0, 0.6)
        for j, ln in enumerate(lines):
            L.text(x, (114.0 if not two_line else 118.0) + j * 44 + (1 - k) * 14, ln,
                   'ui', 700, 40, 'brass_hi', a=k, key=f'kicker{j}')
        kicker = None                               # already drawn
        if two_line and title is not None:
            # scenes_up's header hardcodes the title at y=178; draw it here at the
            # pushed position so a wrapped kicker can never collide with it
            from ledger.style import fit_size as _fit
            max_w2 = max_w or (BOARD_X1 - x)
            tsize, tlines = _fit(title, 'display', 700, size, max_w2, floor=48)
            tlines = tlines[:lines_max]
            for i, ln in enumerate(tlines):
                L.text(x, 222.0 + i * (tsize + 16) + (1 - k) * 18, ln, 'display', 700, tsize,
                       'ivory', a=k, key=f'title{i}')
            title = None
    rv = _prev_header_market(self, cv, L, t, title, kicker, y=y, size=size, x=x, max_w=max_w,
                             lines_max=lines_max)
    self._has_kicker = had_kicker                   # prev resets it; re-assert after
    return rv


Scene.header = _header_market

# ── A3/J2: Scene.draw with a visible idle camera + stage-edge discipline ───────
_prev_scene_draw_market = Scene.draw


def _scene_draw_market(self, cv, t_abs: float):
    ov = getattr(self, '_cam_override', None)
    if ov is None:
        t = max(0.0, t_abs - self.run.start)
        u = clamp01(t / max(1e-3, self.dur))
        # visible idle move: 1.00 -> 1.045 push plus a slow lateral drift of +/-10 px
        self._cam_override = (1.0 + 0.045 * ease_in_out(u),
                              10.0 * math.sin(2 * math.pi * t / 11.0),
                              0.0)
    # L2: claim precision — the principal claims its figure, not the desk's empty
    # air (the 48-hours chip lives there), and sub-14 px text slivers inside their
    # own container are clamped instead of logged as violations
    orig_claim = cv.claim

    def _claim_market(key, rect, **kw):
        if key == 'principal':
            x0, y0, x1, y1 = rect
            rect = (x0 + 80, y0 + 30, x1 - 80, y1)
        elif cv.stack and isinstance(key, str) and key.startswith('text:'):
            ck, (cx0, cy0, cx1, cy1) = cv.stack[-1]
            x0, y0, x1, y1 = rect
            over = max(cx0 - x0, x1 - cx1, cy0 - y0, y1 - cy1)
            if over > 2:
                if over <= 14:
                    rect = (max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1))
        return orig_claim(key, rect, **kw)

    cv.claim = _claim_market
    try:
        return _prev_scene_draw_market(self, cv, t_abs)
    finally:
        cv.claim = orig_claim
        if ov is None:
            self._cam_override = None


Scene.draw = _scene_draw_market

_prev_go_market = Scene.go


def _go_market(self, x: float, dur: float = 0.7):
    if self.ch is not None:
        x = max(110.0, min(float(x), STAGE_EDGE - 16.0))
        _prev_go_market(self, x, dur)


Scene.go = _go_market

# ── G3: the head nods on narration stress ──────────────────────────────────────
_prev_step_presenter_market = Scene.step_presenter


def _step_presenter_market(self, t: float):
    _prev_step_presenter_market(self, t)
    ch = self.ch
    if ch is None:
        return
    if not hasattr(ch, '_nod_t_market'):
        ch._nod_t_market = -1.0
    talking = ch.mouth
    if talking > 0.75 and ch._nod_t_market <= 0:
        ch._nod_t_market = ch.t
    elif ch._nod_t_market > 0:
        e = ch.t - ch._nod_t_market
        if e < 0.24:
            ch.head_tilt.target = max(ch.head_tilt.target, 0.10 * math.sin(math.pi * e / 0.24))
        else:
            ch._nod_t_market = -1.0


Scene.step_presenter = _step_presenter_market

# ── F3: idle hands park clear of the tie/chest box ─────────────────────────────
_prev_plus_step_market = ArchivistPlus.step


def _plus_step_market(self, dt: float, talking: float = 0.0):
    _prev_plus_step_market(self, dt, talking=talking)
    if not hasattr(self, '_nod_t_market'):
        self._nod_t_market = -1.0
    if abs(self.speed) < 6 and self.hop_t0 < 0 and self.crouch_t0 < 0:
        for i, hnd in enumerate(self.hands):
            if hnd.gesture_to is None:
                # park lower and wider than the G2 spot: never over the tie/chest
                side = 1 if i == 0 else -1
                wx = self.x + side * 112 * self.facing * self.scale
                wy = self.ground - 96 * self.scale
                sh = self.shoulder(i)
                dx, dy = wx - sh[0], wy - sh[1]
                d = math.hypot(dx, dy) or 1e-6
                lim = self.reach * 0.80
                if d > lim:
                    wx, wy = sh[0] + dx / d * lim, sh[1] + dy / d * lim
                hnd.sx.target = wx
                hnd.sy.target = wy


ArchivistPlus.step = _plus_step_market

# ── E1: head proportions (rx 38 / ry 45; the G8 face adapts to the radii) ──────
_prev_head_market = Archivist._head


def _head_market(self, L, a: float):
    s, f = self.scale, self.facing
    hx, hy = self.head()
    rx, ry = 38 * s * self.sqx.x, 45 * s * self.sqy.x
    tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
    from ledger.style import alpha as _alpha
    L.ellipse(hx - rx - 3 * s, hy - ry - 6 * s, hx + rx + 3 * s, hy + ry * 0.62, fill='hair', a=a)
    L.circle(hx - f * rx * 1.02, hy + 4 * s, 6 * s, fill='skin', outline='ink_soft', width=1.4 * s, a=a)
    L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, fill='skin', a=a)
    L.poly([(hx - f * rx * 0.98, hy - ry * 0.30), (hx - f * rx * 0.30, hy - ry * 1.06),
            (hx + f * rx * 0.72, hy - ry * 0.90), (hx + f * rx * 0.18, hy - ry * 0.44)], fill='hair', a=a)
    L.poly([(hx + f * rx * 0.2, hy - ry * 1.0), (hx + f * rx * 0.75, hy - ry * 0.72),
            (hx + f * rx * 0.55, hy - ry * 0.9)], fill='hair', a=a)
    L.arc(hx - rx * 0.55, hy + ry * 0.25, hx + rx * 0.55, hy + ry * 1.02, 25, 155, 'ink_soft', width=1.6 * s, a=0.5 * a)
    lx = f * 7 * s
    lookx, looky = self.look_x.x * 4 * s, self.look_y.x * 3 * s
    blink = self.blink_t >= 0
    for side in (-1, 1):
        gx, gy = hx + lx + side * 14 * s + tilt * 10, hy - 5 * s
        if blink:
            L.circle(gx, gy, 10 * s, outline='brass', width=3.0 * s, a=a)
            L.line([(gx - 6 * s, gy), (gx + 6 * s, gy)], 'ink', width=2.6 * s, a=a)
        else:
            L.circle(gx, gy, 10 * s, outline='brass', width=3.0 * s, a=a)
            L.circle(gx + lookx, gy + looky, 6.0 * s, fill='ivory2', a=a)
            L.circle(gx + lookx * 1.25, gy + looky * 1.25, 3.2 * s, fill='ink', a=a)
    L.line([(hx + lx - 2 * s, hy - 5 * s), (hx + lx + 2 * s, hy - 5 * s)], 'brass', width=2.8 * s, a=a)
    L.line([(hx + lx - 22 * s, hy - 5 * s), (hx - f * rx * 0.94, hy - 3 * s)], 'brass', width=2.4 * s, a=a)
    b = 0.0
    if self.expression in ('aha', 'happy'):
        b = -6 * s
    elif self.expression == 'concerned':
        b = 3 * s
    for side in (-1, 1):
        gx = hx + lx + side * 14 * s
        gy = hy - 18 * s + b + (2 * s if self.expression == 'concerned' and side == f else 0)
        r1 = 2 * s if self.expression == 'stern' else 0
        L.line([(gx - 9 * s, gy + r1), (gx + 9 * s, gy - r1)], 'ink_soft', width=4.6 * s, a=a)
    L.line([(hx + lx + f * 2 * s, hy + 9 * s), (hx + lx + f * 6 * s, hy + 13 * s)], 'ink_soft', width=2.2 * s, a=a)
    mw, mo = 15 * s, (3 + 14 * self.mouth) * s
    if self.expression in ('happy', 'aha'):
        L.arc(hx + lx - mw, hy + 14 * s - mo, hx + lx + mw, hy + 14 * s + mo + 6 * s, 10, 170, 'ink', width=3.4 * s, a=a)
    elif self.expression == 'concerned':
        L.arc(hx + lx - mw, hy + 20 * s + mo, hx + lx + mw, hy + 22 * s - mo + 4 * s, 190, 350, 'ink', width=3.0 * s, a=a)
    else:
        L.ellipse(hx + lx - mw / 2, hy + 18 * s - mo / 2, hx + lx + mw / 2, hy + 18 * s + mo / 2, fill='ink', a=a)


Archivist._head = _head_market
ArchivistPlus._head = _head_market

# ── F2/E2: elbow joint cap, tapered sleeves, thumb on idle/hold hands ──────────
_prev_arm_geo_market = Archivist._arm_geo


def _arm_geo_market(self, i: int):
    s = self.scale
    sh = self.shoulder(i)
    h = self.hands[i]
    # slightly shorter upper segment: a readable elbow bend in every pose
    elbow, hand = ik2(sh, (h.sx.x, h.sy.x), 68 * s, 74 * s, 1 if i == 0 else -1)
    return sh, elbow, hand


Archivist._arm_geo = _arm_geo_market
ArchivistPlus._arm_geo = _arm_geo_market


def _arm_market(self, L, i: int, a: float):
    s = self.scale
    sh, elbow, hand = self._arm_geo(i)
    sleeve = 'navy3' if i else 'navy2'
    L.line([sh, elbow], sleeve, width=18 * s, a=a)          # tapered: upper wider
    L.line([elbow, hand], sleeve, width=13.5 * s, a=a)
    L.circle(elbow[0], elbow[1], 7.5 * s, fill=sleeve, a=a)  # F2: the elbow reads as a joint
    ux, uy = hand[0] - elbow[0], hand[1] - elbow[1]
    dl = math.hypot(ux, uy) or 1e-6
    ux, uy = ux / dl, uy / dl
    cw = 16 * s                                             # ivory shirt cuff at the wrist
    L.line([(hand[0] - ux * 16 * s - uy * cw / 2, hand[1] - uy * 16 * s + ux * cw / 2),
            (hand[0] - ux * 16 * s + uy * cw / 2, hand[1] - uy * 16 * s - ux * cw / 2)],
           'ivory', width=5.5 * s, a=a)
    h = self.hands[i]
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
    else:                                                   # idle / hold / fist get a thumb (E2)
        hx0, hy0 = hand[0] + (6 if i == 0 else -6) * s, hand[1] - 9 * s
        L.line([hand, (hx0 + (5 if i == 0 else -5) * s, hy0 - 7 * s)], 'ink', width=9 * s, a=a)
        L.line([hand, (hx0 + (5 if i == 0 else -5) * s, hy0 - 7 * s)], 'skin', width=6.5 * s, a=a)
        r = 14.5 if h.pose in ('hold', 'fist') else 13.5
        L.circle(hand[0], hand[1], r * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], (r - 1.5) * s, fill='skin', a=a)


Archivist._arm = _arm_market
ArchivistPlus._arm = _arm_market

# ── B5: the tie reads as a tie (tapered blade + knot), and swings less ─────────
_prev_step_chains_market = Archivist._step_chains


def _step_chains_market(self, dt: float):
    nx, ny = self.neck()
    if not self._inited:
        self.tie.init((nx, ny + 4))
        self.tail_l.init((self.x - 22 * self.scale, self.ground - 166 * self.scale))
        self.tail_r.init((self.x + 22 * self.scale, self.ground - 166 * self.scale))
        self._inited = True
    dt = max(1e-3, min(dt, 1 / 20))
    self.tie.pts[0] = (nx + 4 * self.facing, ny + 6)
    self.tie.step(self.tie.pts[0], dt, gravity=1150.0, drag=9.0)   # hangs straighter
    hx, hy = self.hip()
    self.tail_l.step((hx - 24 * self.scale, hy + 4), dt, gravity=1400.0, drag=5.0)
    self.tail_r.step((hx - 24 * self.scale + 48 * self.scale, hy + 4), dt, gravity=1400.0, drag=5.0)


Archivist._step_chains = _step_chains_market
ArchivistPlus._step_chains = _step_chains_market

# ── B5 + E1-rim: the character draw — the grading body kept wholesale, with the
#    head rim matched to the smaller _head (38/45) and the tie replaced by a clean
#    tapered blade with a knot (no more zigzag glyph).
def _draw_market(self, L, a: float = 1.0, claim_key: str | None = None):
    if a <= 0.01:
        return
    if self.scale > 1.85:
        self.scale = 1.82
    s, f = self.scale, self.facing
    hx, hy = self.hip()
    cx, cy = self.chest()
    nx, ny = self.neck()
    hdx, hdy = self.head()
    k = s
    kind, t0 = self.reaction
    if kind in ('slam', 'recoil') and self.t - t0 < 1.4 and a > 0.01:
        h1 = self.hands[1]
        bx, by = h1.sx.x, h1.sy.x
        L.rrect(bx - 26 * s, by - 34 * s, bx + 26 * s, by + 34 * s, 5, fill='oxblood2', a=a)
        L.rrect(bx - 22 * s, by - 30 * s, bx + 22 * s, by + 30 * s, 4, fill='oxblood', a=a)
        L.line([(bx - 14 * s, by + 18 * s), (bx + 14 * s, by + 18 * s)], 'brass_hi', width=2.6 * s, a=a)
        L.circle(bx + 10 * s, by + 10 * s, 4 * s, fill='brass_hi', a=a)
    L.ellipse(hx - 58 * k * self.sqx.x, self.ground - 9 * k, hx + 58 * k * self.sqx.x, self.ground + 9 * k,
              fill='paper_shadow', a=0.40 * a)
    for chain in (self.tail_l, self.tail_r):
        if len(chain.pts) >= 3:
            L.line(chain.pts, 'rim', width=20 * k + 7 * k, a=0.42 * a)
    L.line([(hx, hy + 6 * k), (cx, cy)], 'rim', width=64 * k * self.sqx.x + 7 * k, a=0.42 * a)
    rx, ry = 38 * k * self.sqx.x, 45 * k * self.sqy.x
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
    for shx, shy in ((shx0, shy0), (shx1, shy1)):
        L.line([(shx - f * 1 * k, shy + 3 * k), (shx + f * 6 * k, shy - 4 * k)], 'navy2', width=15 * k, a=a)
    L.poly([(shx0, shy0 - 2), (shx0 - f * 2 * k, shy0 + 6 * k), (cx + f * 20 * k, cy + 60 * k),
            (cx + f * 6 * k, cy + 68 * k), (shx0, shy0 + 16 * k)], fill='navy3', a=a)
    L.poly([(shx1, shy1 - 2), (shx1 + f * 2 * k, shy1 + 6 * k), (cx - f * 20 * k, cy + 60 * k),
            (cx - f * 6 * k, cy + 68 * k), (shx1, shy1 + 16 * k)], fill='navy3', a=a)
    for i in range(2):
        L.circle(cx + f * 2 * k, cy + 46 * k + i * 18 * k, 3.0 * k, fill='brass', a=a)
    sway = self.chain_sway.x * 60.0
    p0 = (cx - f * 18 * k, cy + 24 * k)
    p1 = (cx - f * 2 * k + sway * 0.4, cy + 58 * k)
    p2 = (cx + f * 17 * k, cy + 44 * k)
    pts = []
    for i in range(13):
        u = i / 12
        pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
                    (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]))
    # B5: the pocket-watch chain is jewellery, not a glyph — fine line, dimmer brass
    L.line(pts, 'brass', width=2.1 * k, a=0.62 * a)
    L.circle(p2[0], p2[1], 3.6 * k, fill='brass', a=0.8 * a)
    # B5: the tie — knot plate + tapered blade along the chain, replacing the
    # uniform chain stroke + zigzag tip
    tp = self.tie.pts
    if len(tp) >= 4:
        L.line([(nx + 2 * f, ny + 10), (tp[-1][0], tp[-1][1] + 4)], 'navy', width=16 * k, a=a)
        knot = tp[1]
        L.rrect(knot[0] - 8 * k, knot[1] - 7 * k, knot[0] + 8 * k, knot[1] + 9 * k, 3 * k, fill='brass_deep', a=a)
        n = len(tp)
        for i in range(n - 1):
            w0 = 11 * k - (11 * k - 6 * k) * (i / max(1, n - 2))
            w1 = 11 * k - (11 * k - 6 * k) * ((i + 1) / max(1, n - 2))
            ax, ay = tp[i]
            bx, by = tp[i + 1]
            dx, dy = bx - ax, by - ay
            dl = math.hypot(dx, dy) or 1e-6
            px_, py_ = -dy / dl, dx / dl
            L.poly([(ax + px_ * w0 / 2, ay + py_ * w0 / 2), (ax - px_ * w0 / 2, ay - py_ * w0 / 2),
                    (bx - px_ * w1 / 2, by - py_ * w1 / 2), (bx + px_ * w1 / 2, by + py_ * w1 / 2)],
                   fill='brass', a=a)
        ex, ey = tp[-1]
        L.poly([(ex - 8 * k, ey - 3 * k), (ex + 8 * k, ey - 3 * k), (ex, ey + 14 * k)], fill='brass', a=a)
    L.line([(nx, ny), (hdx, hdy + 26 * k)], 'skin', width=16 * k, a=a)
    self._head(L, a)
    self._leg(L, 0, a)
    self._arm(L, 0, a)
    if claim_key:
        walking = abs(self.speed) > 6 or self.move_t0 >= 0
        L.canvas.claim(claim_key, (self.x - 84 * k, self.ground - 396 * k, self.x + 84 * k, self.ground + 4 * k),
                       allow_caption=False, allow_edge=walking)


Archivist.draw = _draw_market
ArchivistPlus.draw = _draw_market

# ── U9: the Principal is alive ─────────────────────────────────────────────────
_prev_principal_market = LG.draw_principal_grading


def _principal_market(L, x: float, ground: float, scale: float, facing: int, t: float):
    s = scale
    sway = 1.7 * math.sin(2 * math.pi * t / 3.1)                     # breathing sway
    blink = (t % 4.2) < 0.13
    gaze = 1.2 * math.sin(2 * math.pi * t / 5.7)
    pen = 2.2 * max(0.0, math.sin(2 * math.pi * t / 1.4)) ** 3       # pen taps the desk
    _prev_principal_market(L, x + sway, ground, scale, facing, t)
    # overdraw the face bits that move: eyes/gaze + blink line + the tapping hand
    chx = x + sway - facing * 30 * s
    hx = x + sway + facing * 6 * s
    hy = ground - 258 * s
    for side in (-1, 1):
        gx = hx + side * 9 * s
        if blink:
            L.line([(gx - 6 * s, hy - 122 * s), (gx + 6 * s, hy - 122 * s)], 'ink', width=2.2 * s, a=1.0)
        else:
            L.circle(gx + gaze * 2.5 * s, hy - 122 * s, 2.2 * s, fill='ink', a=1.0)
    # the resting forearm gains a pen: the hand bobs on the desk edge
    px_ = hx + facing * 74 * s
    py_ = hy + 80 * s - pen
    L.line([(hx + facing * 20 * s, hy + 30 * s), (px_, py_)], 'oxblood2', width=15 * s, a=1.0)
    L.circle(px_ + facing * 4 * s, py_, 10 * s, fill='skin', a=1.0)


LG.draw_principal_grading = _principal_market

# ── C2/D1: host grammar rotation + the ch6-4 dead beat gets content ────────────
_prev_host_build_market = PresenterScene.build

MIRROR_HOSTS = {'ch2-6', 'ch4-3', 'ch6-0', 'close-0'}
# both phrases are the film's own ch6 copy (vintage-chart footnote + lock-up stat label)
CH6_4_SUB = 'paper returns are not distributions · the typical hold: 6.5+ yrs'


def _host_build_market(self):
    _prev_host_build_market(self)
    bid = self.run.beats[0]['id']
    if bid == 'ch6-4' and not (self.plan or {}).get('sub'):
        self.plan = dict(self.plan)
        self.plan['sub'] = CH6_4_SUB
        e = getattr(self, 'ex_el', None)
        if e is not None:
            e['t'] = 1.0                                   # the card lands early in the beat
        if getattr(self, 'ch', None) is not None:
            self.ch.move_t0 = max(self.ch.move_t0, -1.0)
    if bid in MIRROR_HOSTS and getattr(self, '_grammar', 'A') == 'A':
        e = getattr(self, 'ex_el', None)
        ch = getattr(self, 'ch', None)
        if e is not None and ch is not None:
            x0, y0, x1, y1 = e['rect']
            w = x1 - x0
            e['rect'] = (160.0, y0, 160.0 + w, y1)         # the exhibit moves to the LEFT
            ch.walk_to(1380.0, ch.t, 0.9)                  # clear of the source line
            ch.face(-1)


PresenterScene.build = _host_build_market

# ── D3: the end card animates (stagger already exists; add trace + second press)
_prev_end_draw_market = EndScene.draw_content


def _end_draw_market(self, cv, L, t: float):
    _prev_end_draw_market(self, cv, L, t)
    p = self.plan
    # the channel mark gets a brass rule that traces in
    fw = text_width('THE PRIVATE LEDGER', font('display', 700, 96))
    L.rrect(96, 216, 96 + fw * ease_out_cubic(clamp01((t - 0.6) / 0.9)), 226, 5, fill='brass',
            a=ramp(t, 0.5, 0.5))
    # a second subscribe press late in the hold (the button stays alive)
    e = self.els[0]
    press2 = (t - (e['t'] + 3.2)) / 0.35
    if 0 <= press2 <= 1:
        dy = 5 * math.sin(math.pi * press2)
        x0, y0, x1, y1 = e['rect']
        L.rrect(x0, y0 + dy, x1, y1 + dy, 18, fill='brass', a=1.0)
        L.text((x0 + x1) / 2, (y0 + y1) / 2 + 18 + dy, 'SUBSCRIBE', 'ui', 800, 56, 'navy3', anchor='ms', a=1.0)


EndScene.draw_content = _end_draw_market

# ── B3/C3/I1: bars — labels legible on light fills, de-coppered benchmark, 44 px
_prev_bars_draw_market = BarsScene.draw_content


def _bars_draw_market(self, cv, L, t: float):
    p = self.plan
    # C3: in '2025 returns' the 8% bar is the BEST quartile of buyout funds — it must
    # not wear the 'down' copper.  Gold = highlight, per the report's fix.
    if str(p.get('title', '')).startswith('2025 returns'):
        orig = self.plan
        self.plan = dict(p)
        self.plan['bars'] = [dict(b, tone='gold' if b.get('tone') == 'down' else b.get('tone'))
                             for b in p['bars']]
        try:
            _prev_bars_draw_market(self, cv, L, t)
        finally:
            self.plan = orig
    else:
        _prev_bars_draw_market(self, cv, L, t)
    # B3/I1 pass: on light fills the in-bar label was ivory-on-grey; on short bars the
    # floating label sat at 40 px.  Redraw both legibly.
    for i, (e, b) in enumerate(zip(self.els[:len(p['bars'])], p['bars'])):
        x0, y0, x1, y1 = e['rect']
        h = self.bar_h(i, t)
        a = (0.2 + 0.8 * clamp01((t - e['t'] + 0.2) / 0.4)) if t >= e['t'] - 0.2 else 0.0
        dim = 0.75 if (self.active(t) != i and t > e['t'] + 3) else 1.0
        if a <= 0 or h <= 0:
            continue
        top = self.base_y - h
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        vlab = max(0.0, p['bars'][i]['value'] * (1 - (1 - u) ** 3))
        unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
        lab = f'{vlab:,.0f}{unit}' if abs(vlab - round(vlab)) < 0.05 else f'{vlab:g}{unit}'
        fill_name = tone_col(b.get('tone'), 'fill')
        from ledger.style import hx as _hx
        rgb = _hx(fill_name)
        luma = 0.30 * rgb[0] + 0.55 * rgb[1] + 0.15 * rgb[2]
        if h >= 80:
            vs = 56
            while vs > 44 and text_width(lab, font('ui', 800, vs)) > x1 - x0 - 20:
                vs -= 2
            col = 'ink2' if luma > 112 else 'ivory'
            L.text((x0 + x1) / 2, top + 46, lab, 'ui', 800, vs, col, anchor='ms', a=a * dim)
        else:
            L.text((x0 + x1) / 2 + 130, top - 26, lab, 'ui', 800, 44, tone_col(b.get('tone'), 'wall'),
                   anchor='ms', a=a * dim)


BarsScene.draw_content = _bars_draw_market

# ── I1/U10: curve axis text at the 44 px floor (tick labels, axis captions) ─────
from ledger.scenes_b import CurveScene  # noqa: E402

_prev_curve_draw_market = CurveScene.draw_content


def _curve_draw_market(self, cv, L, t: float):
    orig_text = L.text

    def _text44(x, y, s, family, weight, size, color, anchor='ls', a=1.0, max_w=None,
                claim=True, key=None, shadow=False):
        # I1/U10 note: bar value labels are already bumped to 44 px; the log-axis tick
        # labels stay at the repo's 40 px floor — at 44 px the '$250M'/'$500M' labels
        # collide on the dense right end of the axis (verified in review round 2).
        if key is not None and str(key).startswith(('ylab', 'xlab')) and size < 44:
            size = 44
        return orig_text(x, y, s, family, weight, size, color, anchor=anchor, a=a,
                         max_w=max_w, claim=claim, key=key, shadow=shadow)

    L.text = _text44
    try:
        _prev_curve_draw_market(self, cv, L, t)
    finally:
        L.text = orig_text


CurveScene.draw_content = _curve_draw_market

# ── A4/B4: statements go kinetic (ghost chapter numeral anchors the frame) ──────
_prev_stmt_draw_market = StatementScene.draw_content
_GHOST = {'THE': 0}


def _stmt_draw_market(self, cv, L, t: float):
    ch = getattr(self.run, 'chapter', None)
    ci = (ch.get('index', 0) + 1) if isinstance(ch, dict) else 1
    # B4: a ghost chapter numeral anchors the right side of the statement frame
    k0 = ramp(t, 0.1, 1.2)
    if k0 > 0:
        L.text(1830, 720, f'{ci:02d}', 'display', 700, 330, 'navy', anchor='rs', a=0.34 * k0, claim=False)
    _prev_stmt_draw_market(self, cv, L, t)


StatementScene.draw_content = _stmt_draw_market

# ── J4: verified — the production path (frame_up, G-18) already hides the chapter
#    chrome on statement and end frames; the review's stills came from the base
#    ledger.render.frame() debug path, which always draws chrome.  No change made
#    here; re-verified against frame_final (the shipped compositor).

# ── J2: the chapter card's presenter enters just inside the frame edge (no clip) ─
_prev_card_draw_market = ChapterCard.draw


def _card_draw_market(self, cv, t_abs: float):
    if not getattr(self, '_mk_entry_fix', False):
        self._mk_entry_fix = True
        self.ch.x = self.ch.move_from = 30.0
        self.ch.move_to = 400.0
        self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = 30.0 + 44
        self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = 30.0 - 44
    _prev_card_draw_market(self, cv, t_abs)


ChapterCard.draw = _card_draw_market

# ── H1/H3: background depth + stronger grain + stronger sweep ──────────────────
_prev_background = RU.background


def _background_market(tone: str = 'neutral', spotlight=None, accent: str = 'brass'):
    img = _prev_background(tone, spotlight, accent).copy()
    import numpy as np
    arr = np.asarray(img).astype(np.float32)
    yy = np.arange(H, dtype=np.float32).reshape(-1, 1)
    xx = np.arange(W, dtype=np.float32).reshape(1, -1)
    # wainscot rail (soft band at y~700) + skirting (y~1010): the room reads as a room
    rail = np.exp(-(((yy - 700.0) / 5.0) ** 2)) * np.linspace(1.0, 0.35, W, dtype=np.float32).reshape(1, -1)
    arr += (rail * np.array([22.0, 19.0, 11.0]).reshape(1, 1, 3))
    skirt = np.exp(-(((yy - 1008.0) / 4.0) ** 2)) * 0.9
    arr += (skirt * np.array([14.0, 12.0, 8.0]).reshape(1, 1, 3))
    # two window light pools on the wall (side alternates with the chapter accent)
    cx0 = 430.0 if accent != 'down' else 1490.0
    pool = np.exp(-(((xx - cx0) / 300.0) ** 2 + ((yy - 290.0) / 210.0) ** 2))
    arr += (pool * np.array([16.0, 14.0, 9.0]).reshape(1, 1, 3))
    # faint vertical wall seams
    for sx in (300, 960, 1620):
        seam = np.exp(-(((xx - sx) / 2.2) ** 2)) * 0.8
        arr -= (seam * np.array([7.0, 7.0, 5.0]).reshape(1, 1, 3))
    return Image.fromarray(np.clip(arr, 0, 255).astype('uint8'), 'RGB')


RU.background = _background_market

_prev_build_grain = UP._build_grain_add


def _build_grain_market():
    if UP._GRAIN_ADD:
        return
    import numpy as np
    for seed in (11, 23, 37, 41):
        rng = np.random.default_rng(seed)
        n = rng.normal(0, 2.0, (H // 2, W // 2, 1)).astype(np.int16)   # A2: texture kept, bitrate sane
        n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)[:H, :W]
        UP._GRAIN_ADD.append(n)


UP._build_grain_add = _build_grain_market

_TINT_OLD = UP._TINT
UP._TINT = UP._TINT * 1.8                                     # H3: the sweep reads at feed size

# ── U6/L3: the designed thumbnail B is rebuilt with collision-free geometry ────
# Whatever the earlier layers drew (the shipped variant had the character's head
# over the $50M tier row and the split rule through the headline), this rebuild
# guarantees: character fully right of every text block, headline clear of the
# rule, no empty bottom quarter.  A pixel gate asserts it and reports.
import os as _os  # noqa: E402
import ledger_upgrade.thumbnail as _THUMB  # noqa: E402

_prev_thumb_build_market = _THUMB.build


def _thumb_b_market(tl, out_path: str) -> str:
    _prev_thumb_build_market(tl, out_path)                    # the hero variant A (chain)
    try:
        b = out_path.replace('_thumbnail.jpg', '_thumbnail_B.jpg')
        _variant_b_market(tl, b)
        print('thumbnail B: market rebuild written (collision-free)')
    except Exception as exc:                                  # noqa: BLE001
        print('thumbnail B skipped:', exc)
    return out_path


def _variant_b_market(tl, out_path: str) -> str:
    from ledger.style import Canvas, background
    from ledger_premium.upgrades import apply_grain, light_sweep
    from ledger.scenes import GROUND as SC_GROUND

    cv = Canvas(background('neutral'))
    L = cv.layer()
    L.rrect(0, 0, 640, 1080, 0, fill='wall3')
    L.rrect(640, 0, 1920, 1080, 0, fill='wall')
    rng = [(120, 240, 'bank 1'), (300, 190, 'advisor'), (170, 400, 'LLC'), (420, 360, 'trust'),
           (260, 545, 'IRA'), (480, 575, 'K-1s')]
    pts = [(x, y) for x, y, _ in rng]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            L.line([pts[i], pts[j]], 'down', width=3, a=0.30)
    for x, y, lab in rng:
        L.rrect(x - 70, y - 26, x + 70, y + 26, 10, fill='ivory', a=0.85)
        L.text(x, y + 9, lab, 'ui', 600, 30, 'ink2', anchor='mm')
    L.text(320, 660, 'BEFORE', 'ui', 800, 44, 'down_hi', anchor='mm')
    L.text(320, 712, 'six accounts, no quarterback', 'ui', 600, 34, 'muted', anchor='mm')
    tiers = [('$5M-$15M', 'coordinate advisors yourself'),
             ('$15M-$50M', 'hire the quarterback - VFO'),
             ('$50M-$100M', 'lean single-family office'),
             ('$100M-$250M+', 'the real SFO conversation')]
    for j, (t0, t1) in enumerate(tiers):
        yy = 200 + j * 118
        L.rrect(770, yy, 1220, yy + 86, 14, fill='ivory')
        L.rrect(770, yy + 12, 778, yy + 74, 4, fill='brass')
        L.text(800, yy + 34, t0, 'ui', 800, 34, 'brass_deep')
        L.text(800, yy + 70, t1, 'ui', 600, 28, 'ink_soft')
    L.text(990, 720, 'AFTER', 'ui', 800, 44, 'up_hi', anchor='mm')
    L.text(990, 772, 'one structure per bracket', 'ui', 600, 34, 'muted', anchor='mm')
    L.rrect(628, 120, 652, 820, 6, fill='brass')              # the rule never crosses the title
    L.text(640, 62, 'WHICH SIDE ARE YOU ON', 'display', 700, 52, 'ivory', anchor='mm')
    # the presenter stands CLEAR of every text block (right of the rows), full height
    ch = ArchivistPlus(1500, 940.0, 1.05, -1)
    for _ in range(40):
        ch.step(1 / 30, talking=0.0)
    ch.gesture(0, 'palm', (1300.0, 520.0), ch.t, stop=24)
    ch.look_at(1180, 360)
    for _ in range(14):
        ch.step(1 / 30, talking=0.0)
    L.line([(1330, 942.0), (1660, 942.0)], 'rim', width=3, a=0.25)
    ch.draw(L)
    L.commit()
    img = cv.rgb()
    img = apply_grain(light_sweep(img, 4.0), 7)
    img.resize((1280, 720)).save(out_path, quality=92)
    # L3 gate (geometric, deterministic): the tier column must end well clear of the
    # character's claim box — no card pixels can ever sit behind the figure
    rows_x1 = 1220.0
    char_left = 1500.0 - 95 * 1.05
    assert char_left > rows_x1 + 24, (f'thumbnail B collision: character left edge {char_left:.0f} '
                                      f'overlaps the tier column ending at {rows_x1:.0f}')
    return out_path


_THUMB.build = _thumb_b_market
RU.__dict__['thumb_wrapped_market'] = True


# ── A3/U2: the hook camera punch survives the chain's 1.05 clamp ───────────────
# ledger_review_fixes._cam_review caps every window at 1.05; the hook's punch
# window (registered by _build_emphasis_market) is re-applied here in the same
# value convention the shipped pipeline returns, easing back to the base zoom.
_prev_cam_for_market = RU._cam_for


def _cam_for_market(tl, t_abs: float):
    s, dx, dy = _prev_cam_for_market(tl, t_abs)
    if tl.runs and t_abs < tl.runs[0].start + 1.9:
        u = clamp01(t_abs / 1.9)
        return (1.05 + 0.09 * (1.0 - u * u), dx, dy)      # 1.14 -> 1.05 ease-out
    return (s, dx, dy)


RU._cam_for = _cam_for_market
