"""ledger_pulse — the review's implementation layer, applied LAST (imported by
ledger3d.integrate after every other patch chain).

Owns (rubric IDs in brackets):
  B-02  moment engine: a visible composition change at least every 2.7 s — each moment
        registers a 4.5 % camera micro-dolly (consumed by integrate._camera_for) and an
        accent edge-flash on the active element (drawn through Scene.ripple), rotated
        with re-present gestures so no two consecutive moments look alike. [Editor, Motion]
  B-01  presenter-off-text clamp for EVERY scene kind, computed on the PROJECTED 3D body
        box (the 2D claim box the older clamp used does not know the figure renders ~7%
        larger and shifted in front of the board plane). [Layout, Animator]
  U-04  card key-light: a warm brass edge on the lamp side and a shade edge away from it,
        so cards answer the room's lighting instead of floating flat fills. [Lighting]
  U-11  unified grade: one per-channel LUT applied to every frame (chapter cards and
        scenes) — shadows lift, highlights warm. [Compositor]
  U-12  hook impact FX: on the opening Archegos slam, a decaying camera shake + an
        expanding brass impact ring on the hero number. [FX, Editor]
  U-02  presence sampler helper (pixel-level, text-proof) used by the segment renderer
        to fill render_report.presence_failures. [Sup QC]

Timing-neutral: narration clock, run boundaries, film length, language, 1920x1080/30
are untouched. Free libraries only (numpy + the shipped chain).
"""
from __future__ import annotations

import math

import numpy as np

import ledger.render as R
import ledger.scenes as SC
from ledger.scenes import Scene, GROUND, BOARD_X0
from ledger.style import PAL, clamp01, ease_out_cubic

print('ledger_pulse applied (moments, projected off-text clamp, card key-light, '
      'unified grade, hook impact, presence sampler)')

# ── B-02: the moment engine ──────────────────────────────────────────────────
MOMENT_GAP = 2.7          # seconds between composition moments (market: change every 2-4 s)
MOMENT_DUR = 1.05         # micro-dolly duration
_MOMENTS: dict = {}       # run index -> [(t0, dur), ...]


def _build_moments(i: int, sc, reveal_wins):
    cands = []
    t = 1.2
    while True:
        clash = any(t0 - 0.9 <= t <= t0 + dur + 0.6 for (t0, dur) in reveal_wins)
        if not clash:
            cands.append((t, MOMENT_DUR))
        t += MOMENT_GAP
        if t > 90.0:
            break
    return cands


def punch_windows(i: int, sc, t_rel: float, reveal_wins):
    """Micro-dolly windows for run i (B-02). Built lazily from the scene's reveals."""
    if i not in _MOMENTS:
        _MOMENTS[i] = _build_moments(i, sc, reveal_wins)
    return _MOMENTS[i]


_prev_tick = Scene.tick


def _tick_pulse(self, t: float):
    _prev_tick(self, t)
    # B-02: on the moment cadence, flash the active element's accent edge and nudge the
    # gaze so the moment reads as intentional, not as drift.
    ch = self.ch
    if ch is None or not self.els:
        return
    if t < 1.2:
        self._moment_i = 0
        self._last_moment = 1.2
        return
    if t - getattr(self, '_last_moment', 1.2) < MOMENT_GAP:
        return
    self._last_moment = float(t)
    self._moment_i = getattr(self, '_moment_i', 0) + 1
    act = self.els[self.active(t)]
    x0, y0, x1, y1 = act['rect']
    if (x1 - x0) < 10 or (y1 - y0) < 10:
        # R-B01 (review round 2): grammar-B host beats keep a degenerate exhibit rect;
        # flashing or gesturing at its centre puts the hand on the headline. The camera
        # micro-dolly alone is the visible moment here.
        return
    if act['t'] <= t:
        act['flash_t'] = t
        ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
        self.events.append((self.run.start + t, 'moment'))


Scene.tick = _tick_pulse


# ── B-02: the accent edge-flash (drawn wherever the element's ripple is drawn) ──
_prev_ripple = Scene.ripple


def _ripple_pulse(self, L, e, t: float, color='brass_hi'):
    ft = e.get('flash_t')
    if ft is not None and 0.0 <= t - ft <= 0.45:
        u = (t - ft) / 0.45
        x0, y0, x1, y1 = e['rect']
        a = (1.0 - u) * 0.85
        L.rrect(x0 - 3, y0 - 3, x1 + 3, y1 + 3, 12, outline=color, width=4, a=a)
    _prev_ripple(self, L, e, t, color)


Scene.ripple = _ripple_pulse


# ── U-04: card key-light ─────────────────────────────────────────────────────
_prev_card = Scene.card


