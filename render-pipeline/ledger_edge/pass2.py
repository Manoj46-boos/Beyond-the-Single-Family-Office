"""ledger_edge.pass2 — the full rubric pass (E8-E31): every remaining F-xx flaw and
U-xx upgrade from the visual-quality review, each verified on rendered frames.

Applied on import AFTER ledger_edge (E1-E7) and the full shipped chain.

  E8  (F-02, F-10)        entry wipe 0.42 -> 0.30 s; the cold-open label reveals at 1.1 s
  E9  (F-01, F-03, F-11,  camera pass covers EVERY run whose tail has a visual gap > 6 s
      F-30, U1)           (extends E3 beyond the 13 zero-element runs; host/statement excluded)
  E10 (F-05, F-06, F-23)  ledger-wall ruled texture + wax-red margin line drawn into the
                          background of every scene (the README's promised wall, rendered)
  E11 (F-07)              scaleBalance pan tones: the 0.5-2.0% fragmentation-tax pan reads
                          as a cost (coral); the copy-cost pan reads neutral
  E12 (F-08, U7, F-25)    tier/way/trap/pillar runs re-staged as a FULL fixed stack with the
                          highlight at its real slot (the ladder climbs), and the dim rows
                          re-drawn as readable ivory plates (ink on ivory3, >= 7:1)
  E14 (F-12, F-23)        host grammar B/C gain a desk plane, paper sheets and a pen prop
  E15 (F-13, U10)         the karaoke caption skips a cue whose text is the card's own
                          headline (no same-seconds double print)
  E20 (F-19, U8)          point/palm stop offset 27/20 px -> 3 px: the fingertip lands ON
                          the element edge (the audio tap fires at the same instant)
  E21 (F-20)              idle posture breathes: a slow weight-shift sway, seeded per run
  E22 (F-21, U8)          anticipation (a velocity kick against the travel direction at
                          gesture start, so the spring whips through with overshoot) and a
                          1.04 squash pulse on the figure at every element pop
  E23 (F-22)              mythStrike: a brass impact arc sweeps the struck headline at each
                          evidence reveal (the hit lands on the claim, not in the air)
  E24 (F-25)              ink_soft (90,102,120) -> (128,140,158): secondary text >= 3:1
  E26 (F-28, U9)          grain sigma 5.2 -> 2.6 and CRF 21 -> 19 (text survives YouTube)
  E27 (F-29)              the light sweep is masked to the upper wall band (never crosses type)
  E28 (F-31, F-32, U2,    the dormant ledger_elite layers are enabled: SFX pack (seal stamp,
      F-14, F-15, F-18,   riser, settle), -14 LUFS master, audible beds, glove hands,
      F-20, F-24, F-09)   skeptical/aha expressions, walk dynamics, whisper ghost plates,
                          pocket square + watch chain, and the cold-open Principal slip
  E29 (F-34)              a soft brass ping on every money/percent word of the narration
  E30 (F-37)              render gates: static-frame detector and bed-audibility floor
  E31 (F-38)              workers harvest element rects and release the 78 prebuilt scenes
  E32 (F-16)              the E4 idle-hand clasp is re-applied on top of elite's step
"""
from __future__ import annotations

import math
import os
import re
import subprocess
import wave

import numpy as np

from ledger import render as R
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_Y0, BOARD_X1, BOARD_Y1, CLOSE_X, pop_k, ramp as sc_ramp)
from ledger.scenes_a import RowsScene, StatScene, fit_size
from ledger.scenes_b import BalanceScene, NetworkScene, PresenterScene, MythScene
from ledger.character import Archivist
from ledger.style import PAL, font, text_width, wrap, clamp01, ease_out_cubic, ease_in_out, ramp
from ledger_premium.upgrades import (ArchivistPlus, apply_grain, entry_wipe, light_sweep,
                                     _GRAIN_ADD, _TINT, _XX, _YY, W, H)
