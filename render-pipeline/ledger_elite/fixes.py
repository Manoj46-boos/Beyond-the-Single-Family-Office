"""ledger_elite.fixes — E1 (ghost grammar), E2 (chip guard), E5 (pacing camera),
E6 (character finish). Import via ledger_elite AFTER the full chain."""
from __future__ import annotations

import math

import ledger_vfx.fixes as VFX          # final Scene.draw lives here (chip-free path)
import ledger_x.patches as X1           # X1._ghosts_x is the live ghost hook
import ledger_boost as BOOST            # curve-grammar ghost dots
from ledger.style import (PAL, SAFE, font, text_width, wrap, clamp01, ease_in_out, ramp)
from ledger.scenes import Scene, GROUND, STAGE_EDGE
from ledger.character import Archivist
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU

# ── E1: whisper plates — structure preview with NO text and NO fill ────────────
# The shipped grammar (ledger_vfx.fixes._ghosts_vfx) draws an ivory plate at 24%
# alpha + a dim sans label for every not-yet-revealed element. The real element
# then reveals with a serif title at a DIFFERENT position, so every reveal
# crosses two texts for ~0.2 s and the whole pre-reveal state reads as unfinished
# gray cards. The whisper plate keeps the structural preview (the viewer sees
# where the next exhibit lands) with none of the collision surface: a hairline
# rim outline, a small brass index dot, no fill, no duplicate label.
def _ghosts_elite(self, cv, L, t: float):
    kind = self.plan.get('kind')
    if kind == 'curve':
        BOOST._ghosts_boost(self, cv, L, t)      # dot+label grammar is clean; keep it
        return
    if kind in ('grid', 'timeline', 'network', 'scatter', 'bars', 'zones', 'stat',
                'balance', 'prompt', 'versus', 'rows'):
        for e in self.els:
            if e['t'] <= t:
                continue
            x0, y0, x1, y1 = e['rect']
            x0, y0 = max(x0, SAFE[0] + 4), max(y0, SAFE[1] + 4)
            x1, y1 = min(x1, SAFE[2] - 4), min(y1, SAFE[3] - 4)
            if x1 - x0 < 60 or y1 - y0 < 44:
                continue
            breath = 0.26 + 0.05 * math.sin(t * 1.6 + x0 * 0.01)
            L.rrect(x0, y0, x1, y1, 14, outline='rim', width=2, a=breath)   # hairline only
            L.circle(x0 + 18, y0 + 18, 4, fill='brass', a=breath * 1.6)     # the reserved slot
        return
    BOOST._ghosts_boost(self, cv, L, t)


X1._ghosts_x = _ghosts_elite

# ── E2: UP NEXT chip guard — applied in place ────────────────────────────────
# The chip lives inside two nested Scene.draw layers (ledger_x2.core S5 chip and
# ledger_final.scenes_up U-06c chip); both now carry a pixel-occupancy guard
# added in place: when the composited top band already holds bright scene
# content (statement headlines), the chip skips that frame instead of
# overprinting the glyphs. See the edits in those two files.

# ── E5: retention camera — a re-stage punch at the midpoint of every long run ──
# Long holds (>26 s) get a 3 s 1.05x re-stage punch centred on the run midpoint
# (the moment where attention dips), in addition to the shipped per-beat punches.
_prev_build_emp = None
try:
    import ledger_apex as APEX
    _prev_build_emp = APEX._build_emp_apex
except Exception:                            # noqa: BLE001 - apex optional
    APEX = None


def _install_pacing(tl) -> int:
    emap = RU._G.setdefault('emphasis', {})
    added = 0
    for i, run in enumerate(tl.runs):
        if run.dur < 26.0:
            continue
        mid = run.start + run.dur / 2.0
        entries = emap.setdefault(i, [])
        if any(abs(e[0] - (mid - 1.25)) < 2.0 for e in entries):
            continue
        entries.append((mid - 1.25, mid + 1.75, 960.0, 500.0, 1.05))
        added += 1
    return added


if APEX is not None and _prev_build_emp is not None:
    def _build_emp_elite(tl):
        n = _prev_build_emp(tl)
        added = _install_pacing(tl)
        print(f'ledger_elite pacing: +{added} midpoint re-stage punches')
        return n
    APEX._build_emp_apex = _build_emp_elite

# ── E6: character finish — pocket square, watch chain, sharper brows ───────────
_prev_head = Archivist._head