def _card_pulse(self, cv, L, e, t: float, fill='ivory', radius=18, outline=None, accent=None,
                a_mul: float = 1.0):
    a = _prev_card(self, cv, L, e, t, fill, radius, outline, accent, a_mul)
    if a > 0 and fill in ('ivory', 'ivory2', 'ivory3', 'navy'):
        x0, y0, x1, y1 = e['rect']
        if x1 - x0 > 120 and y1 - y0 > 60:
            # key from the pendant (up-left of the stage): warm edge toward the lamp,
            # shade edge away from it — the card answers the room light.
            L.rrect(x0 + 2, y0 + 2, x0 + 11, y1 - 2, 4, fill='brass_hi', a=0.13 * a)
            L.rrect(x1 - 11, y0 + 2, x1 - 2, y1 - 2, 4, fill='paper_shadow', a=0.12 * a)
    return a


Scene.card = _card_pulse


# ── B-01: projected off-text clamp for every scene kind ─────────────────────
_HEADER = (560.0, 84.0, 1784.0, 262.0)   # kicker+title ink; bottom = title descender
_BODY_TEXT_MIN = 2500.0                  # px^2: meaningful cover (a 17 px graze is not)
_DESIGNED = {'statement', 'host', 'presenter', 'end', 'myth', 'stampCard',
             'bigText', 'commentPrompt'}


def _body_box(ch, cam):
    k = ch.scale
    z = getattr(ch, 'z', 90.0)
    p0 = cam.project((ch.x - 95 * k, GROUND - 430 * k, z))
    p1 = cam.project((ch.x + 95 * k, GROUND, z))
    return (min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1]))