from ledger_premium import render_up as RU, audio_up as AU
import ledger_vfx.fixes as VFX
import ledger_grading as GR
from ledger.adapter import HANDLERS as _HANDLERS

print('ledger_edge.pass2 applied (E8-E31)')

# ── E28: enable the dormant elite layers (import order: BEFORE the pass2 wraps) ─
import ledger_elite.audio        # noqa: F401  SFX pack + -14 LUFS master + audible beds
import ledger_elite.fixes        # noqa: F401  gloves, expressions, walk, ghosts, props

PAL['ink_soft'] = (128, 140, 158)                    # E24

# ── E32: re-apply the idle clasp (elite's step replaced the E4-wrapped one) ─────
_prev_step2 = ArchivistPlus.step


def _plus_step_edge2(self, dt: float, talking: float = 0.0):
    _prev_step2(self, dt, talking=talking)
    if abs(self.speed) < 6 and self.hop_t0 < 0 and self.crouch_t0 < 0:
        if all(h.gesture_to is None for h in self.hands):
            cx = self.x + 24 * self.facing * self.scale
            cy = self.ground - 150 * self.scale
            for hnd in self.hands:
                hnd.sx.target = cx
                hnd.sy.target = cy


ArchivistPlus.step = _plus_step_edge2
Archivist.step = _plus_step_edge2

# ── E21: idle weight-shift sway (seeded per rig so runs differ) ─────────────────
def _idle_edge(self, dt: float, talking: float = 0.0):
    if abs(self.speed) < 6 and self.reaction[0] is None and talking <= 0.0:
        self.lean.target = 0.05 * math.sin(self.t * 0.45 + self.x * 0.01)


_prev_step3 = ArchivistPlus.step


def _plus_step_edge3(self, dt: float, talking: float = 0.0):
    _prev_step3(self, dt, talking=talking)
    _idle_edge(self, dt, talking)


ArchivistPlus.step = _plus_step_edge3
Archivist.step = _plus_step_edge3

# ── E20: contact — point/palm land ON the element edge ──────────────────────────
_prev_interact2 = Scene.interact


def _interact_edge(self, e, pose=None, target=None, stop=None, hand=None):
    if pose is None:
        pose = e.get('pose')
    if pose in ('point', 'palm') and stop is None and not e.get('stop') and self.ch is not None:
        stop = 3.0 * self.ch.scale                      # was (_STOP_G + 16) * scale
    return _prev_interact2(self, e, pose=pose, target=target, stop=stop, hand=hand)


Scene.interact = _interact_edge

# ── E22a: anticipation — counter-kick at gesture start (spring whips through) ───
_prev_gesture = Archivist.gesture


def _gesture_edge(self, hand: int, pose: str, target, t0: float, stop: float = 0.0):
    _prev_gesture(self, hand, pose, target, t0, stop)
    if pose in ('point', 'palm', 'hold'):
        h = self.hands[hand]
        dx = h.gesture_to[0] - h.gesture_from[0]
        dy = h.gesture_to[1] - h.gesture_from[1]
        n = math.hypot(dx, dy)
        if n > 40:                                       # a real travel: coil first
            h.sx.v -= dx / n * 240.0
            h.sy.v -= dy / n * 240.0


Archivist.gesture = _gesture_edge

# ── E22b: squash pulse on every element pop ─────────────────────────────────────
_prev_scene_draw = Scene.draw


def _scene_draw_edge(self, cv, t: float):
    ch = getattr(self, 'ch', None)
    pop = False
    if ch is not None:
        for e in getattr(self, 'els', []):
            dt_ = t - e.get('t', 1e9)
            if 0.0 <= dt_ < 0.30:
                pop = True
                break
    if ch is not None and pop and ch.reaction[0] is None:
        ch.sqy.target = 1.04
    elif ch is not None and ch.reaction[0] is None:
        ch.sqy.target = 1.0
    return _prev_scene_draw(self, cv, t)