def _head_elite(self, L, a: float):
    _prev_head(self, L, a)
    s, f = self.scale, self.facing
    hx, hy = self.head()
    # one raised brow on 'aha' (asymmetry reads as personality at small scale)
    if self.expression == 'aha':
        lx = f * 7 * s
        gx = hx + lx - 15 * s
        gy = hy - 19 * s
        L.line([(gx - 10 * s, gy - 5 * s), (gx + 10 * s, gy)], 'ink_soft', width=5.0 * s, a=a)


Archivist._head = _head_elite
ArchivistPlus._head = _head_elite

_prev_draw = Archivist.draw


def _draw_elite(self, L, a: float = 1.0, claim_key: str | None = None):
    _prev_draw(self, L, a, claim_key)
    if a <= 0.05 or self.scale < 0.9:
        return
    s, f = self.scale, self.facing
    cx, cy = self.chest()
    hx, hy = self.hip()
    # brass watch chain: tie pin -> jacket pocket, a shallow catenary drawn as a
    # 3-point polyline (an arc bbox can invert at close-up scales and crash Pillow)
    p0 = (cx + f * 10 * s, cy + 26 * s)
    p1 = (hx + f * 40 * s, hy + 4 * s)
    mx, my = (p0[0] + p1[0]) / 2 + f * 8 * s, (p0[1] + p1[1]) / 2 + 14 * s
    L.line([p0, (mx, my), p1], 'brass', width=2.2 * s, a=0.9 * a)
    L.circle(p1[0], p1[1], 3.4 * s, fill='brass_hi', a=a)              # the watch crown
    # ivory pocket square in the breast pocket
    L.poly([(cx + f * 26 * s, cy + 18 * s), (cx + f * 38 * s, cy + 16 * s),
            (cx + f * 33 * s, cy + 28 * s)], fill='ivory', a=a)


Archivist.draw = _draw_elite
ArchivistPlus.draw = _draw_elite

# ── E7: header kicker — never run under the chapter chrome ────────────────────
# _header_final caps the kicker at max_w-360 (864 px on a full board); a long
# kicker's first line then ends near x~1424 while the chapter chrome is
# right-anchored from ~1250, and the two overlap in rows 58..68 (verified on the
# governancePostmortem header). This copy tightens the cap to keep the kicker
# clear of the chrome column and keeps the title position unchanged.
def _header_elite(self, cv, L, t: float, title, kicker, y: float = 178.0,
                  size: int = 64, x: float = 560.0, max_w: float | None = None,
                  lines_max: int = 1):
    from ledger.scenes import BOARD_X1, BOARD_X0
    from ledger.scenes_a import fit_size
    from ledger.style import ramp
    import ledger_director_v2.patches as _V2P
    max_w = max_w or (BOARD_X1 - x)
    k = ramp(t, 0.0, 0.6)
    if kicker:
        cap = max(300.0, min(max_w - 360.0, 1140.0 - x))   # 1140 = chrome-clear right edge
        ks = kicker.upper()
        fsize, kls = _V2P._fit_kicker(ks, cap)
        if len(kls) == 1:
            L.text(x, 114.0 + (1 - k) * 14, kls[0], 'ui', 700, fsize, 'brass_hi', a=k, key='kicker')
        else:
            for j, ln in enumerate(kls[:2]):
                L.text(x, 84.0 + j * 34 + (1 - k) * 14, ln, 'ui', 700, 34, 'brass_hi', a=k, key=f'kicker{j}')
    if title:
        size, lines = fit_size(title, 'display', 700, size, max_w, floor=48)
        lines = lines[:lines_max]
        for i, ln in enumerate(lines):
            L.text(x, 178.0 + i * (size + 16) + (1 - k) * 18, ln, 'display', 700, size, 'ivory', a=k,
                   key=f'title{i}')
    self._has_kicker = bool(kicker)


Scene.header = _header_elite

# ── E8: cold open — the Principal reads at hook distance and slips once ───────
# F-07/U6: the oxblood figure stood at scale 0.85 (~250 px with the desk) at the
# frame edge and never moved before the hook ended, so the metaphor needed
# decoding. This bumps the open-0 Principal to scale 1.0 (figure+desk ~296 px,
# still inside the 1848 safe edge) and adds one scripted slip-and-catch between
# 3.0 s and 4.6 s: the torso and head tip toward the desk and recover — a
# readable "something is about to go wrong" beat inside the first five seconds
# (hooked.so's hard-hook window). Full replacement (not an overlay) so the
# head is never double-drawn.
import ledger_x2.core as _X2C
_X2C.PRINCIPAL_BEATS['open-0'] = (1770.0, 1.0, -1)


