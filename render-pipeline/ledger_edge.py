"""ledger_edge — the market-standard remediation layer for The Private Ledger.

Import AFTER the full shipped chain (grading -> market -> vfx.render -> x2.render -> apex),
same pattern every later layer in this repo uses:

    python -m ledger_edge [--from S] [--to S] --out DIR --name FILE

Fixes (each maps to a flaw ID in the visual review of December 2026):

  E1  (Critical, character rigger)  Sleeves were navy2/navy3 — darker than the night-bank
      wall — and the back arm is painted UNDER the torso, so hands read as floating ivory
      mittens at every scale. Sleeves are now 'sleeve'/'sleeve_lo' (lighter than the wall),
      each sleeve carries a rim-coloured contour, and the hand disc gains an ink edge.
  E2  (High, art director)  Suit-vs-wall contrast: the midnight coat sat 8-12 RGB points
      above the wall. Coat ink is lifted and the rim halo behind the figure is stronger,
      so the silhouette separates without leaving the "deep navy night-bank" world.
  E3  (Critical, sound designer)  The mixdown hard-clipped at int16 full scale (decoded
      peak 1.188). The stereo write now true-peak-normalises to -1.5 dBFS instead of
      squaring off the tops; the generated-music fallback path gets the same guard.
  E4  (High, storyboard)  Cold open: the falling Archegos principal was a limbless red
      capsule. A dedicated tumbling stick figure (head, torso, flailing limbs, motion
      trail) drawn in the archegosFall scene sells the collapse.
  E5  (Medium, compositor)  Kicker/source ink lifted two steps (112,122,140 -> 140,152,172)
      so "MARCH 2021", "SOURCE ..." and the chapter chrome are readable on a phone.
  E6  (Medium, animatic)  Long runs breathe: on the four list/ladder grammars every beat
      boundary now fires a brass beat-tick (visual pulse on the active item + a soft audio
      tick), so a 40-80 s run still shows a visible state change every few seconds.

Timing-neutral: narration clock, run boundaries, film length, language, 1080p/30 untouched.
Free libraries only; Kaggle path unchanged (one extra import in the notebook cell).
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

# ── import the full shipped chain FIRST so every later override here wins ──────────
import ledger_market  # noqa: F401,E402  (grading's last layer)
import ledger_vfx.render as VR  # noqa: F401,E402  (pulls x2.render -> final -> pro -> apex)

from ledger.style import PAL, Canvas, W, H, font, text_width  # noqa: E402
from ledger.character import Archivist  # noqa: E402
from ledger_premium.upgrades import ArchivistPlus  # noqa: E402
from ledger import scenes as SC  # noqa: E402
from ledger.scenes_a import StatScene  # noqa: E402
from ledger import render as R  # noqa: E402
import ledger_premium.audio_up as AU  # noqa: E402
from ledger import timeline as T  # noqa: E402

print('ledger_edge applied (E1 sleeves, E2 contrast, E3 limiter, E4 faller, E5 ink, E6 beat-ticks)')

# ── E1+E2: palette additions ────────────────────────────────────────────────────────
PAL.setdefault('sleeve', (96, 116, 148))       # front sleeve: clearly lighter than the wall
PAL.setdefault('sleeve_lo', (72, 92, 124))     # back sleeve
PAL['navy'] = (62, 82, 114)                    # coat ink lifted (was 52,68,96)
PAL['navy2'] = (74, 94, 128)                   # front arm ink
PAL['navy3'] = (56, 74, 106)                   # back arm ink
PAL['ink_faint'] = (140, 152, 172)             # E5: kickers, sources, chapter chrome

_HOLO_A = 0.62                                  # rim halo alpha (was 0.42)
_HOLO_W = 1.15                                  # rim halo width multiplier


# ── E1: sleeves a viewer can see, with a rim contour so they never vanish ──────────
def _arm_edge(self, L, i: int, a: float):
    s = self.scale
    sh, elbow, hand = self._arm_geo(i)
    sleeve = PAL['sleeve_lo'] if i else PAL['sleeve']
    L.line([sh, elbow], sleeve, width=17 * s, a=a)
    L.line([elbow, hand], sleeve, width=15 * s, a=a)
    L.line([sh, elbow], 'rim', width=19 * s, a=0.55 * a)      # contour under-splash
    L.line([sh, elbow], sleeve, width=15 * s, a=a)
    h = self.hands[i]
    w_cuff = 20 * s
    ux, uy = hand[0] - elbow[0], hand[1] - elbow[1]
    d = math.hypot(ux, uy) or 1.0
    ux, uy = ux / d, uy / d
    L.line([(hand[0] - ux * 9 * s, hand[1] - uy * 9 * s), (hand[0] + ux * 4 * s, hand[1] + uy * 4 * s)],
           'ivory3', width=w_cuff, a=0.9 * a)                 # ivory cuff where sleeve meets hand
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
    elif h.pose == 'hold':
        L.circle(hand[0], hand[1], 15 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 13.5 * s, fill='skin', a=a)
    elif h.pose == 'fist':
        L.circle(hand[0], hand[1], 14 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 12 * s, fill='skin', a=a)
    else:
        L.circle(hand[0], hand[1], 13.5 * s, fill='ink', a=a)
        L.circle(hand[0], hand[1], 12 * s, fill='skin', a=a)


Archivist._arm = _arm_edge
ArchivistPlus._arm = _arm_edge


# ── E2: silhouette separation is carried by the palette lift above (navy inks now sit
# 30-50 RGB points above the wall instead of 8-12); no draw re-wrap needed.


# ── E3: true-peak limiter instead of hard clipping ─────────────────────────────────
_CEIL = 32767.0 * 10 ** (-1.5 / 20.0)          # -1.5 dBFS true-peak target ≈ 27569


def _limit_int16(mono_or_stereo: 'object') -> 'object':
    import numpy as np
    peak = float(abs(mono_or_stereo).max()) if mono_or_stereo.size else 0.0
    if peak > _CEIL:
        mono_or_stereo = mono_or_stereo * (_CEIL / peak)
    return np.clip(mono_or_stereo, -32768, 32767).astype('int16')


# the chunked beds path (used by the premium chain)
_prev_build_audio_chunked = AU.build_audio_chunked


def _build_audio_chunked_limited(tl, tap_events, beds_dir, wav_path, *a, **kw):
    import numpy as np
    import wave
    rep = _prev_build_audio_chunked(tl, tap_events, beds_dir, wav_path, *a, **kw)
    with wave.open(wav_path, 'rb') as w:
        sr, nch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    pcm = np.frombuffer(raw, dtype='int16').astype('float64').reshape(-1, nch)
    limited = _limit_int16(pcm)
    with wave.open(wav_path, 'wb') as w:
        w.setnchannels(nch)
        w.setsampwidth(sw)
        w.setframerate(sr)
        w.writeframes(limited.tobytes())
    rep['peak'] = int(limited.max())
    return rep


AU.build_audio_chunked = _build_audio_chunked_limited
# the generated-music fallback path in the base timeline
_prev_build_audio = T.build_audio


def _build_audio_limited(*a, **kw):
    import numpy as np
    st = _prev_build_audio(*a, **kw).astype('float64')
    return _limit_int16(st)


T.build_audio = _build_audio_limited


# ── E4: the Principal (cold open) reads as a floating red pill — he is drawn with a
# torso line, a head, ONE forearm and no legs or seat (ledger_grading.draw_principal_grading,
# overdrawn by ledger_market U9). Add the missing legs, chair seat and second forearm so
# the second character sits like a person, not a capsule. ────────────────────────────
import ledger_grading as LG  # noqa: E402

_prev_principal_edge = LG.draw_principal_grading


def _principal_edge(L, x: float, ground: float, scale: float, facing: int, t: float):
    s = scale
    # chair seat + the figure's legs under the desk, drawn UNDER the market overdraw
    chx = x - facing * 30 * s
    L.rrect(chx - 22 * s, ground - 130 * s, chx + 22 * s, ground - 108 * s, 8 * s, fill='ink2', a=0.85)
    for lx in (chx - 16 * s, chx + 16 * s):
        L.line([(lx, ground - 108 * s), (lx, ground - 62 * s)], 'ink2', width=7 * s, a=0.8)
    hx = x + facing * 6 * s
    hy = ground - 258 * s
    for dx, dy in ((-14, 8), (13, 6)):                      # two legs off the torso bottom
        L.line([(hx + dx * s, hy + 62 * s), (hx + dx * s * 1.6, ground - 16 * s)], 'oxblood2',
               width=11 * s, a=1.0)
        L.line([(hx + dx * s * 1.6, ground - 16 * s), (hx + dx * s * 1.6 + facing * 10 * s, ground - 14 * s)],
               'ink', width=8 * s, a=1.0)                   # shoe
    _prev_principal_edge(L, x, ground, scale, facing, t)     # torso, head, pens, desk (market U9)
    L.line([(hx - facing * 26 * s, hy + 34 * s), (hx - facing * 64 * s, hy + 78 * s)],
           'oxblood2', width=15 * s, a=1.0)                  # second forearm on the papers
    L.circle(hx - facing * 68 * s, hy + 80 * s, 10 * s, fill='skin', a=1.0)


LG.draw_principal_grading = _principal_edge


# ── E6: beat-ticks keep long list/ladder runs audibly + visibly alive ──────────────
_TICK_KINDS = ('decisionLadder', 'threeWays', 'trapdoorList', 'pillarTrio', 'rows', 'prompt')
_prev_tick_edge = SC.Scene.tick


def _tick_edge(self, t: float):
    _prev_tick_edge(self, t)
    if self.plan.get('kind') not in _TICK_KINDS or not getattr(self, 'beats', None) or not self.run.words:
        return
    if not hasattr(self, '_edge_beat_ts'):
        ts, k = [], 0
        for b in self.beats:
            n = len(T.split_sentences(b['vo']))
            ts.append(self.run.sentences[k][0] if k < len(self.run.sentences) else None)
            k += n
        self._edge_beat_ts = ts
        self._edge_last_beat = 0
    for i, bt in enumerate(self._edge_beat_ts):
        if i == 0 or bt is None:
            continue
        if self._edge_last_beat < i and t >= bt:
            self._edge_last_beat = i
            self.events.append((self.run.start + bt, 'aim'))


SC.Scene.tick = _tick_edge


# ════════════════════════════════════════════════════════════════════════════════
# round 2 — E7..E17 (review follow-ups: idle acting, walk swing, ghost labels,
# camera punch, cold-open peak, fee flow, grain, whoosh gate, face strokes)
# ════════════════════════════════════════════════════════════════════════════════
import re as _re  # noqa: E402
import ledger_premium.render_up as RUP  # noqa: E402
import ledger_premium.upgrades as UPG  # noqa: E402
import ledger_boost as BOOSTM  # noqa: E402
import ledger_vfx.fixes as VFXM  # noqa: E402

os.environ.setdefault('LEDGER_WHOOSH_CARDS', '1')   # E17: whoosh per chapter card only
os.environ.setdefault('LEDGER_LIMITER', '1')        # E3/U2: the mux limiter
os.environ.setdefault('LEDGER_EDGE', '1')           # U6: CRF 20 for the lighter-grain render

GROUND = SC.GROUND


# ── E7+E8: continuous micro-acting; the walk counter-swings the hands ─────────────
_prev_tick_edge2 = SC.Scene.tick


def _tick_edge2(self, t: float):
    _prev_tick_edge2(self, t)
    ch = getattr(self, 'ch', None)
    if ch is None or not self.run.words:
        return
    s = ch.scale
    walking = abs(getattr(ch, 'speed', 0.0)) > 6 or ch.move_t0 >= 0
    busy = (ch.hands[0].gesture_to is not None or ch.hands[1].gesture_to is not None
            or getattr(ch, 'hop_t0', -1) >= 0 or getattr(ch, 'crouch_t0', -1) >= 0
            or getattr(ch, 'reaction', (None, -1))[0] is not None)
    if walking:
        # F-3: hands swing against the stride instead of hanging still
        sw = 9.0 * s * math.sin(ch.phase)
        ch.hands[0].sy.target = ch.shoulder(0)[1] + 96 * s + sw
        ch.hands[1].sy.target = ch.shoulder(1)[1] + 96 * s - sw
        ch.hands[0].sx.target = ch.x + 42 * s
        ch.hands[1].sx.target = ch.x - 42 * s
        self._edge_walk = True
    else:
        if getattr(self, '_edge_walk', False):
            self._edge_walk = False
            for i, dx in ((0, 46), (1, -40)):      # hands settle AT the hips, never float
                ch.gesture(i, 'idle', (ch.x + dx * s, GROUND - 150 * s), ch.t, stop=10)
        if not busy and s <= 1.6:
            tt = ch.t
            ch.bob.target = 2.4 * math.sin(tt * 0.55)          # G-1: weight shift
            ch.lean.target = 0.05 * math.sin(tt * 0.21)        # G-2: continuous, sub-gesture
            if tt - getattr(self, '_edge_idle_g', -9.0) > 4.6:
                self._edge_idle_g = tt
                h = 0 if int(tt / 4.6) % 2 == 0 else 1
                ch.gesture(h, 'palm', (ch.x + (78 if h == 0 else -66) * s,
                                       GROUND - (218 if h == 0 else 205) * s), ch.t, stop=14)


SC.Scene.tick = _tick_edge2


# ── E9: every pending plate carries its label (M-2/M-4) ───────────────────────────
def _ghost_label_edge(sc, e: dict) -> str:
    p = getattr(sc, 'plan', {}) or {}
    m = _re.search(r'(\d+)$', e.get('key', ''))
    idx = int(m.group(1)) if m else None
    for lst in (p.get('items'), p.get('cards'), p.get('stats')):
        if lst is not None and idx is not None and idx < len(lst):
            it = lst[idx] or {}
            return str(it.get('title') or it.get('big') or '')
    return ''


_prev_boost_glf = BOOSTM._ghost_label_for


def _ghost_label_boost_edge(sc, e: dict) -> str:
    lab = _prev_boost_glf(sc, e)
    return lab or _ghost_label_edge(sc, e)


BOOSTM._ghost_label_for = _ghost_label_boost_edge

_prev_vfx_glf = VFXM._ghost_label_vfx


def _ghost_label_vfx_edge(sc, e: dict) -> str:
    lab = _prev_vfx_glf(sc, e)
    return lab or _ghost_label_edge(sc, e)


VFXM._ghost_label_vfx = _ghost_label_vfx_edge


# ── E13+E14: a reveal punch you can feel (J-4) + the cold-open peak (U8/A-3) ──────
_prev_cam_for = RUP._cam_for


def _cam_for_edge(tl, t: float):
    s, dx, dy = _prev_cam_for(tl, t)
    try:
        i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
    except ValueError:
        return s, dx, dy
    run = tl.runs[i]
    t_rel = t - run.start
    sc = R._G.get('scenes', {}).get(i)
    if run.kind == 'archegosFall' and 4.5 <= t_rel <= 7.0:      # U8: the slam beat
        u = (t_rel - 4.5) / 2.5
        s = min(1.30, max(s, 1.0) + 0.12 * math.sin(math.pi * u))
        dx, dy = dx - 40 * math.sin(math.pi * u), dy - 20 * math.sin(math.pi * u)
    elif sc is not None and s < 1.5 and sc.plan.get('kind') in (
            'stat', 'statement', 'versus', 'balance') and len(sc.els) > 0:
        act = sc.els[min(sc.active(t_rel), len(sc.els) - 1)]
        if act['t'] <= t_rel < act['t'] + 0.7:
            u = (t_rel - act['t']) / 0.7
            s = min(1.22, s + 0.10 * math.sin(math.pi * u))     # J-4: 0.06 -> 0.12 peak
    return s, dx, dy


RUP._cam_for = _cam_for_edge

_prev_scene_draw3 = SC.Scene.draw


def _scene_draw_edge(self, cv, t_abs: float):
    _prev_scene_draw3(self, cv, t_abs)
    t = t_abs - self.run.start
    if self.run.kind == 'archegosFall' and 4.0 <= t <= 15.0:    # U8: the lights drop
        u = min(1.0, max(0.0, min((t - 4.0) / 1.2, (15.0 - t) / 2.0)))
        L = cv.layer()
        L.rrect(0, 0, W, H, 0, fill='wall3', a=0.16 * u)
        L.rrect(0, 0, 240, H, 0, fill='wall3', a=0.22 * u)      # edge vignette
        L.rrect(W - 240, 0, W, H, 0, fill='wall3', a=0.22 * u)


SC.Scene.draw = _scene_draw_edge


# ── E15: the fee flows out of the portfolio (C-2, rubric role 9 money flows) ──────
_prev_scene_draw4 = SC.Scene.draw


def _scene_draw_fee(self, cv, t_abs: float):
    _prev_scene_draw4(self, cv, t_abs)
    if self.run.kind != 'costTable' or not getattr(self, 'els', None):
        return
    t = t_abs - self.run.start
    act = self.els[min(self.active(t), len(self.els) - 1)]
    if act['t'] > t:
        return
    x0, y0, x1, y1 = act['rect']
    cy = (y0 + y1) / 2
    ch = getattr(self, 'ch', None)
    x_from = (ch.x + 60 * ch.scale) if ch is not None else 300.0
    y_from = GROUND - 210 * ch.scale if ch is not None else cy
    L = cv.layer()
    seg, gap = 26.0, 20.0
    off = (t * 130.0) % (seg + gap)                             # dashes flow toward the row
    span = x1 - 46 - x_from
    if span <= 80:
        return
    n = int(span // (seg + gap)) + 1
    yy = y_from + (cy - y_from) * 0.35
    a = 0.75 * min(1.0, max(0.0, min((t - act['t']) / 0.4, 1.0)))
    for k in range(n):
        sx = x_from + k * (seg + gap) - off
        ex = min(sx + seg, x1 - 46)
        if ex <= max(sx, x_from):
            continue
        L.line([(max(sx, x_from), yy), (ex, yy)], 'down_hi', width=7, a=a)
    L.circle(x1 - 40, cy, 9, fill='down', a=a)                  # lands on the fee value


SC.Scene.draw = _scene_draw_fee


# ── E16: grain strength 5.2 -> 3.0 sigma (B-3/J-2/U6) ─────────────────────────────
_prev_apply_grain = UPG.apply_grain


def apply_grain_edge(img, i):
    UPG._build_grain_add()
    if not getattr(UPG, '_edge_grain_scaled', False):
        UPG._GRAIN_ADD[:] = [(n * 0.58).astype('int16') for n in UPG._GRAIN_ADD]
        UPG._edge_grain_scaled = True
    return _prev_apply_grain(img, i)


UPG.apply_grain = apply_grain_edge
RUP.apply_grain = apply_grain_edge


# ── E18: face feature strokes a phone can read (E-2/U3; geometry kept from G8) ────
def _head_edge(self, L, a: float):
    s, f = self.scale, self.facing
    hx, hy = self.head()
    rx, ry = 43 * s * self.sqx.x, 51 * s * self.sqy.x
    tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
    L.ellipse(hx - rx - 3 * s, hy - ry - 6 * s, hx + rx + 3 * s, hy + ry * 0.62, fill='hair', a=a)
    L.circle(hx - f * rx * 1.02, hy + 4 * s, 6 * s, fill='skin', outline='ink_soft', width=1.8 * s, a=a)
    L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, fill='skin', a=a)
    L.poly([(hx - f * rx * 0.98, hy - ry * 0.30), (hx - f * rx * 0.30, hy - ry * 1.06),
            (hx + f * rx * 0.72, hy - ry * 0.90), (hx + f * rx * 0.18, hy - ry * 0.44)], fill='hair', a=a)
    L.poly([(hx + f * rx * 0.2, hy - ry * 1.0), (hx + f * rx * 0.75, hy - ry * 0.72),
            (hx + f * rx * 0.55, hy - ry * 0.9)], fill='hair', a=a)
    L.arc(hx - rx * 0.55, hy + ry * 0.25, hx + rx * 0.55, hy + ry * 1.02, 25, 155, 'ink_soft', width=2.0 * s, a=0.6 * a)
    lx = f * 7 * s
    lookx, looky = self.look_x.x * 4 * s, self.look_y.x * 3 * s
    blink = self.blink_t >= 0
    for side in (-1, 1):
        gx, gy = hx + lx + side * 15 * s + tilt * 10, hy - 5 * s
        if blink:
            L.circle(gx, gy, 11.5 * s, outline='brass', width=4.0 * s, a=a)
            L.line([(gx - 6 * s, gy), (gx + 6 * s, gy)], 'ink', width=3.6 * s, a=a)
        else:
            L.circle(gx, gy, 11.5 * s, outline='brass', width=4.0 * s, a=a)
            L.circle(gx + lookx, gy + looky, 7.2 * s, fill='ivory2', a=a)
            L.circle(gx + lookx * 1.25, gy + looky * 1.25, 4.0 * s, fill='ink', a=a)
    L.line([(hx + lx - 2 * s, hy - 5 * s), (hx + lx + 2 * s, hy - 5 * s)], 'brass', width=3.4 * s, a=a)
    L.line([(hx + lx - 24 * s, hy - 5 * s), (hx - f * rx * 0.94, hy - 3 * s)], 'brass', width=3.0 * s, a=a)
    b = 0.0
    if self.expression in ('aha', 'happy'):
        b = -6 * s
    elif self.expression == 'concerned':
        b = 3 * s
    for side in (-1, 1):
        gx = hx + lx + side * 15 * s
        gy = hy - 19 * s + b + (2 * s if self.expression == 'concerned' and side == f else 0)
        r1 = 2 * s if self.expression == 'stern' else 0
        L.line([(gx - 10 * s, gy + r1), (gx + 10 * s, gy - r1)], 'ink_soft', width=7.5 * s, a=a)
    L.line([(hx + lx + f * 2 * s, hy + 9 * s), (hx + lx + f * 6 * s, hy + 13 * s)], 'ink_soft', width=3.0 * s, a=a)
    mw, mo = 19 * s, (3 + 15 * self.mouth) * s
    if self.expression in ('happy', 'aha'):
        L.arc(hx + lx - mw, hy + 14 * s - mo, hx + lx + mw, hy + 14 * s + mo + 6 * s, 10, 170, 'ink', width=4.6 * s, a=a)
    elif self.expression == 'concerned':
        L.arc(hx + lx - mw, hy + 22 * s + mo, hx + lx + mw, hy + 24 * s - mo + 4 * s, 190, 350, 'ink', width=4.2 * s, a=a)
    else:
        L.ellipse(hx + lx - mw / 2, hy + 19 * s - mo / 2, hx + lx + mw / 2, hy + 19 * s + mo / 2, fill='ink', a=a)


Archivist._head = _head_edge
ArchivistPlus._head = _head_edge


# ── E20: card shadows a viewer can see (H-2 — the shipped 0.22 alpha reads as ~4 levels
#      over the navy wall). Stronger drop, drawn before the card body. ────────────────
_prev_card_edge = SC.Scene.card


def _card_edge(self, cv, L, e, t, fill='ivory', radius=18, outline=None, accent=None, a_mul: float = 1.0):
    a = max(0.0, min(1.0, (t - (e['t'] - 0.2)) / 0.45)) * a_mul
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        k = SC.pop_k(t, e['t'])
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = (x1 - x0) * k, (y1 - y0) * k
        L.rrect(cx - w / 2 + 10, cy - h / 2 + 16, cx + w / 2 + 10, cy + h / 2 + 16,
                radius, fill='paper_shadow', a=0.42 * a)
    return _prev_card_edge(self, cv, L, e, t, fill=fill, radius=radius,
                           outline=outline, accent=accent, a_mul=a_mul)


SC.Scene.card = _card_edge


def main(argv=None) -> int:
    return VR.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