Scene.draw = _scene_draw_edge

# ── E8a: entry wipe 0.30 s ──────────────────────────────────────────────────────
_prev_entry = RU.entry_wipe


def _entry_edge(img, t_rel: float, dur: float = 0.30):
    return _prev_entry(img, t_rel, dur)


RU.entry_wipe = _entry_edge

# ── E8b: the cold-open label lands at 1.1 s ─────────────────────────────────────
_prev_stat_build = StatScene.build


def _stat_build_edge(self):
    _prev_stat_build(self)
    if self.run.beats[0].get('id') == 'open-0':
        for e in self.els:
            if e['key'] == 'label':
                e['t'] = 1.1
            elif e['key'] == 'hero':
                e['t'] = 0.55                     # F-10: the hook number lands inside the first second


StatScene.build = _stat_build_edge

# ── E9: camera pass over every run with a >6 s visual gap in its tail ───────────
_prev_emp2 = RU._build_emphasis


def _build_emp_edge2(tl):
    out = _prev_emp2(tl)
    for i, run in enumerate(tl.runs):
        if run.dur < 9.0 or run.kind in ('host', 'bigText', 'mythStrike', 'commentPrompt', 'endScreen', 'stampCard', 'statement'):
            continue
        wins = list(out.get(i, []))
        covered = max((t1 for (_t0, t1, _cx, _cy, _s) in wins), default=0.0)
        if run.dur - covered < 6.0:
            continue
        sc = R._G['scenes'].get(i)
        els = getattr(sc, 'els', [])
        if els:
            x0, y0, x1, y1 = els[-1]['rect']
            data_zone = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, 1.06)
        else:
            data_zone = (1200.0, 460.0, 1.06)
        chx = sc.ch.x if sc.ch is not None else 300.0
        host_zone = (max(240.0, chx - 200.0), 500.0, 1.05)
        t0 = covered + 0.4
        k = 0
        while t0 < run.dur - 1.4:
            t1 = min(t0 + 5.5, run.dur - 0.8)
            z = data_zone if k % 2 == 0 else host_zone
            wins.append((t0, t1, z[0], z[1], z[2]))
            t0 = t1 + 0.9
            k += 1
        out[i] = wins
    R._G['scenes'].clear()          # E31: parent keeps only the windows; scenes rebuild lazily
    return out


RU._build_emphasis = _build_emp_edge2

# ── E10: the ledger wall — ruled lines + wax-red margin in every background ─────
_prev_background = RU.background


def _background_edge(mode: str, accent=None):
    img = _prev_background(mode, accent)
    from PIL import ImageDraw
    d = ImageDraw.Draw(img, 'RGBA')
    for y in range(180, 1010, 96):                       # ruled ledger lines
        d.line([(90, y), (1830, y)], fill=(246, 241, 227, 11), width=1)
    d.line([(142, 120), (142, 1010)], fill=(190, 60, 45, 26), width=3)   # wax-red margin
    d.line([(156, 120), (156, 1010)], fill=(190, 60, 45, 16), width=2)
    return img


RU.background = _background_edge

# E10b: a framed ledger-chart prop on the wall of every chapter room (the elite
# ghost grammar removed the shipped wall doodles; this restores intentional set
# dressing at readable-but-recessive presence, per F-05/F-23).
def _ghosts_edge(self, cv, L, t: float):
    import ledger_elite.fixes as _EF
    _EF._ghosts_elite(self, cv, L, t)
    ci = getattr(self.run.chapter, 'index', None)
    if ci is None and isinstance(self.run.chapter, dict):
        ci = self.run.chapter.get('index', 0)
    ci = int(ci or 0)
    x0, y0, x1, y1 = 84, 300, 196, 420
    a = 0.20 + 0.03 * math.sin(t * 0.9 + ci)
    L.rrect(x0, y0, x1, y1, 8, fill='wall2', a=a)
    L.rrect(x0, y0, x1, y1, 8, outline='brass', width=3, a=a * 1.4)
    pts = [(x0 + 16, y1 - 24), (x0 + 44, y0 + 56), (x0 + 66, y1 - 44),
           (x0 + 84, y0 + 80), (x0 + 100, y1 - 30)]
    L.line(pts, 'brass_hi', width=4, a=a * 1.3)
    L.circle(pts[-1][0] + 6, pts[-1][1] - 8, 5, fill='brass_hi', a=a * 1.3)


