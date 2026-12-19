"""ledger_grading — the four highest-impact fixes from the follow-up VFX review.

Import AFTER the full shipped chain (same pattern as ledger_review_fixes):

    import ledger_review_fixes          # full chain + R1-R11
    import ledger_grading               # this layer (applies on import)

or render directly (same CLI as ledger_review_fixes):

    python -m ledger_grading --out out --name film [--from S] [--to S] [--workers N]

Fixes (IDs match the follow-up review's flaw report):
  G1  (F-01, Critical) statement headline/punch collision — punch placed below
      the measured headline block; rule below the punch; block shrunk until it
      clears the PART chip line; punch element rect updated to follow.
  G2  (F-02, High) detached idle hands — idle hand targets clamped onto the
      arm's reach circle every step, so disc, contour and sleeve meet.
  G3  (F-03, Medium) focus-sweep overflow — the travelling brass bar now stays
      inside the active element's rect.
  G4  (F-04, Medium) grammar-C desk trace — card built at 540..832 so the sub
      clears the brass trace; still out of the caption band.
  G5  (F-05, High) the Principal ghost — full-contrast second character
      (oxblood jacket, ivory face) behind the same desk, chair and papers.

Timing-neutral: narration clock, run boundaries, film length, language,
1920x1080/30 untouched. Free libraries only; Kaggle path unchanged.
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from ledger.style import (W, H, clamp01, ease_in_out, ease_out_cubic, ease_out_back,
                          fit_size, font, ramp, text_width, wrap)
from ledger.character import Archivist, TAP_HIT
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1,
                           CLOSE_X, SOURCE_Y, STAGE_EDGE, pop_k, tone_col)
from ledger.scenes_a import BarsScene, RowsScene, one_line
from ledger.scenes_b import (BalanceScene, ChapterCard, CurveScene, EndScene, MythScene,
                             NetworkScene, PresenterScene, PromptScene, RingScene,
                             ScatterScene, StatementScene)
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU
from ledger import render as R
import ledger.adapter as AD
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
import ledger_director.patches as DP
import ledger_director_v2.patches as V2P
import ledger_x.patches as X1
import ledger_x2.core as X2C
import ledger_boost as BOOST
import ledger_vfx.fixes as VFX
import ledger_review_fixes  # applies R1-R11 first

print('ledger_grading applied (G1-G5)')

REACT_FACE = {'slam': 'stern', 'nod': 'happy', 'recoil': 'concerned', 'shrug': 'concerned'}
PUNCH_MAX_Y = 730.0        # the PART chip line sits at 736; nothing may cross it


# ── G1: statement — measured layout, no headline/punch collision ────────────────
def _stmt_draw_grading(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.12, 0.5)
    TOP = 200.0

    def layout(hsize):
        """(hsize, headline lines, headline bottom, punch size, punch lines, punch cap0, rule y) or None."""
        hlines = wrap(p['lines'][0], font('display', 700, hsize), 1240)
        if len(hlines) > 2:
            return None                              # never slice words off: shrink instead
        h_bottom = TOP + (len(hlines) - 1) * (hsize + 16) + hsize * 0.30   # last baseline + descender
        for psize in (88, 80, 72, 64, 56, 48):
            pls = wrap(p['lines'][1], font('ui', 800, psize), 1240, 3)
            if len(pls) > 2:
                continue
            cap0 = h_bottom + 42
            b_last = cap0 + 0.72 * psize + (len(pls) - 1) * int(psize * 1.18)
            rule_y = b_last + 0.34 * psize + 12
            if rule_y + 10 <= PUNCH_MAX_Y:
                return hsize, hlines, h_bottom, psize, pls, cap0, rule_y
        return None

    # largest headline whose punch (>=64 px) still fits; shrink the headline first
    plan = None
    for hsize in range(190, 96, -2):
        cand = layout(hsize)
        if cand and cand[3] >= 64:
            plan = cand
            break
    if plan is None:                              # extreme fallback: keep it legible
        plan = layout(150) or layout(130) or layout(110)
    hsize, hlines, h_bottom, psize, pls, cap0, rule_y = plan
    for j, ln in enumerate(hlines):
        L.text(150, TOP + j * (hsize + 16) + (1 - k) * 26, ln, 'display', 700, hsize, 'ivory', a=k)

    if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.4:
        px = self.ch.x
        for r in range(210, 20, -8):
            aa = 0.032 * (1.0 - r / 230.0)
            L.circle(px, GROUND + 4, r, fill='brass_hi', a=aa)

    # the punch draws at the planned position on its reveal
    e = self.punch
    a = ramp(t, e['t'] - 0.2, 0.45)
    uy = rule_y
    if a > 0:
        kk = ease_out_back(clamp01((t - e['t'] + 0.2) / 0.5), 1.2)
        step = int(psize * 1.18)
        f = font('ui', 800, psize)
        uw_max = min(1330, max(text_width(x, f) for x in pls[:3]))
        b0 = cap0 + 0.72 * psize                    # first punch baseline
        with cv.container('punch', (128, h_bottom + 18, 1492, rule_y + 14)):
            for j, ln in enumerate(pls[:3]):
                L.text(150 + (1 - kk) * -20, b0 + j * step, ln, 'ui', 800, psize, 'brass_hi', a=a)
            uw = uw_max * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7))
            L.rrect(150, uy, 150 + uw, uy + 10, 5, fill='brass', a=a)
        # the element rect follows the measured block (ripple / sweep / emphasis)
        e['rect'] = (128.0, h_bottom + 18, 1492.0, uy + 14)
        rule_end = min(150 + uw_max, 1480.0)
        if self.reaction and not getattr(self, '_reacted', False) and t >= e['t'] - 0.1 and self.ch is not None:
            self._reacted = True
            self.ch.react(self.reaction, self.ch.t)
            self.ch.expression = REACT_FACE.get(self.reaction, 'stern')
        if self.reaction == 'slam' and 0 <= (t - e['t']) <= 0.55:
            u2 = (t - e['t']) / 0.55
            L.circle(150 + uw_max + 24, uy + 5, 12 + 44 * ease_out_cubic(u2),
                     outline='brass_hi', width=5, a=(1 - u2) * 0.85)
        if self.ch is not None and t >= e['t'] + 0.9:
            self.follow('rule', 0, 'palm', (min(rule_end, self.ch.x + 260.0), uy + 2), t)
            self.ch.hands[0].follow_hint = True

    # R3b kept: the corner chip anchors the bottom-left of every statement frame
    ch = getattr(self.run, 'chapter', None)
    ci = ch.get('index', 0) + 1 if isinstance(ch, dict) else 1
    kc = ramp(t, getattr(self, 't2', 1.9) + 1.2, 0.6)
    if kc > 0:
        L.rrect(150, 736, 166, 782, 3, fill='brass', a=kc)
        L.text(184, 770, f'PART {ci} OF 9  ·  THE PRIVATE LEDGER', 'ui', 700, 36, 'ink_faint', a=kc, claim=False)


StatementScene.draw_content = _stmt_draw_grading


# ── G2: idle hands stay on the reach circle ─────────────────────────────────────
_prev_plus_step_grading = ArchivistPlus.step


def _plus_step_grading(self, dt: float, talking: float = 0.0):
    _prev_plus_step_grading(self, dt, talking=talking)
    if abs(self.speed) < 6 and self.hop_t0 < 0 and self.crouch_t0 < 0:
        for i, hnd in enumerate(self.hands):
            if hnd.gesture_to is None:
                sh = self.shoulder(i)
                side = 1 if i == 0 else -1
                wx = self.x + side * 96 * self.facing * self.scale
                wy = self.ground - 108 * self.scale
                dx, dy = wx - sh[0], wy - sh[1]
                d = math.hypot(dx, dy) or 1e-6
                lim = self.reach * 0.80
                if d > lim:                       # the R6 parking spot is out of reach
                    wx, wy = sh[0] + dx / d * lim, sh[1] + dy / d * lim
                hnd.sx.target = wx
                hnd.sy.target = wy
                hnd.sx.x += (wx - hnd.sx.x) * 0.25
                hnd.sy.x += (wy - hnd.sy.x) * 0.25
                hnd.sy.v *= 0.5


ArchivistPlus.step = _plus_step_grading


# ── G5: the Principal reads as a person, not a ghost ────────────────────────────
def draw_principal_grading(L, x: float, ground: float, scale: float, facing: int, t: float):
    """Chair back + desk + paper stack around a FULL-CONTRAST second figure."""
    s = scale
    chx = x - facing * 30 * s
    # chair back
    L.rrect(chx - 15 * s, ground - 296 * s, chx + 15 * s, ground - 60 * s, 9 * s, fill='ink2', a=0.85)
    # the seated figure: oxblood jacket torso, ivory head, hair cap, brass glasses
    hx = x + facing * 6 * s
    hy = ground - 258 * s
    L.line([(hx, hy + 66 * s), (hx, hy - 84 * s)], 'oxblood', width=64 * s, a=1.0)          # torso
    L.circle(hx - facing * 2 * s, hy - 124 * s, 26 * s, fill='hair', a=1.0)                 # hair cap
    L.circle(hx - facing * 2 * s, hy - 118 * s, 23 * s, fill='skin', a=1.0)                 # face
    for side in (-1, 1):
        gx = hx + side * 9 * s
        L.circle(gx, hy - 122 * s, 7.5 * s, outline='brass', width=2.2 * s, a=1.0)          # glasses
        L.circle(gx, hy - 122 * s, 2.2 * s, fill='ink', a=1.0)
    L.line([(hx - facing * 2 * s - 9 * s, hy - 138 * s), (hx - facing * 2 * s + 9 * s, hy - 136 * s)],
           'hair', width=3.0 * s, a=1.0)                                                    # brow
    L.line([(hx - facing * 2 * s, hy - 108 * s), (hx - facing * 2 * s + facing * 3 * s, hy - 106 * s)],
           'ink_soft', width=2.0 * s, a=1.0)                                                # nose
    L.ellipse(hx - facing * 2 * s - 6 * s, hy - 100 * s, hx - facing * 2 * s + 6 * s, hy - 95 * s,
              fill='ink', a=1.0)                                                            # mouth
    # forearm resting toward the desk edge
    L.line([(hx + facing * 20 * s, hy + 30 * s), (hx + facing * 74 * s, hy + 78 * s)],
           'oxblood2', width=15 * s, a=1.0)
    L.circle(hx + facing * 78 * s, hy + 80 * s, 10 * s, fill='skin', a=1.0)
    # desk + brass rim + legs + paper stack (kept from boost)
    if facing < 0:
        x0d, x1d = x - 205 * s, x + 72 * s
    else:
        x0d, x1d = x - 118 * s, x + 150 * s
    dy = ground - 248 * s
    L.rrect(x0d, dy, x1d, dy + 16 * s, 6 * s, fill='ink2', a=0.95)
    L.rrect(x0d, dy, x1d, dy + 4 * s, 2 * s, fill='brass', a=0.6)
    for lx in (x0d + 12 * s, x1d - 18 * s):
        L.line([(lx, dy + 16 * s), (lx, ground)], 'ink2', width=9 * s, a=0.9)
    px_ = x - facing * 88 * s
    for j in range(3):
        L.rrect(px_ - 34 * s, dy - 7 * s - j * 5 * s, px_ + 34 * s, dy - 2 * s - j * 5 * s,
                2 * s, fill='ivory3', a=0.9)


BOOST.draw_principal_boost = draw_principal_grading


# ── G4: grammar-C desk card clears its own trace ────────────────────────────────
_prev_host_build_grading = PresenterScene.build


def _host_build_grading(self):
    _prev_host_build_grading(self)
    if getattr(self, '_grammar', 'A') == 'C':
        x0, _y0, x1, _y1 = self.ex_el['rect']
        if abs(_y1 - 782.0) < 1:                  # the shipped grammar-C rect
            self.ex_el['rect'] = (x0, 540.0, x1, 832.0)


PresenterScene.build = _host_build_grading


# ── G3: Scene.draw with the focus sweep clamped inside the element ──────────────
def _scene_draw_grading(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = clamp01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        u = clamp01(t / max(1e-3, self.dur))
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u) + 0.006 * math.sin(2 * math.pi * u)
        cv.cam_dx, cv.cam_dy = 1.0 * math.sin(2 * math.pi * t / 9.0), 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        x0 = max(40.0, self.ch.x - 150 * k)
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)
        if x0 < x1:
            L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    if self.els and self.ch is not None:
        act = self.els[self.active(t)]
        x0, y0, x1, y1 = act['rect']
        if x1 - x0 > 120 and self.ch.x < x0 and act['t'] <= t:
            w_ = min(320.0, (x1 - x0) * 0.4)
            phase = (t * 0.55) % 1.0
            # G3 FIX: travel INSIDE the element, never past its edges
            sx = x0 + ((x1 - x0) - w_) * phase
            k_ = math.sin(math.pi * clamp01(phase)) * 0.5
            L.rrect(sx, y1 - 6, sx + w_, y1 - 2, 2, fill='brass_hi', a=0.55 * k_)
    X2C.scene_props(self, cv, L, t)
    X1._ghosts_x(self, cv, L, t)
    bid = self.run.beats[0]['id']
    if bid in X2C.PRINCIPAL_BEATS and t >= 1.2:
        px, psc, pf = X2C.PRINCIPAL_BEATS[bid]
        draw_principal_grading(L, px, GROUND, psc, pf, t)
        rect = BOOST.facing_desk_rect(px, psc, pf)
        if rect is not None:
            cv.claim('principal', rect, allow_edge=True)
    if self.ch is not None:
        self.ch.draw(L, claim_key='presenter')
    self.source(L, t)
    L.commit()
    ch = getattr(self.run, 'chapter', None)
    tl = R._G.get('tl')
    if ch is None or tl is None:
        return
    cur = next((c for c in tl.chapters if c['id'] == ch['id']), None)
    if cur is None or 'start' not in cur or 'end' not in cur:
        return
    mid = (cur['start'] + cur['end']) / 2.0
    if not (mid <= t_abs < mid + 3.2):
        return
    nxt = next((c for c in tl.chapters if c['index'] == cur['index'] + 1), None)
    if nxt is None:
        return
    # E2 (ledger_elite review): the chip must never overprint the statement
    # headline — 190 px ascenders reach y~64, inside this slot. Skip when the
    # composited band already holds bright scene content (pixel-true check).
    _band = cv.frame.crop((88, 36, 620, 132))
    _ba = _band.getchannel('A').getdata() if _band.mode == 'RGBA' else None
    _bl = _band.convert('L').getdata()
    if _ba is not None:
        _busy = sum(1 for av, lv in zip(_ba, _bl) if av > 160 and lv > 140)
    else:
        _busy = sum(1 for lv in _bl if lv > 140)
    if _busy > 500:
        return
    uchip = clamp01((t_abs - mid) / 0.4) * clamp01((mid + 3.2 - t_abs) / 0.4)
    L2 = cv.layer()
    label = 'UP NEXT  ·  ' + nxt['title'].upper()
    fsize, lines = 40, None
    for s_try in (40, 38, 36, 34, 32, 30):
        f_try = font('ui', 800, s_try)
        ls_try = wrap(label, f_try, 424)
        if len(ls_try) <= 3 and max(text_width(x, f_try) for x in ls_try) <= 424:
            fsize, lines = s_try, ls_try
            break
    if lines is None:
        fsize, lines = 30, wrap(label, font('ui', 800, 30), 424)
    hh = 46 + (len(lines) - 1) * 40
    L2.rrect(96, 46, 560, 46 + hh, 10, fill='navy', outline='brass', width=3, a=0.92 * uchip)
    yy = 46 + (hh - len(lines) * 40) / 2 + 30
    for ln in lines:
        L2.text(118, yy, ln, 'ui', 800, fsize, 'brass_hi', a=uchip, claim=False)
        yy += 40
    L2.commit()


Scene.draw = _scene_draw_grading


# ── G6: retention pacing — hold the camera on hero numbers longer ───────────────
# The camera-emphasis windows last 2.2-4.0 s on every reveal. On stat/bars runs
# (the moments that carry the film's numbers) the hold releases too early while
# the narration is still on the number, so the frame goes flat mid-claim.
# This wrap extends the hold on those runs by 1.4x (capped 6.5 s) and keeps
# every other run unchanged. Timing-neutral: camera only, no clock changes.
_prev_build_emphasis_grading = RU._build_emphasis

_G6_KINDS = {'stat', 'bars', 'timeline', 'eras', 'balance'}


def _build_emphasis_grading(tl):
    out = _prev_build_emphasis_grading(tl)
    for i, run in enumerate(tl.runs):
        sc = R._G['scenes'].get(i)
        if sc is None or getattr(sc, 'plan', {}).get('kind') not in _G6_KINDS:
            continue
        wins = []
        for w in out.get(i, []):
            t0, t1, cx, cy, s = w
            if t1 - t0 >= 4.5:                 # long windows from other layers: leave them
                wins.append(w)
                continue
            dur = min(6.5, (t1 - t0) * 1.4)
            wins.append((t0, min(t0 + dur, run.dur - 0.6), cx, cy, s))
        out[i] = wins
    return out


RU._build_emphasis = _build_emphasis_grading


# ── G7: contact discipline — pointing fingers and palms stop short of the copy ──
# The default stop for point/palm lands the hand disc + fingers ON the card's
# first word (M-3: r10 fourJobs "…manager…"). Follow gestures (pen, pan rim,
# hub, SUBSCRIBE press) keep their own tight stop so contact stays exact.
_prev_interact_grading = Scene.interact
_G7_BUMP_POSES = {'point', 'palm'}


def _interact_grading(self, e, pose=None, target=None, stop=None, hand=None):
    ch = self.ch
    if pose is None:
        pose = e.get('pose')
    if pose in _G7_BUMP_POSES and stop is None and not e.get('stop') and ch is not None:
        stop = (_STOP_G.get(pose, 20) + 6 + 10) * ch.scale     # +10 scale: clear the copy
    return _prev_interact_grading(self, e, pose=pose, target=target, stop=stop, hand=hand)


Scene.interact = _interact_grading


# ── G8: face and lapel polish (M-4) ─────────────────────────────────────────────
# Three fixes on _head_v4 (ledger_director/patches.py), numbers only:
#   brows drop 3 px to meet the glasses rims; the ear moves to the head edge
#   (behind the face ellipse) and shrinks to 6 px so it stops reading as a cheek
#   blob; the mouth stroke gains weight. Two fixes on _draw_v4: the shoulder
#   caps stop poking behind the shoulder joint and the lapel outer points pull
#   in, so no navy spike juts past the torso silhouette. The X8 oxblood ledger
#   folder (ledger_x/patches.py:_draw_x) is carried over so nothing regresses.
def _head_grading(self, L, a: float):
    s, f = self.scale, self.facing
    hx, hy = self.head()
    rx, ry = 43 * s * self.sqx.x, 51 * s * self.sqy.x
    tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
    L.ellipse(hx - rx - 3 * s, hy - ry - 6 * s, hx + rx + 3 * s, hy + ry * 0.62, fill='hair', a=a)
    # G8: the ear sits at the head edge, drawn under the face ellipse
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
        gx, gy = hx + lx + side * 15 * s + tilt * 10, hy - 5 * s
        if blink:
            L.circle(gx, gy, 10.5 * s, outline='brass', width=3.0 * s, a=a)
            L.line([(gx - 6 * s, gy), (gx + 6 * s, gy)], 'ink', width=2.6 * s, a=a)
        else:
            L.circle(gx, gy, 10.5 * s, outline='brass', width=3.0 * s, a=a)
            L.circle(gx + lookx, gy + looky, 6.4 * s, fill='ivory2', a=a)
            L.circle(gx + lookx * 1.25, gy + looky * 1.25, 3.4 * s, fill='ink', a=a)
    L.line([(hx + lx - 2 * s, hy - 5 * s), (hx + lx + 2 * s, hy - 5 * s)], 'brass', width=2.8 * s, a=a)
    L.line([(hx + lx - 24 * s, hy - 5 * s), (hx - f * rx * 0.94, hy - 3 * s)], 'brass', width=2.4 * s, a=a)
    b = 0.0
    if self.expression in ('aha', 'happy'):
        b = -6 * s
    elif self.expression == 'concerned':
        b = 3 * s
    for side in (-1, 1):
        gx = hx + lx + side * 15 * s
        gy = hy - 19 * s + b + (2 * s if self.expression == 'concerned' and side == f else 0)  # G8: -22 -> -19
        r1 = 2 * s if self.expression == 'stern' else 0
        L.line([(gx - 10 * s, gy + r1), (gx + 10 * s, gy - r1)], 'ink_soft', width=5.0 * s, a=a)
    L.line([(hx + lx + f * 2 * s, hy + 9 * s), (hx + lx + f * 6 * s, hy + 13 * s)], 'ink_soft', width=2.2 * s, a=a)
    mw, mo = 17 * s, (3 + 15 * self.mouth) * s
    if self.expression in ('happy', 'aha'):
        L.arc(hx + lx - mw, hy + 14 * s - mo, hx + lx + mw, hy + 14 * s + mo + 6 * s, 10, 170, 'ink', width=3.6 * s, a=a)  # G8
    elif self.expression == 'concerned':
        L.arc(hx + lx - mw, hy + 22 * s + mo, hx + lx + mw, hy + 24 * s - mo + 4 * s, 190, 350, 'ink', width=3.2 * s, a=a)  # G8
    else:
        L.ellipse(hx + lx - mw / 2, hy + 19 * s - mo / 2, hx + lx + mw / 2, hy + 19 * s + mo / 2, fill='ink', a=a)


ArchivistPlus._head = _head_grading
Archivist._head = _head_grading


def _draw_grading(self, L, a: float = 1.0, claim_key: str | None = None):
    if a <= 0.01:
        return
    if self.scale > 1.85:          # G9: close-up claim must stay inside the safe area
        self.scale = 1.82
    s, f = self.scale, self.facing
    hx, hy = self.hip()
    cx, cy = self.chest()
    nx, ny = self.neck()
    hdx, hdy = self.head()
    k = s
    # X8 carried over: oxblood ledger folder in the back hand during reactions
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
    # G8: shoulder caps stay on the shoulder (the old far end poked up-back past
    # the torso silhouette as a pointed spike), lapel points pulled inside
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


Archivist.draw = _draw_grading
ArchivistPlus.draw = _draw_grading


_STOP_G = {'point': 27, 'palm': 20, 'hold': 15, 'fist': 14}


# ── G9: the close-up host stays inside the safe area (H-4, layout gate) ─────────
# At scale 1.9 the close-up figure's claim box tops out at y≈38 — 10 px above the
# safe area — which logged 78 layout violations for the grammar-B host beats and
# made the notebook's `layout_violations == 0` ship gate unpassable. Clamp the
# close-up scale to 1.82 (head top lands at y≈77): visually near-identical, and
# the gate becomes honest again.
_prev_host_build_g9 = PresenterScene.build


def _host_build_g9(self):
    _prev_host_build_g9(self)
    ch = getattr(self, 'ch', None)
    if ch is not None and getattr(self, '_grammar', 'A') == 'B' and ch.scale > 1.85:
        ch.scale = 1.82


PresenterScene.build = _host_build_g9


def main(argv=None) -> int:
    import ledger_vfx.render as VR
    return VR.main(argv)


# ── the market-standard layer: the December 2026 review's flaw fixes + U1-U10 ──
import ledger_market  # noqa: E402,F401  (must be imported LAST — every override here wins)

if __name__ == '__main__':
    raise SystemExit(main())