def _slip_amount(t: float) -> float:
    """0..1..0 slip envelope: tips 3.0-3.9 s, catches back by 4.6 s."""
    if t < 3.0 or t > 4.6:
        return 0.0
    if t < 3.9:
        return ease_in_out(clamp01((t - 3.0) / 0.9))
    return 1.0 - ease_in_out(clamp01((t - 3.9) / 0.7))


import ledger_grading as _GRADING


def _draw_principal_elite(L, x: float, ground: float, scale: float, facing: int, t: float):
    """draw_principal_grading with one slip-and-catch of the upper body."""
    s = scale
    slip = _slip_amount(t)
    chx = x - facing * 30 * s
    L.rrect(chx - 15 * s, ground - 296 * s, chx + 15 * s, ground - 60 * s, 9 * s, fill='ink2', a=0.85)
    hx = x + facing * 6 * s
    hy = ground - 258 * s
    dx = facing * slip * 16 * s
    dy = slip * 7 * s
    L.line([(hx, hy + 66 * s), (hx + dx, hy - 84 * s + dy)], 'oxblood', width=64 * s, a=1.0)
    L.circle(hx - facing * 2 * s + dx * 1.35, hy - 124 * s + dy * 1.4, 26 * s, fill='hair', a=1.0)
    L.circle(hx - facing * 2 * s + dx * 1.35, hy - 118 * s + dy * 1.4, 23 * s, fill='skin', a=1.0)
    for side in (-1, 1):
        gx = hx + side * 9 * s + dx * 1.35
        L.circle(gx, hy - 122 * s + dy * 1.4, 7.5 * s, outline='brass', width=2.2 * s, a=1.0)
        L.circle(gx, hy - 122 * s + dy * 1.4, 2.2 * s, fill='ink', a=1.0)
    L.line([(hx - facing * 2 * s - 9 * s + dx * 1.35, hy - 138 * s + dy * 1.4),
            (hx - facing * 2 * s + 9 * s + dx * 1.35, hy - 136 * s + dy * 1.4)], 'hair', width=3.0 * s, a=1.0)
    L.line([(hx - facing * 2 * s + dx * 1.35, hy - 108 * s + dy * 1.4),
            (hx - facing * 2 * s + facing * 3 * s + dx * 1.35, hy - 106 * s + dy * 1.4)],
           'ink_soft', width=2.0 * s, a=1.0)
    L.ellipse(hx - facing * 2 * s - 6 * s + dx * 1.35, hy - 100 * s + dy * 1.4,
              hx - facing * 2 * s + 6 * s + dx * 1.35, hy - 95 * s + dy * 1.4, fill='ink', a=1.0)
    L.line([(hx + facing * 20 * s, hy + 30 * s + dy), (hx + facing * 74 * s, hy + 78 * s + dy)],
           'oxblood2', width=15 * s, a=1.0)
    L.circle(hx + facing * 78 * s, hy + 80 * s + dy, 10 * s, fill='skin', a=1.0)
    if facing < 0:
        x0d, x1d = x - 205 * s, x + 72 * s
    else:
        x0d, x1d = x - 118 * s, x + 150 * s
    dyd = ground - 248 * s
    L.rrect(x0d, dyd, x1d, dyd + 16 * s, 6 * s, fill='ink2', a=0.95)
    L.rrect(x0d, dyd, x1d, dyd + 4 * s, 2 * s, fill='brass', a=0.6)
    for lx in (x0d + 12 * s, x1d - 18 * s):
        L.line([(lx, dyd + 16 * s), (lx, ground)], 'ink2', width=9 * s, a=0.9)
    px_ = x - facing * 88 * s
    for j in range(3):
        L.rrect(px_ - 34 * s, dyd - 7 * s - j * 5 * s, px_ + 34 * s, dyd - 2 * s - j * 5 * s,
                2 * s, fill='ivory3', a=0.9)


_GRADING.draw_principal_grading = _draw_principal_elite

# ── E9: hands — a three-finger glove on idle/hold/fist + a skeptical squint ───
# F-08/U5: the rig had fingers only on 'palm' (4 stubs) and 'point'; idle/hold/
# fist read as a plain mitten disc at close-up scale. This redraws those three
# poses as a glove: palm disc + three finger lobes fanned toward the facing side
# + a thumb lobe — the contact point (the disc centre) never moves, so contact
# classification (tap vs aim) and the audio taps are unchanged. Also adds a
# 'skeptical' expression (upper-lid squint inside the existing brass glasses +
# one raised brow) and routes the 'shrug' reaction to it.
_prev_arm = Archivist._arm