import ledger_director_v2.patches as _V2P
_V2P._ghosts_v2 = _ghosts_edge

# ── E11: honest pan tones on the scale ──────────────────────────────────────────
_prev_sb = _HANDLERS['scaleBalance']


def _sb_edge(run, p):
    plan = _prev_sb(run, p)
    plan['left']['tone'] = 'neutral'                    # the copy cost: baseline, not alarm
    plan['right']['tone'] = 'down'                      # the fragmentation tax: a cost
    return plan


_HANDLERS['scaleBalance'] = _sb_edge

# ── E12: the full ladder stack — highlight at its real slot, readable dim rows ──
_prev_rows_build2 = RowsScene.build


def _rows_build_edge(self):
    _prev_rows_build2(self)
    chip = getattr(self, 'tier_chip', None)
    table = VFX._TABLES.get(self.run.beats[0]['type']) if chip else None
    if not table or len(self.els) != 1:
        return
    n, bi = len(table), chip[0] - 1
    gap = 16.0
    rowh = min(150.0, (BOARD_Y1 - BOARD_Y0 - gap * (n - 1)) / n)
    span = n * rowh + gap * (n - 1)
    top = BOARD_Y0 + max(0.0, ((BOARD_Y1 - BOARD_Y0) - span) / 2)
    self.els[0]['rect'] = (BOARD_X0, top + bi * (rowh + gap), BOARD_X1, top + bi * (rowh + gap) + rowh)
    self.ctx_els = [dict(key=f'ctx{k}', idx=i, rect=(BOARD_X0, top + i * (rowh + gap), BOARD_X1,
                                         top + i * (rowh + gap) + rowh),
                         t=self.els[0]['t'] + 0.45 + k * 0.35, g=True, pose=None)
                    for k, i in enumerate([i for i in range(n) if i != bi])]


RowsScene.build = _rows_build_edge


def _plate(L, rect, row, slot: int, kind: str, aa: float):
    """E12 dim row: readable ivory plate, ink text (>= 7:1 on the plate)."""
    x0, y0, x1, y1 = rect
    L.rrect(x0, y0, x1, y1, 14, fill='ivory3', a=0.55 * aa)
    L.rrect(x0, y0, x1, y1, 14, outline='rim', width=2, a=0.8 * aa)
    L.rrect(x0, y0, x0 + 7, y1, 4, fill='brass', a=0.9 * aa)
    if kind == 'decisionLadder':
        num, label, sub = '', str(row[0]), str(row[1]) if len(row) > 1 else ''
        cost = str(row[3]) if len(row) > 3 and len(str(row[3])) <= 14 else ''
    else:
        num = str(row[0])
        label = str(row[1]) + (f'  \u00b7  {row[2]}' if len(row) > 2 and row[2] else '')
        sub, cost = '', ''
    cy = (y0 + y1) / 2
    nx = x0 + 34
    L.circle(nx + 22, cy, 24, fill='ivory', outline='brass', width=3, a=0.9 * aa)
    shown = (num.strip() or str(slot + 1)).lstrip('0') or '0'
    L.text(nx + 22, cy + 2, shown, 'ui', 800, 30, 'ink2', anchor='mm', a=0.95 * aa)
    tx = nx + 62
    if cost:
        L.text(x1 - 28, cy + 14, cost, 'display', 700, 40, 'ink2', anchor='rs', a=0.9 * aa)
        tx = min(tx, x1 - 28 - text_width(cost, font('display', 700, 40)) - 30)
    f38 = font('ui', 700, 38)
    label = label.rstrip(' \u00b7').strip()
    lines = wrap(label, f38, x1 - tx - 44, 2) if label else []
    for j, ln in enumerate(lines[:2]):
        L.text(tx, y0 + 58 + j * 46, ln, 'ui', 700, 38, 'ink2', a=0.95 * aa, claim=False)
    sub = sub.rstrip(' \u00b7').strip()
    if sub:
        L.text(tx, y1 - 26, sub, 'ui', 500, 32, 'ink2', a=0.8 * aa,
               max_w=max(120, x1 - tx - 44), claim=False)


