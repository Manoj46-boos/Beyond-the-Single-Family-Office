"""Retention engine: no frame goes unchanged for more than ~3.2 s, and the
presenter physically reaches the data more often.

* Scene.tick patch: every 3.2 s without an element reveal the scene fires one
  idle beat - re-pop of the active element (with ripple), a re-present gesture,
  a look at another element, or a short walk. Static tails disappear without
  touching the narration clock.
* pop_t support in card()/ripple(): a re-popped element replays its landing
  animation, so the beats have a visible effect.
* Reach extension + deep crouch (ArchivistPlus): elements far below the
  shoulder line are now tapped, not pointed at.
* Brass pointer rod on aim gestures: pointing stays legible at feed scale.
* Hook patch: the opening $20B hero is on screen from frame 5, not second 1.5.
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger.render as R
from ledger.character import TAP_HIT
from ledger.scenes import Scene, CLOSE_X, ease_out_cubic, ramp
from ledger.style import clamp01

from .fixes import TRUNCATIONS

BEAT_GAP = 1.8
_CYCLE = ('repulse', 'gesture', 'look', 'repulse', 'gesture', 'walk')

# ── pop_t: elements replay their landing when a beat re-fires them ──────────
_orig_card = Scene.card
_orig_ripple = Scene.ripple


def _card(self, cv, L, e: dict, t: float, fill='ivory', radius=18, outline=None, accent=None, a_mul: float = 1.0) -> float:
    t_ref = e.get('pop_t', e['t'])
    a = ramp(t, t_ref - 0.2, 0.45) * a_mul
    x0, y0, x1, y1 = e['rect']
    if a > 0:
        k = _pop_k(t, t_ref)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = (x1 - x0) * k, (y1 - y0) * k
        r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        L.rrect(r[0] + 6, r[1] + 12, r[2] + 6, r[3] + 12, radius, fill='paper_shadow', a=0.22 * a)
        L.rrect(*r, radius, fill=fill, outline=outline, width=3, a=a)
        if accent:
            L.rrect(r[0], r[1] + 12, r[0] + 8, r[3] - 12, 4, fill=accent, a=a)
    if cv is not None:
        cv.claim(e['key'], e['rect'])
    self.ripple(L, e, t)
    return a


def _pop_k(t: float, t0: float, dur: float = 0.45) -> float:
    x = clamp01((t - t0) / dur)
    s = 0.85                                  # squash benchmark: the pop must be visible at feed scale
    return 0.85 + 0.15 * (1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2)


def _ripple(self, L, e: dict, t: float, color='brass_hi'):
    if e.get('mode') != 'touch' or 'tip' not in e:
        return
    u = (t - e.get('pop_t', e['t'])) / 0.5
    if 0 <= u <= 1:
        L.circle(e['tip'][0], e['tip'][1], 10 + 46 * ease_out_cubic(u), outline=color, width=5, a=1 - u)


Scene.card = _card
Scene.ripple = _ripple

# ── the beat scheduler ───────────────────────────────────────────────────────
_orig_tick = Scene.tick


def _beats(self, t: float):
    """The idle-beat engine; called after whatever tick the scene class runs."""
    ch = self.ch
    if ch is None or not self.els:
        return
    if t < 1.2:
        self._beat_i = 0
        self._last_beat = 1.2
        return
    if t - getattr(self, '_last_beat', 1.2) < BEAT_GAP:
        return
    self._last_beat = float(t)
    act = self.els[self.active(t)]
    kind = _CYCLE[getattr(self, '_beat_i', 0) % len(_CYCLE)]
    self._beat_i = getattr(self, '_beat_i', 0) + 1
    self._beat_log = getattr(self, '_beat_log', [])
    self._beat_log.append((t, kind))
    if kind == 'repulse':
        if act['t'] <= t:
            act.setdefault('repulses', []).append(t)
            act['pop_t'] = t
    elif kind == 'gesture':
        gx0, gy0, gx1, gy1 = act['rect']
        if (gx1 - gx0) < 10 or (gy1 - gy0) < 10:
            return                    # R-B01: never gesture at a degenerate rect (grammar B)
        if t - self.last_gesture > 2.3:
            again = dict(act, t=t + TAP_HIT, g=False)
            again['pop_t'] = act.get('pop_t', act['t'])
            self.interact(again)
    elif kind == 'look':
        others = [e for e in self.els if e is not act and e['t'] <= t]
        if others:
            e2 = others[(self._beat_i // 2) % len(others)]
            x0, y0, x1, y1 = e2['rect']
            ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
    elif kind == 'walk':
        # U-08 (review): beat-engine walks are retired on every scene — planted feet read
        # better than feet that slide along one flat line (the 3D legs solve on the screen
        # plane). The slot is replaced by a re-present gesture so the moment still changes.
        if t - self.last_gesture > 2.3 and act['t'] <= t:
            again = dict(act, t=t + TAP_HIT, g=False)
            again['pop_t'] = act.get('pop_t', act['t'])
            self.interact(again)


def _tick(self, t: float):
    _orig_tick(self, t)
    _beats(self, t)


Scene.tick = _tick

# bars scenes: scenes_fix replaced BarsScene.tick wholesale, so wrap it too
from ledger.scenes_a import BarsScene  # noqa: E402

_orig_bars_tick = BarsScene.tick


def _bars_tick2(self, t: float):
    _orig_bars_tick(self, t)
    _beats(self, t)


BarsScene.tick = _bars_tick2

# ── reach extension + deeper dip, pointer rod ────────────────────────────────
from ledger_premium.upgrades import ArchivistPlus  # noqa: E402  (after scenes_fix patches)


def _reach_point(self, hand: int, target, stop: float = 0.0):
    sh = self.shoulder(hand)
    tx, ty = float(target[0]), float(target[1])
    dx, dy = tx - sh[0], ty - sh[1]
    d = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / d, dy / d
    lim = self.reach - 8
    extra = 46 * self.scale                     # rise onto the toes (as the repo rig does)
    deep = 56 * self.scale                      # NEW: deep dip for elements below the shoulder
    if d - stop <= lim or (d - stop <= lim + extra and abs(dy) > 110) \
            or (dy > 110 and d - stop <= lim + extra + deep):
        return 'touch', (tx - ux * stop, ty - uy * stop)
    k = max(0.0, d - stop - self.reach * 0.14)
    return 'aim', (sh[0] + ux * min(k, self.reach * 0.9), sh[1] + uy * min(k, self.reach * 0.9))


ArchivistPlus.reach_point = _reach_point

_orig_plus_step = ArchivistPlus.step


def _plus_step(self, dt: float, talking: float = 0.0):
    _orig_plus_step(self, dt, talking=talking)
    # deepen the crouch so the extended reach is honest on screen
    if self.crouch_t0 >= 0 and self.t >= self.crouch_t0 and self.t - self.crouch_t0 < 1.3:
        self.sqy.target = 0.84
        self.sqx.target = 1.07
        self.bob.target = 20.0 * self.scale


ArchivistPlus.step = _plus_step

_orig_plus_arm = ArchivistPlus._arm


def _plus_arm(self, L, i: int, a: float):
    h = self.hands[i]
    if getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm') and h.gesture_to is not None:
        s = self.scale
        sh, elbow, hand = self._arm_geo(i)
        ux, uy = h.dir
        L.line([hand, (hand[0] + ux * 56 * s, hand[1] + uy * 56 * s)], 'brass_deep', width=5.5 * s, a=a * 0.95)
        L.line([hand, (hand[0] + ux * 52 * s, hand[1] + uy * 52 * s)], 'brass_hi', width=3.4 * s, a=a)
    _orig_plus_arm(self, L, i, a)


ArchivistPlus._arm = _plus_arm

# ── ring scene: give it a presenter and tappable elements (it had neither) ───
from ledger.scenes_b import RingScene  # noqa: E402

_orig_ring_build = RingScene.build


def _ring_build(self):
    _orig_ring_build(self)
    self.presenter(CLOSE_X, 1.3)
    self.el('inside', self.ins_rect, self.inside_t, pose='palm')
    self.el('outside', self.out_rect, self.outside_t, pose='palm')
    self.el('costs', self.cost_rect, self.costs_t, pose='point')


RingScene.build = _ring_build

# ── hook: the $20B number is on screen from frame 5 ──────────────────────────
_orig_load_hook_applied = False


def post_load_hook(tl) -> None:
    """Called by render_up2 after the timeline loads: patches the opening run."""
    global _orig_load_hook_applied
    _orig_load_hook_applied = True
    for i, run in enumerate(tl.runs):
        sc = R._G['scenes'].get(i)
        if sc is None:
            continue
        rid = run.beats[0]['id']
        if rid == 'open-0' and sc.els:
            sc.els[0]['t'] = 0.15                      # hero number from frame 5
            if len(sc.els) > 1:
                sc.els[1]['t'] = max(sc.els[1]['t'], 2.6)
