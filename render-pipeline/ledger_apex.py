"""ledger_apex — the frame-quality remediation layer. Import AFTER ledger_boost (last).

Implements the review's Part 2 fixes and Part 3 upgrades that cannot be a constant
edit inside an existing draw function. Item map (review IDs):

  U-02   Timeline._close: no focus run stays on screen longer than ~32 s of narration;
         the four tier handlers slice their items to the beats the run actually carries
  U-08   Scene.header: kicker takes the chapter accent, a traced accent rule anchors
         the title; X2C.scene_props draws one wall prop per chapter (framed chart,
         model house, document stack)
  U-09a  Archivist.face(): a half-turn with an anticipation squash; walk_to() turns the
         figure toward the walk direction and back when the walk stops
  U-09b  ArchivistPlus.step: idle weight shift, a gentle lean sway every 4 s
  U-09c  Scene.tick: eye saccades — the gaze re-targets the active data every ~1.4 s
  U-09d  EndScene.draw_content: the outro hold stays alive (button re-pulse, gaze alternates)
  U-10c  BalanceScene.ang: the palm push dips the heavy pan before it settles
  S-09   camera: gentle vertical re-frame toward tall stacks (safety-clamped to the
         repo's own sweep bounds: title stays inside the safe area)
  S-16   bookend versus panels shrink to their content (the repo's own content-fit rule)
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from ledger.style import (PAL, clamp01, ease_out_cubic, fit_size, font, ramp, text_width)
from ledger.character import Archivist
from ledger.scenes import Scene, HOME_X, CLOSE_X, BOARD_X0, BOARD_X1
from ledger.scenes_a import RowsScene, VersusScene
from ledger.scenes_b import BalanceScene, EndScene
from ledger import timeline as T
from ledger import render as R
import ledger.adapter as AD
import ledger_upgrade.retention as RT
import ledger_boost  # noqa: F401  (keeps the import order explicit)
from ledger_boost import ArchivistPlus  # noqa: F401
from ledger_premium import render_up as RU
import ledger_x2.core as X2C

print('ledger_apex applied (U-02 cap+slice, U-08 accents+props, U-09 turns/sway/saccades/outro, '
      'U-10 push, S-09 vertical reframe, S-16 content-fit)')

# ── U-02: the 32-second run cap ────────────────────────────────────────────────
_SLICE_TYPES = ('decisionLadder', 'threeWays', 'trapdoorList', 'pillarTrio')
_RUN_CAP = 32.0


def _beat_dur(self, b: dict) -> float:
    tot = 0.0
    for text in T.split_sentences(b['vo']):
        info = self.tts.get(text) if self.use_tts else None
        tot += (info['dur'] if info else T.est_words(text)[1]) + T.SENTENCE_GAP
    tot += max(0.35, min(1.0, (b.get('pauseAfter') or T.DEFAULT_PAUSE * 1000) / 1000))
    return tot


_prev_close = T.Timeline._close


def _close_apex(self, group: list, ch: dict, t: float) -> float:
    if len(group) > 1 and group[0].get('type') in _SLICE_TYPES:
        parts, cur, cur_t = [], [], 0.0
        for b in group:
            d = _beat_dur(self, b)
            if cur and cur_t + d > _RUN_CAP:
                parts.append(cur)
                cur, cur_t = [], 0.0
            cur.append(b)
            cur_t += d
        if cur:
            parts.append(cur)
        if len(parts) > 1:
            for gr in parts:
                t = _prev_close(self, gr, ch, t)
            return t
    return _prev_close(self, group, ch, t)


T.Timeline._close = _close_apex
T.Timeline._beat_dur = _beat_dur

# the four tier handlers rebuild ALL tiers for every run; a sliced run must carry
# only its own tiers, with focus times re-anchored to its own sentence starts
_prev_handlers = {k: AD.HANDLERS[k] for k in ('decisionLadder', 'threeWays', 'trapdoorList', 'pillarTrio')}


def _sliced_handler(kind: str, orig):
    def handler(run, p):
        plan = orig(run, p)
        items = plan.get('items')
        ch_beats = run.chapter.get('beats') if isinstance(run.chapter, dict) else None
        if not isinstance(items, list) or not items or not ch_beats or len(run.beats) >= len(items):
            return plan
        pos_all = [i for i, b in enumerate(ch_beats) if b.get('type') == kind]
        idxs = []
        for b in run.beats:
            for k, pi in enumerate(pos_all):
                if ch_beats[pi].get('id') == b.get('id'):
                    idxs.append(k)
                    break
        if not idxs or len(idxs) == len(items):
            return plan
        new_items = [items[k] for k in idxs if k < len(items)]
        st = AD._starts(run)
        for k, it in enumerate(new_items):
            if isinstance(it, dict) and 'focus_t' in it and k < len(st):
                it['focus_t'] = st[k]
        plan['items'] = new_items
        return plan
    return handler


for _k in ('decisionLadder', 'threeWays', 'trapdoorList', 'pillarTrio'):
    AD.HANDLERS[_k] = _sliced_handler(_k, _prev_handlers[_k])

# ── U-08: accent-aware header + the traced title rule ──────────────────────────
CHAPTER_ACCENTS = ('brass', 'up', 'down', 'up', 'brass', 'down', 'brass', 'down', 'brass')
_ACCENT_HI = {'brass': 'brass_hi', 'up': 'up_hi', 'down': 'down_hi'}
_prev_header = Scene.header


def _chapter_accent(self) -> str:
    ch = getattr(self.run, 'chapter', None)
    ci = ch.get('index', 0) if isinstance(ch, dict) else 0
    return CHAPTER_ACCENTS[ci % len(CHAPTER_ACCENTS)]


def _header_apex(self, cv, L, t: float, title, kicker, y: float = 178.0, size: int = 64,
                 x: float = BOARD_X0, max_w=None, lines_max: int = 1):
    _prev_header(self, cv, L, t, title, kicker, y, size, x, max_w, lines_max)
    if not title:
        return
    acc = _chapter_accent(self)
    mw = max_w or (BOARD_X1 - x)
    size2, lines = fit_size(title, 'display', 700, size, mw, floor=48)
    if len(lines) != 1:
        return
    k = ramp(t, 0.15, 0.6)
    if k > 0:
        w = min(text_width(lines[0], font('display', 700, size2)), mw)
        # VFX review F-16: coral in the cost/governance chapters read as a redaction bar;
        # 4 px at 45% alpha keeps it a quiet chapter accent (Plain Bagel-style restraint)
        L.rrect(x, y + size2 + 18, x + w * ease_out_cubic(k), y + size2 + 22, 4,
                fill=_ACCENT_HI[acc], a=0.45 * k)


Scene.header = _header_apex


# ── U-08: one wall prop per chapter, behind the figure ─────────────────────────
def _scene_props_apex(self, cv, L, t: float):
    ch = getattr(self.run, 'chapter', None)
    ci = ch.get('index', -1) if isinstance(ch, dict) else -1
    a = 0.32
    if ci == 2:                                    # ch3: a framed chart on the wall
        L.rrect(118, 292, 296, 462, 8, outline='ink_faint', width=3, a=a)
        L.line([(150, 424), (196, 372), (238, 398), (268, 342)], 'ink_faint', width=4, a=a)
        L.circle(268, 342, 6, fill='ink_faint', a=a)
    elif ci == 4:                                  # ch5: a model-house outline
        L.poly([(128, 470), (128, 392), (208, 330), (288, 392), (288, 470)],
               outline='ink_faint', width=3, a=a)
        L.rrect(188, 408, 228, 470, 2, outline='ink_faint', width=3, a=a)
        L.poly([(188, 408), (208, 392), (228, 408)], outline='ink_faint', width=3, a=a)
    elif ci == 5:                                  # ch6: a document stack
        for j in range(3):
            L.rrect(138 - j * 7, 424 - j * 16, 302 - j * 7, 474 - j * 16, 4,
                    outline='ink_faint', width=3, a=a)
        L.line([(156, 444), (286 - 14, 444)], 'ink_faint', width=3, a=a * 0.8)


X2C.scene_props = _scene_props_apex

# ── S-09: gentle vertical re-frame toward tall stacks (safety-clamped) ─────────
_prev_build_emp = RU._build_emphasis


def _build_emp_apex(tl):
    out = _prev_build_emp(tl)
    heights = {}
    for i, wins in out.items():
        sc = R._G['scenes'].get(i)
        els = getattr(sc, 'els', [])
        hh = []
        for w in wins:
            h = 0
            for e in els:
                x0, y0, x1, y1 = e['rect']
                if abs((x0 + x1) / 2 - w[2]) < 8 and abs((y0 + y1) / 2 - w[3]) < 8:
                    h = y1 - y0
                    break
            hh.append(h)
        heights[i] = hh
    RU._G['emphasis_h'] = heights
    return out


RU._build_emphasis = _build_emp_apex

_prev_cam = RU._cam_for


def _cam_apex(tl, t_abs: float):
    s, dx, dy = _prev_cam(tl, t_abs)
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    t = t_abs - tl.runs[i].start
    for k2, w in enumerate(RU._G.get('emphasis', {}).get(i, [])):
        h = (RU._G.get('emphasis_h') or {}).get(i, [])
        if w[0] <= t <= w[1] and k2 < len(h) and h[k2] > 420 and w[4] > 1.02:
            want = max(-20.0, min(30.0, (540.0 - w[3]) * w[4]))
            lo = 426.0 * s - 492.0                       # the title band stays inside the safe area
            dy = max(lo, min(30.0, want))
            break
    return (s, dx, dy)


RU._cam_for = _cam_apex

# ── U-09a: the half-turn — squash into it, flip at the midpoint, settle ────────
_prev_face = Archivist.face


def _face_apex(self, facing: int):
    if facing == self.facing:
        return
    self._pend_facing = facing
    self._turn_t0 = self.t
    self.sqx.target = 0.86                       # anticipation squash into the turn
    self.sqx.v -= 60.0


Archivist.face = _face_apex

_prev_walk_to = Archivist.walk_to


def _walk_to_apex(self, x: float, t0: float, dur: float = 1.2):
    _prev_walk_to(self, x, t0, dur)
    d = x - self.x
    if abs(d) > 60:                              # turn toward the walk, back when it stops
        self._face_after = self.facing
        _prev_face(self, int(math.copysign(1.0, d)))


Archivist.walk_to = _walk_to_apex

# ── U-09b: idle weight shift + the turn midpoint, on the live rig ──────────────
_prev_plus_step = ArchivistPlus.step


def _plus_step_apex(self, dt: float, talking: float = 0.0):
    _prev_plus_step(self, dt, talking=talking)
    pf = getattr(self, '_pend_facing', None)
    if pf is not None and self.t - getattr(self, '_turn_t0', -9.0) >= 0.12:
        self.facing = pf                         # the flip lands at the squash midpoint
        self._pend_facing = None
        self.sqx.target = 1.0
    fa = getattr(self, '_face_after', None)
    if fa is not None and self.move_t0 < 0 and abs(self.speed) < 6:
        self._face_after = None
        if fa != self.facing:
            _prev_face(self, fa)
    if abs(self.speed) < 6 and self.reaction[0] is None and self.hop_t0 < 0 and self.crouch_t0 < 0:
        self.lean.target = 0.024 * math.sin(2 * math.pi * self.t / 4.0)   # U-09b weight shift


ArchivistPlus.step = _plus_step_apex

# ── U-09c + the staging reset: one tick wrap ───────────────────────────────────
_prev_tick = Scene.tick


def _tick_apex(self, t: float):
    _prev_tick(self, t)
    ch = self.ch
    if ch is None:
        return
    if self.els and abs(ch.speed) < 6 and t - getattr(self, '_sacc_t', -9.0) > 1.4:
        self._sacc_t = t
        e = self.els[self.active(t)]
        x0, y0, x1, y1 = e['rect']
        ch.look_at((x0 + x1) / 2 + 26.0 * math.sin(t * 2.3), (y0 + y1) / 2 + 10.0 * math.cos(t * 1.7))
    if self.dur > 36.0 and t >= self.dur / 2.0 and not getattr(self, '_staged_reset', False):
        self._staged_reset = True                # U-02 safety valve: reset the staging mid-run
        target = HOME_X if ch.x > 370 else CLOSE_X
        ch.walk_to(target, ch.t, 1.15)
        ch.react('nod', ch.t)


Scene.tick = _tick_apex

# ── U-10c: the palm push dips the heavy pan ────────────────────────────────────
_prev_ang = BalanceScene.ang


def _ang_apex(self, t: float) -> float:
    a = _prev_ang(self, t)
    pt = getattr(self, '_push_t', None)
    if pt is not None:
        e = t - pt
        if 0.0 <= e <= 1.1:
            a += (0.032 if a <= 0 else -0.032) * math.sin(math.pi * clamp01(e / 1.1))
    return a


BalanceScene.ang = _ang_apex

# ── U-09d: the outro hold stays alive ──────────────────────────────────────────
_prev_end_draw = EndScene.draw_content


def _end_draw_apex(self, cv, L, t: float):
    _prev_end_draw(self, cv, L, t)
    if self.ch is None or t <= 3.0:
        return
    e = self.sub
    x0, y0, x1, y1 = e['rect']
    # VFX review F-19: a ring every 2.6 s read as a loading spinner; 4.0 s period with a
    # longer, softer fade reads as a designed loop (Two Cents end-card grammar)
    u = clamp01(((t - 3.0) % 4.0) / 1.1)
    if u < 1.0:
        L.circle((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 * (0.55 + 0.5 * ease_out_cubic(u)),
                 outline='brass_hi', width=4, a=(1 - u) * 0.45)
    if int((t - 3.0) / 3.2) % 2:
        self.ch.look_at(1400, 470)
    else:
        self.ch.look_at(770, 478)


EndScene.draw_content = _end_draw_apex

# ── S-16: bookend versus panels shrink to their content (the repo's own rule) ──
_prev_versus_build = VersusScene.build


def _versus_build_apex(self):
    _prev_versus_build(self)
    p = self.plan
    if p.get('verdict'):
        return
    subs = ((p.get('left') or {}).get('sub'), (p.get('right') or {}).get('sub'))
    if all(isinstance(s, str) and 0 < len(s) < 110 for s in subs):
        self.py1 = 470.0                         # S-16: content-fit — no dead card bottoms
        for e in self.els[:2]:
            x0, y0, x1, _y1 = e['rect']
            e['rect'] = (x0, y0, x1, 470.0)


VersusScene.build = _versus_build_apex