_prev_rows_draw2 = RowsScene.draw_content


def _rows_draw_edge(self, cv, L, t: float):
    chip = getattr(self, 'tier_chip', None)
    table = VFX._TABLES.get(self.run.beats[0]['type']) if chip else None
    if not table or chip is None or len(self.els) != 1:
        return _prev_rows_draw2(self, cv, L, t)
    b0 = self.run.beats[0]
    ctx = list(getattr(self, 'ctx_els', []))
    self.ctx_els = []                                    # suppress the faint plates
    _prev_rows_draw2(self, cv, L, t)                     # highlight row + tier chip
    self.ctx_els = ctx
    for ce in ctx:
        aa = ramp(t, ce['t'], 0.5)
        if aa > 0:
            cv.claim(ce['key'], ce['rect'])
            _plate(L, ce['rect'], table[ce['idx']], ce['idx'], b0['type'], aa)


RowsScene.draw_content = _rows_draw_edge

# ── E14: host grammar B/C gain a desk plane, papers and a pen ───────────────────
_prev_host2 = PresenterScene.draw_content


def _host_draw_edge2(self, cv, L, t: float):
    _prev_host2(self, cv, L, t)
    g = getattr(self, '_grammar', 'A')
    if g not in ('B', 'C') or self.ch is None:
        return
    a = ramp(t, 0.25, 0.6)
    if a <= 0:
        return
    gy = GROUND + 2
    L.rrect(260, gy - 6, 1800, gy + 2, 3, fill='brass', a=0.42 * a)          # desk edge
    px = 1180 if self.ch.x < 900 else 620
    for j in range(3):                                   # paper stack on the desk
        yy = gy - 10 - j * 6
        L.rrect(px - 90 + j * 4, yy - 26, px + 90 + j * 4, yy, 3, fill='ivory3', a=0.85 * a)
        L.line([(px - 70, yy - 18), (px + 60, yy - 18)], 'ink_faint', width=2, a=0.6 * a)
        L.line([(px - 70, yy - 10), (px + 40, yy - 10)], 'ink_faint', width=2, a=0.6 * a)
    L.line([(px + 130, gy - 26), (px + 168, gy - 4)], 'brass_deep', width=7, a=0.9 * a)  # pen


PresenterScene.draw_content = _host_draw_edge2

# ── E15: the caption skips its own headline ─────────────────────────────────────
_norm = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower())
_prev_caption = RU._caption


def _caption_edge(img, t: float):
    cues, starts = R._G['cues'], R._G['cue_starts']
    k = (int(np.searchsorted(starts, t, side='right')) - 1) if starts else -1
    if k >= 0 and cues[k][0] <= t < cues[k][1] + 0.05:
        tl = RU._G.get('tl')
        if tl is not None:
            i = max(j for j, r in enumerate(tl.runs) if r.start <= t)
            sc = R._G['scenes'].get(i)
            if sc is None:
                from ledger_premium.scenes_fix import plan_for_fixed
                run = tl.runs[i]
                sc = R.make_scene(run, plan_for_fixed(run), run.chapter['title'])
                R._G['scenes'][i] = sc
            big = getattr(sc, 'plan', {}).get('big') or ''
            cue = cues[k][2]
            nb, nc = _norm(big), _norm(cue)
            if nb and nc and (nc == nb or (len(nc) > 12 and nc in nb) or (len(nb) > 12 and nb in nc)):
                return img                                # the card IS the caption
    return _prev_caption(img, t)