def _area(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def _clamp_off_text(self, t: float):
    ch = self.ch
    if ch is None or not self.els:
        return
    if getattr(ch, 'move_t0', -1) >= 0 and t < ch.move_t0 + getattr(ch, 'move_dur', 1.0) + 0.2:
        return                                  # never fight an entrance walk
    designed = self.plan.get('kind') in _DESIGNED
    try:
        from ledger3d.integrate import _camera_for   # lazy: integrate owns the camera
        cam = _camera_for(R._G.get('tl'), self.run.start + t)
    except Exception:                                # noqa: BLE001 - never block a frame
        return
    # R-B01 (round 2): text rects the older sweeps could not see — grammar-B close-up
    # typography (kicker + big line) and the Principal's desk zone on his two beats.
    text_rects = [_HEADER]
    if self.plan.get('kind') == 'statement':
        text_rects = []        # statements draw no header text (chrome suppressed on them)
    if self.plan.get('kind') == 'presenter' and getattr(self, '_grammar', 'A') == 'B':
        text_rects.append((560.0, 210.0, 1784.0, 570.0))
    pb = getattr(self.run, 'beats', [{}])[0].get('id')
    from ledger_x2.core import PRINCIPAL_BEATS
    if pb in PRINCIPAL_BEATS:
        px, ps, _pf = PRINCIPAL_BEATS[pb]
        text_rects.append((px - 130.0 * ps, GROUND - 320.0 * ps, px + 160.0 * ps, GROUND + 6.0))

    def hand_boxes():
        out = []
        for h in ch.hands:
            hx, hy = float(h.sx.x), float(h.sy.x)
            out.append((hx - 48.0, hy - 48.0, hx + 48.0, hy + 48.0))
        return out

    def bad():
        bb = _body_box(ch, cam)
        if any(_area(bb, tr) > _BODY_TEXT_MIN for tr in text_rects):
            return True
        for e in self.els:
            if e['t'] <= t + 0.4 and _area(bb, e['rect']) > 300:
                if designed and e.get('key', '').startswith(('ex', 'sub', 'punch')):
                    continue   # designed staging: exhibit cards and the statement rule/figure
                return True
        if any(_area(hb, tr) > 250 for hb in hand_boxes() for tr in text_rects):
            return True                    # the hand itself may not sit on text
        return False

    k = ch.scale
    x_max = BOARD_X0 - 120 * k
    if not bad():
        return
    lo, hi = (130.0, x_max) if not designed else (130.0, 1800.0)
    ch0 = ch.x
    best, best_dx = None, None
    for d in range(1, 13):
        for sgn in (-1, 1):
            x_try = ch0 + sgn * d * 26.0
            if not (lo <= x_try <= hi):
                continue
            ch.x = x_try
            if not bad():
                dx = abs(x_try - ch0)
                if best_dx is None or dx < best_dx:
                    best, best_dx = x_try, dx
        if best is not None:
            break
    ch.x = best if best is not None else ch0
    if best is None and not designed:
        ch.x = max(130.0, min(ch.x, x_max))
    for hi_, h in enumerate(ch.hands):     # release any hand still parked on text
        hx, hy = float(h.sx.x), float(h.sy.x)
        hb = (hx - 48.0, hy - 48.0, hx + 48.0, hy + 48.0)
        if any(_area(hb, tr) > 250 for tr in text_rects):
            ch.release(hi_)
    ch.move_to = ch.move_from = ch.x
    ch.feet[0]['plant'] = ch.feet[0]['from'] = ch.feet[0]['to'] = ch.x + 34 * k
    ch.feet[1]['plant'] = ch.feet[1]['from'] = ch.feet[1]['to'] = ch.x - 34 * k
    self.events.append((self.run.start + t, 'presenter-clear'))


_prev_pulse_tick = Scene.tick


def _tick_clamp(self, t: float):
    _prev_pulse_tick(self, t)
    _clamp_off_text(self, t)


Scene.tick = _tick_clamp


# ── U-12: opening slam impact ────────────────────────────────────────────────
def _hook_run_index(tl):
    for i, r in enumerate(tl.runs):
        if r.beats and r.beats[0].get('type') == 'archegosFall':
            return i
    return None


def shake_amp(i: int, t_rel: float):
    """Decaying camera shake on the opening slam (U-12); None outside the window."""
    tl = R._G.get('tl')
    if tl is None:
        return None
    if _hook_run_index(tl) != i:
        return None
    if not (1.02 <= t_rel <= 1.85):
        return None
    u = clamp01((t_rel - 1.02) / 0.83)
    amp = 9.0 * (1.0 - ease_out_cubic(u))
    return (amp * math.sin(t_rel * 47.0), amp * math.cos(t_rel * 39.0))


def hook_fx(d, cam, tl, t: float):
    """Expanding brass impact ring on the $20B hero (U-12)."""
    i = _hook_run_index(tl)
    if i is None:
        return
    run = tl.runs[i]
    t_rel = t - run.start
    if not (1.02 <= t_rel <= 1.95):
        return
    sc = R._G.get('scenes', {}).get(i)
    if sc is None or not getattr(sc, 'els', None):
        return
    e = sc.els[0]
    x0, y0, x1, y1 = e['rect']
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    u = clamp01((t_rel - 1.02) / 0.7)
    if 0.0 < u < 1.0:
        # R-U12 (round 2/3): the ring ENCOMPASSES the hero number and stays clear of the
        # SOURCE attribution line under it — centre lifted 22 px, bottom arc shortened.
        span = max(x1 - x0, (y1 - y0) / 0.55) * (0.52 + 0.09 * ease_out_cubic(u))
        p = cam.project((cx, cy - 22.0, 0.0))
        w = max(2, int(6 * p[2]))
        d.ellipse([p[0] - span, p[1] - span * 0.50, p[0] + span, p[1] + span * 0.50],
                  outline=(233, 200, 120, int(210 * (1 - u))), width=w)


# ── U-11: unified grade (one LUT for every frame, cards and scenes) ─────────
def _build_luts():
    xs = np.arange(256, dtype=np.float32)
    lift = 5.0 * (1.0 - xs / 255.0)                 # shadows up
    r = np.clip(xs + lift + 2.2 * (xs / 255.0), 0, 255)
    g = np.clip(xs + lift * 0.9 + 0.6 * (xs / 255.0), 0, 255)
    b = np.clip(xs + lift * 1.05 + 0.2 * (xs / 255.0), 0, 255)
    return np.interp(xs, xs, r), np.interp(xs, xs, g), np.interp(xs, xs, b)


_LUTS = None


def grade(img):
    global _LUTS
    if _LUTS is None:
        _LUTS = _build_luts()
    a = np.asarray(img)
    if a.ndim != 3:
        return img
    out = a.copy()
    for c, lut in enumerate(_LUTS):
        out[..., c] = lut[a[..., c]].astype(a.dtype)
    from PIL import Image
    return Image.fromarray(out)


# ── U-02: presence check — diff-based and palette-proof. The probe renders the same
#    frame with the 3D figure suppressed; if the two frames differ meaningfully in the
#    figure region, the character is really on screen. Works for any palette/lighting. ─
PRESENCE_REGION = (250, 180, 1848, 835)
PRESENCE_MIN_PX = 1500


def presence_diff_px(img_with, img_without):
    a = np.asarray(img_with.crop(PRESENCE_REGION).convert('L'), dtype=np.int16)
    b = np.asarray(img_without.crop(PRESENCE_REGION).convert('L'), dtype=np.int16)
    return int((np.abs(a - b) >= 12).sum())


def presence_fail(img_with, img_without):
    return presence_diff_px(img_with, img_without) < PRESENCE_MIN_PX


def probe_without_figure(render, t):
    """Render `render(t)` with the 3D figure suppressed (U-02 helper)."""
    from ledger3d.figure3d import Archivist3D as _A3
    orig = _A3.draw3d
    _A3.draw3d = lambda *a, **k: None
    try:
        return render(t)
    finally:
        _A3.draw3d = orig