def _glove(L, hand, s, f, a, r_disc, fingers=3, fan0=-0.5, fan1=0.5, flen=17.0, thumb=True):
    """Palm disc + fanned finger lobes; the disc centre stays the contact point."""
    L.circle(hand[0], hand[1], r_disc + 2.0 * s, fill='ink', a=a)
    L.circle(hand[0], hand[1], r_disc + 0.5 * s, fill='skin', a=a)
    for j in range(fingers):
        ang = fan0 + (fan1 - fan0) * (j / max(1, fingers - 1))
        tip = (hand[0] + f * math.sin(ang) * flen * s, hand[1] - math.cos(ang) * flen * s)
        L.line([hand, tip], 'ink', width=8.5 * s, a=a)
        L.line([hand, tip], 'skin', width=6.2 * s, a=a)
    if thumb:
        ang = f * 1.15
        tip = (hand[0] + f * math.sin(ang) * 13 * s, hand[1] + math.cos(ang) * 12 * s)
        L.line([hand, tip], 'ink', width=8.0 * s, a=a)
        L.line([hand, tip], 'skin', width=5.8 * s, a=a)


def _arm_elite(self, L, i: int, a: float):
    s = self.scale
    f = 1 if i == 0 else -1
    sh, elbow, hand = self._arm_geo(i)
    sleeve = 'navy3' if i else 'navy2'
    L.line([sh, elbow], sleeve, width=17 * s, a=a)
    L.line([elbow, hand], sleeve, width=15 * s, a=a)
    h = self.hands[i]
    if h.pose == 'point':
        dx, dy = h.dir
        L.line([hand, (hand[0] + dx * 27 * s, hand[1] + dy * 27 * s)], 'ink', width=12 * s, a=a)
        L.line([hand, (hand[0] + dx * 27 * s, hand[1] + dy * 27 * s)], 'skin', width=9 * s, a=a)
        L.circle(hand[0], hand[1], 12 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 10.5 * s, fill='skin', a=a)
        _glove(L, (hand[0] - dx * 10 * s, hand[1] - dy * 10 * s), s, -f, a, 8.0, fingers=2, fan0=0.2, fan1=1.0, flen=11.0, thumb=False)
    elif h.pose == 'palm':
        for j in range(4):
            ang = -0.75 + j * 0.5
            tip = (hand[0] + math.sin(ang) * 22 * s, hand[1] - math.cos(ang) * 22 * s)
            L.line([hand, tip], 'ink', width=9.5 * s, a=a)
            L.line([hand, tip], 'skin', width=7 * s, a=a)
        L.circle(hand[0], hand[1], 14.5 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 13 * s, fill='skin', a=a)
    elif h.pose == 'hold':
        _glove(L, hand, s, f, a, 12.5, fingers=3, fan0=-0.35, fan1=0.35, flen=15.0)
    elif h.pose == 'fist':
        _glove(L, hand, s, f, a, 11.5, fingers=3, fan0=-0.3, fan1=0.3, flen=9.0, thumb=False)
    else:
        _glove(L, hand, s, f, a, 11.0, fingers=3, fan0=-0.45, fan1=0.45, flen=16.0)


Archivist._arm = _arm_elite
ArchivistPlus._arm = _arm_elite

_GRADING.REACT_FACE['shrug'] = 'skeptical'


def _skeptical_overlay(self, L, a: float):
    """Upper-lid squint drawn inside the shipped brass glasses + one raised brow."""
    if getattr(self, 'expression', '') != 'skeptical':
        return
    s, f = self.scale, self.facing
    hx, hy = self.head()
    rx = 43 * s * self.sqx.x
    lx = f * 7 * s
    for side in (-1, 1):
        gx = hx + lx + side * 15 * s
        gy = hy - 5 * s
        L.line([(gx - 9 * s, gy - 6.5 * s), (gx + 9 * s, gy - 4.5 * s)], 'ink', width=3.4 * s, a=a)
    gx = hx + lx - 15 * s
    gy = hy - 19 * s - 5 * s
    L.line([(gx - 10 * s, gy - 4 * s), (gx + 10 * s, gy + 1 * s)], 'ink_soft', width=5.0 * s, a=a)