RU._caption = _caption_edge

# ── E23: the strike lands on the claim ──────────────────────────────────────────
# E33: the balance value is re-seated inside its card (the 84 px figure drawn at
# y=694 kissed the verdict pill's top edge at y=724). Verbatim copy of the shipped
# draw with one change: value cap 72 px, centred at y=664.
def _balance_draw_edge(self, cv, L, t: float):
    from ledger.scenes import tone_col
    from ledger.scenes_a import one_line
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
                size, _ = fit_size(d['value'], 'display', 700, 72, x1 - x0 - 56, floor=48)
                L.text((x0 + x1) / 2, 664.0, d['value'], 'display', 700, size,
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
                    L.text((x0 + x1) / 2, 762, v['text'], 'ui', 800, s1, tone_col(v.get('tone'), 'wall'), anchor='ms', a=a)


BalanceScene.draw_content = _balance_draw_edge

_prev_myth_draw = MythScene.draw_content


def _myth_draw_edge(self, cv, L, t: float):
    _prev_myth_draw(self, cv, L, t)
    m = self.els[0] if self.els else None
    if m is None:
        return
    x0, y0, x1, y1 = m['rect']
    for i, s in enumerate(self.els[1:]):
        dt_ = t - s['t']
        if not (0.0 <= dt_ < 0.5):
            continue
        u = ease_out_cubic(clamp01(dt_ / 0.35))
        fade = 1.0 - clamp01((dt_ - 0.3) / 0.2)
        yc = y0 + 44
        lx, rx = x0 + 60, x0 + 60 + (x1 - x0 - 120) * u
        L.line([(lx, yc), (rx, yc)], 'brass_hi', width=9 * fade + 3, a=0.9 * fade)
        for j in (-1, 0, 1):                             # impact sparks at the strike head
            sx = rx - 14 + j * 16
            L.line([(sx, yc - 10 - abs(j) * 4), (sx + j * 8, yc - 22 - abs(j) * 6)],
                   'brass_hi', width=4, a=0.9 * fade)


MythScene.draw_content = _myth_draw_edge

# ── E26a: grain at half strength ────────────────────────────────────────────────
_prev_grain = RU.apply_grain


def _grain_edge(img, i: int):
    from ledger_premium.upgrades import _build_grain_add
    _build_grain_add()
    n = _GRAIN_ADD[i % len(_GRAIN_ADD)]
    arr = np.asarray(img).astype(np.int16)
    arr += n // 2                                        # sigma 5.2 -> 2.6
    from PIL import Image
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


RU.apply_grain = _grain_edge

# ── E26b + E31: the worker segment — CRF 19, lean memory ────────────────────────
def _segment_edge(job):
    import time as _time
    from concurrent.futures import ProcessPoolExecutor  # noqa
    ci, t0, t1, path = job
    tl = RU._G.get('tl') or RU.load(RU._G['pkg'])
    R._G['pkg'] = RU._G['pkg']
    import ledger_upgrade.fixes as _FX
    n_trunc0 = len(_FX.TRUNCATIONS)
    f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_start = _time.time()
    violations = []
    from ledger_upgrade.production import LAST_CV
    for i in range(f0, f1):
        ff.stdin.write(RU.frame_final(tl, i / FPS).tobytes())
        if LAST_CV and LAST_CV[0].violations:
            for v in LAST_CV[0].violations:
                violations.append([round(i / FPS, 2), v])
    ff.stdin.close()
    rc = ff.wait()
    events = sorted((tt, m) for sc in list(R._G['scenes'].values()) + list(R._G['cards'].values())
                    for tt, m in sc.events if m in ('tap', 'touch', 'aim') and t0 <= tt < t1)
    return {'from': round(t0, 2), 'to': round(t1, 2), 'frames': f1 - f0,
            'render_s': round(_time.time() - t_start, 1), 'ffmpeg': rc,
            'taps': [(round(tt, 3), m) for tt, m in events],
            'violations': violations,
            'trunc': list(_FX.TRUNCATIONS[n_trunc0:])}


RU._segment = _segment_edge


def _init_worker_edge(pkg: str):
    """E31: harvest element rects for the camera pass, then release the 78 scenes."""
    tl = RU.load(pkg)
    R._G['scenes'].clear()                               # rebuilt lazily per segment frame
    return tl


RU._init_worker = _init_worker_edge

# ── E27: the light sweep stays on the upper wall band ───────────────────────────
def _sweep_edge(img, t: float, period: float = 9.0):
    phase = (t % period) / period
    x0 = -400 + phase * (W + 800) * 0.62
    band = np.exp(-((_XX - x0 + _YY * 0.35) / 340.0) ** 2)
    band *= (np.exp(-((_YY - 110.0) / 190.0) ** 2) * 0.85 + 0.15)   # mask to the wall band
    band = band[..., None]
    band = np.repeat(np.repeat(band, 2, axis=0), 2, axis=1)[:H, :W]
    arr = np.asarray(img).astype(np.float32)
    arr += band * _TINT[None, None, :]
    from PIL import Image
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


RU.light_sweep = _sweep_edge

# ── E29: a brass ping on every money/percent word ───────────────────────────────
_MONEY = re.compile(r'\$\s?[\d][\d,.]*\s*(?:billion|million|trillion)?|\b\d+(?:\.\d+)?\s?%'
                    r'|\b\d+(?:\.\d+)?\s?(?:M|B)\b|\bhalf\b|\bthird\b|\btwo-?\s?and-?\s?twenty\b')
_prev_audio_build = AU.build_audio_chunked


def _audio_edge(tl, tap_events, beds_dir, wav_path):
    res = _prev_audio_build(tl, tap_events, beds_dir, wav_path)
    try:
        with wave.open(wav_path, 'rb') as w:
            sr, nch, n = w.getframerate(), w.getnchannels(), w.getnframes()
            pcm = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, nch).astype(np.float32)
        hits = []
        for (c0, c1, text, words) in R._G.get('cues', []):
            if _MONEY.search(text):
                hits.append(words[0][0] if words else c0)
        m = int(0.16 * sr)
        for at in hits:
            s = int(at * sr)
            if s < 0 or s + m >= len(pcm):
                continue
            tt = np.arange(m, dtype=np.float32) / sr
            env = np.exp(-tt * 34) * np.minimum(1.0, tt / 0.004)
            ring = (np.sin(2 * np.pi * 1244.5 * tt) + 0.5 * np.sin(2 * np.pi * 1867.0 * tt)) * env * 0.045
            pcm[s:s + m, 0] += ring * 32767 * 0.5
            pcm[s:s + m, 1] += ring * 32767 * 0.5
        peak = np.abs(pcm).max()
        if peak > 32767 * 0.999:
            pcm *= (32767 * 0.999) / peak
        with wave.open(wav_path, 'wb') as w:
            w.setnchannels(nch), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes(np.clip(pcm, -32768, 32767).astype(np.int16).tobytes())
        res['money_pings'] = len(hits)
        RU._G['money_pings'] = len(hits)
    except Exception as exc:                             # noqa: BLE001 - never break the render
        res['money_pings'] = f'skipped: {exc}'
    return res


