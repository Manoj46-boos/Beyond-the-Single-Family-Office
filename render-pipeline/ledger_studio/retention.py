"""S1 — retention pacing: the frame must visibly change at least every ~4 s.

Shipped-film evidence (rendered frames, this review):
  * statement beats hold one composition 13 s+ (SAME LABEL. / TWO DIFFERENT
    REALITIES. — 36.6-50.2 s) with only the caption changing;
  * the cold-open stat holds the same framing for ~20 s;
  * stampCard / host-A beats are equally static between reveals.

Two mechanisms, both camera/staging-only (no narration-clock change):

  S1a  camera emphasis for EVERY run kind. The shipped _build_emphasis skips
       statement / host / mythStrike / bigText / stampCard entirely and only
       punches in on element reveals elsewhere. We add per-sentence punch-ins
       (scale 1.05-1.08, centred on the element that sentence introduces) and
       a filler punch whenever no camera window runs for >5 s inside a scene.
  S1b  an acting cadence: the presenter must issue a fresh, varied gesture
       at least every 4.0 s (the shipped idle path acts once per sentence
       with a fixed palm pose and releases after 2.8 s, so long sentences
       go limp for 5-8 s).
"""
from __future__ import annotations

import math

from ledger.scenes import Scene
from ledger_premium import render_up as RU
from ledger_premium.render_up import CAM_EMPHASIS_EXCLUDE
from ledger.style import clamp01

_SENT_WINDOW_SCALE = 1.055          # gentle: statement/host text must stay readable
_FILLER_SCALE = 1.04
_MAX_GAP = 5.0                      # s without any camera move inside a scene
_ACT_EVERY = 4.0                    # s between presenter acts
_POSE_CYCLE = ('palm', 'point', 'hold')


def _merge(wins):
    out = []
    for w in sorted(wins, key=lambda w: w[0]):
        if out and w[0] < out[-1][1] - 0.05:
            continue                   # _cam_for picks the first containing window; avoid jitter
        out.append(w)
    return out


def _element_centre_at(sc, t):
    act = sc.els[sc.active(t)] if sc.els else None
    if act is None:
        return None
    x0, y0, x1, y1 = act['rect']
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def _build_emphasis_studio(prev, tl):
    out = prev(tl)
    for i, run in enumerate(tl.runs):
        sc = RU.R._G['scenes'].get(i)
        if sc is None:
            continue
        wins = list(out.get(i, []))
        has = bool(wins)
        # S1a-1: per-sentence punch-ins for kinds the shipped layer skips
        if getattr(sc, 'plan', {}).get('kind') in CAM_EMPHASIS_EXCLUDE or not has:
            for k, (s, dur, _text, _words) in enumerate(run.sentences):
                if s < 1.2 or k == 0:
                    continue               # the entry wipe + first reveal already animate
                c = _element_centre_at(sc, min(s + 0.3, run.dur - 0.5))
                if c is None and sc.ch is not None:
                    c = (sc.ch.x, sc.ch.ground - 300 * sc.ch.scale)
                if c is None:
                    continue
                t0 = s + 0.12
                t1 = min(s + max(2.2, dur * 0.85), run.dur - 0.8)
                if t1 - t0 < 1.0:
                    continue
                wins.append((t0, t1, c[0], c[1], _SENT_WINDOW_SCALE))
        # S1a-2: no camera for >5 s inside a scene -> filler punch on the active element
        covered = sorted(wins)
        last_end = 0.6
        fill = []
        for (t0, t1, *_rest) in covered:
            if t0 - last_end > _MAX_GAP:
                mid = (last_end + t0) / 2
                c = _element_centre_at(sc, min(mid, max(run.dur - 0.5, 0.0)))
                if c is not None:
                    fill.append((max(0.7, mid - 1.3), min(t0 - 0.1, mid + 1.3), c[0], c[1], _FILLER_SCALE))
            last_end = max(last_end, t1)
        if run.dur - last_end > _MAX_GAP:
            mid = (last_end + run.dur - 1.6) / 2
            c = _element_centre_at(sc, min(mid, max(run.dur - 0.5, 0.0)))
            if c is not None:
                fill.append((max(0.7, mid - 1.3), min(run.dur - 0.8, mid + 1.3), c[0], c[1], _FILLER_SCALE))
        out[i] = _merge(wins + fill)
    return out


_prev_build_emphasis = None


def _build_emphasis_entry(tl):
    return _build_emphasis_studio(_prev_build_emphasis, tl)


_prev_tick = None


def _tick_studio(self, t: float):
    _prev_tick(self, t)
    ch = self.ch
    if ch is None:
        return
    last = max(getattr(self, '_studio_act_t', -99.0), self.last_gesture)
    if t - last < _ACT_EVERY:
        return
    if abs(ch.speed) > 6 or ch.move_t0 >= 0 or ch.reaction[0] is not None:
        return
    act = max((e for e in self.els if e['t'] <= t), key=lambda e: e['t'], default=None)
    if act is None:
        return
    x0, y0, x1, y1 = act['rect']
    # vary the pose AND the contact point: edge nearest the figure, heights cycle
    side = 0 if self.ch.x < (x0 + x1) / 2 else 1
    k = int(getattr(self, '_studio_act_n', 0))
    self._studio_act_n = k + 1
    tx = x0 + 10 if side == 0 else x1 - 10
    ty = y0 + (y1 - y0) * (0.3 + 0.4 * ((k // 2) % 2))
    pose = _POSE_CYCLE[k % len(_POSE_CYCLE)]
    again = dict(act, t=t + 0.05, g=False, pose=pose)
    again.pop('walk', None)
    self.interact(again, pose=pose, target=(tx, ty))
    self._studio_act_t = t


def apply():
    global _prev_build_emphasis, _prev_tick
    if _prev_build_emphasis is not None:
        return
    _prev_build_emphasis = RU._build_emphasis
    RU._build_emphasis = _build_emphasis_entry
    _prev_tick = Scene.tick
    Scene.tick = _tick_studio