_prev_head_elite = Archivist._head


def _head_elite2(self, L, a: float):
    _prev_head_elite(self, L, a)
    _skeptical_overlay(self, L, a)


Archivist._head = _head_elite2
ArchivistPlus._head = _head_elite2

# ── E10: walk dynamics — speed-scaled bob, eased lean, drawn counter-swing ────
# F-09: stride bob was a fixed -3 px sine and lean a constant 0.16 rad, and the
# arms did not counter-swing. Bob amplitude now scales with speed (3 px at a
# stroll, ~6 px at full stride), the lean eases in with speed, and the drawn
# hand/elbow positions get a +/-5 px counter-swing in opposite phase per arm.
# Contact targets are untouched: the offset applies only while |speed| > 6 and
# the hands are idle (walks end before gestures in the shipped beat engine).
_prev_step = Archivist.step


def _step_elite(self, dt: float, talking: float = 0.0):
    _prev_step(self, dt, talking)
    v = abs(self.speed)
    if v > 6:
        u = clamp01(v / 150.0)
        self.bob.target = -(3.0 + 3.0 * u) * self.scale * math.sin(self.phase * 2) ** 2
        self.lean.target = 0.16 * u


Archivist.step = _step_elite
ArchivistPlus.step = _step_elite

_prev_arm_geo = Archivist._arm_geo


def _arm_geo_elite(self, i: int):
    sh, elbow, hand = _prev_arm_geo(self, i)
    v = abs(self.speed)
    if v > 6 and self.hands[i].pose not in ('point', 'palm', 'hold'):
        s = self.scale
        swing = math.sin(self.phase) * 5.0 * s * (1 if i == 0 else -1)
        hand = (hand[0], hand[1] + swing)
        elbow = (elbow[0], elbow[1] + swing * 0.5)
    return sh, elbow, hand


Archivist._arm_geo = _arm_geo_elite
ArchivistPlus._arm_geo = _arm_geo_elite

# ── E11: end-hold recap — the last 7 s stay alive (F-10 / U8d) ────────────────
# The narrated endScreen run is 2.0 s and the shipped outro hold added only a
# soft ring pulse; the final seconds read as dead air. During the hold this
# draws a caption-driven recap strip (the film's own decisionLadder tiers,
# verbatim from ledger.adapter.LADDER) fading in one by one, with the notary
# seal ring rolling slowly along the strip — the report's 'caption-driven
# recap + seal-roll loop' option, at zero clock cost.
from ledger.scenes_b import EndScene as _EndScene
from ledger.adapter import LADDER as _LADDER

_prev_end_content = _EndScene.draw_content


def _end_content_elite(self, cv, L, t: float):
    _prev_end_content(self, cv, L, t)
    hold = t - self.dur
    if hold < 0.6:
        return
    k0 = ramp(t, self.dur + 0.6, 0.7)
    if k0 <= 0:
        return
    n = min(3, len(_LADDER))
    chip_w, chip_h, gap = 300.0, 64.0, 30.0
    total = n * chip_w + (n - 1) * gap
    x0 = (960 - total / 2) + 80
    y0, y1 = 756.0, 820.0
    cv.claim('end_recap', (x0 - 10, y0 - 8, x0 + total + 10, y1 + 8))
    for i in range(n):
        tier, structure, run_txt, cost, _tone = _LADDER[i]
        a = ramp(t, self.dur + 0.6 + i * 1.15, 0.6)
        if a <= 0:
            continue
        cx0 = x0 + i * (chip_w + gap)
        L.rrect(cx0, y0, cx0 + chip_w, y1, 12, fill='ivory', a=0.92 * a)
        L.rrect(cx0, y0, cx0 + 7, y1, 4, fill='brass', a=a)
        L.text(cx0 + 22, y0 + 27, tier, 'ui', 800, 24, 'brass_deep', a=a)
        L.text(cx0 + 22, y0 + 56, structure, 'ui', 600, 23, 'ink2', a=a)
    # the seal ring rolls slowly along the strip, above the chips
    u = ((t - self.dur - 0.6) % 5.0) / 5.0
    ring_x = x0 - 30 + (total + 60) * u
    L.circle(ring_x, (y0 + y1) / 2, 26, outline='brass_hi', width=4, a=0.4 * k0)
    L.circle(ring_x, (y0 + y1) / 2, 17, outline='brass', width=2, a=0.4 * k0)


_EndScene.draw_content = _end_content_elite