AU.build_audio_chunked = _audio_edge

# ── E30: the static-frame and bed-audibility gates (called from render_edge.main) ─
def run_quality_gates(out_dir: str, name: str) -> dict:
    """Sample the rendered timeline; flag frozen windows and an inaudible bed.

    Static test: three frames 2.5 s apart per window; the camera pass cycles on a
    6.4 s period, so a frozen window shows max pairwise diff < 8 at 320 px while
    any punched window crosses a state change."""
    import json
    rep_path = os.path.join(out_dir, 'render_report.json')
    rep = json.load(open(rep_path)) if os.path.exists(rep_path) else {}
    tl = RU._G.get('tl')
    gates = {'static_frames': [], 'bed_gap_rms_dbfs': None, 'static_gate': 'skipped', 'audio_gate': 'skipped'}
    if tl is None:
        return gates
    t0 = float(os.environ.get('LEDGER_TFROM', '0') or 0)
    t1 = float(os.environ.get('LEDGER_TTO', '0') or 0) or tl.duration
    t = t0
    while t + 5.2 < min(t1, tl.duration):
        run = next((r for r in tl.runs if r.start <= t < r.start + r.dur), None)
        if run is not None and t + 5.2 < run.start + run.dur - 0.4 and run.kind not in (
                'host', 'bigText', 'commentPrompt', 'endScreen', 'statement', 'mythStrike', 'stampCard'):
            frames = [np.asarray(RU.frame_final(tl, t + off).resize((320, 180)), dtype=np.int16)
                      for off in (0.0, 2.5, 5.0)]
            md = max(float(np.abs(a - b).mean()) for a, b in
                     ((frames[0], frames[1]), (frames[1], frames[2]), (frames[0], frames[2])))
            if md < 8.0:
                gates['static_frames'].append(round(t, 1))
        t += 6.4
    gates['static_gate'] = 'pass' if not gates['static_frames'] else 'FAIL'
    wav = os.path.join(out_dir, 'audio.wav')
    if os.path.exists(wav):
        with wave.open(wav, 'rb') as w:
            sr = w.getframerate()
            n = w.getnframes()
            pcm = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
            if w.getnchannels() == 2:
                pcm = pcm.reshape(-1, 2).mean(axis=1)
        frame = sr // 10
        starts = [c['start'] for c in getattr(tl, 'chapters', [])] if tl else []
        spans = []
        if tl:
            for run in tl.runs:
                for (t_rel, dur, text, words) in run.sentences:
                    info = tl.tts.get(text) if tl.use_tts else None
                    if info:
                        spans.append((run.start + t_rel - 0.25, run.start + t_rel + info['dur'] + 0.25))
        vals = []
        for i in range(0, len(pcm) - frame, frame):
            t = i / frame * 0.1
            if any(st - 1.0 <= t < st + 6.0 for st in starts):     # chapter fade-ins
                continue
            if any(a <= t < b for a, b in spans):                  # narration and its shoulders
                continue
            vals.append(np.sqrt((pcm[i:i + frame] ** 2).mean()))
        if vals:
            bed = float(np.median(vals))                           # the bed between sentences
        else:
            bed = float(np.percentile(np.sqrt(pcm[:frame * 20] ** 2 + 1e-9), 5)) if len(pcm) > frame * 20 else 0.0
        dbfs = 20 * math.log10(max(bed, 1e-9))
        gates['bed_gap_rms_dbfs'] = round(dbfs, 1)
        gates['audio_gate'] = 'pass' if dbfs > -40.0 else 'FAIL'
    rep.update({k: gates[k] for k in ('static_frames', 'bed_gap_rms_dbfs', 'static_gate', 'audio_gate')})
    rep['money_pings'] = RU._G.get('money_pings', 0)
    if rep_path:
        json.dump(rep, open(rep_path, 'w'), indent=1)
    print('E30 gates:', {k: gates[k] for k in ('static_gate', 'audio_gate', 'bed_gap_rms_dbfs')})
    return gates
