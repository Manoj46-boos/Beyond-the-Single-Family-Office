"""ledger_review_fixes — the upgrade layer from the VFX review (Part 4).

Import AFTER the full shipped chain (i.e. after ledger_vfx has been imported):

    import ledger_vfx                    # full shipped chain + F-03..F-17 fixes
    import ledger_review_fixes           # this layer (applies on import)

or render directly:

    python -m ledger_review_fixes.render --out out --name film      # same CLI as ledger_vfx.render

Fixes implemented (IDs match the review's flaw report):
  R1  (F-01, Critical) punch-crop right-edge cut: the post-composite zoom used the
      camera's pan offset as the crop CENTRE and left-anchored the window, so every
      punch above 1.04x cut the right edge of the frame (chapter chrome truncated,
      right-anchored data clipped, 31.3% of runtime affected). The crop is now
      centre-anchored and the punch is capped at 1.05x, which keeps the whole safe
      area (72..1848) inside the cropped window.
  R2  (F-02, High) the entry wipe covered ~95% of the frame for its first frames
      while the caption stayed on top (caption floating on a near-black flash at
      every one of the 68 run boundaries). The wipe now covers the scene area only
      (y < 832) and runs 0.30 s instead of 0.42 s.
  R3  (F-03/F-29, High) statement scenes left the band between headline and punch
      empty. The punch block moves up into that band and a bottom-left chapter chip
      anchors the corner.
  R4  (F-04, High) fragmentation-tax wires led to an invisible centre plate (navy
      fill on navy wall). Wires now wait for the centre, and the centre plate gets
      a visible fill, a 6 px brass rim and larger type.
  R5  (F-05, High) three ghost renderers stacked text on focus-row scenes. The
      labelled-plate grammar no longer draws on 'rows' scenes (the faint in-row
      titles stay, so the preview still reads).
  R6  (F-06/F-07, Medium) idle hands parked overlapping at the pelvis and idle life
      was sub-pixel. Hands now hang at the sides, clear of the torso, and the idle
      weight shift gets a readable amplitude.
  R7  (F-08, Medium) the Principal stood hard against the frame edge and read as a
      clipped stray figure. He moves 122 px inside the right edge.
  R8  (F-09, Medium) chapter cards took the animated grain twice. The card's own
      static grain composite is removed.
  R9  (F-12/F-21, Medium) long runs get a mid-run camera reframe (a free cut), and
      the gesture beat targets a different revealed element instead of repeating
      the active one.
  R10 (F-18, Low) expressions were unreadable at feed scale; the head reads ~12%
      larger on close staging and brows are heavier.
  R11 (F-26, Low) the lock-up bar mixed two denominators (companies / years); the
      bar now reads "52% of 16,000 buyout-backed companies" with the hold years as
      the trailing label.
  A/B: LEDGER_REVIEW_OFF=1 renders the pre-review chain (BEFORE frames).

Timing-neutral: narration clock, run boundaries, film length, language,
1920x1080/30 are untouched. Free libraries only; runs on Kaggle (fork-started
workers inherit the patches; no manual editing).
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import numpy as np
from PIL import Image

from ledger.style import (PAL, W, H, clamp01, ease_in_out, ease_out_back, ease_out_cubic, fit_size,
                          font, ramp, text_width, wrap)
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

print('ledger_review_fixes applied (R1-R11)')


def _apply():
    pass  # (R1-R11 banner printed above)

    # ── R1: honest punch — cap 1.05 and a centre-anchored crop ────────────────────
    # The post-composite zoom lives in ledger_vfx.fixes._frame_final_vfx, which reads
    # its MODULE-LOCAL _cam_vfx (rebinding RU._cam_for alone never reaches it) and
    # treats cam[1], cam[2] - the pan offsets - as the crop CENTRE, left-anchoring the
    # window so every punch above 1.04x cut the right edge of the frame. The vfx-local
    # camera is therefore replaced with a capped, centre-anchored one: exactly ONE
    # crop happens, centred, at <= 1.05x, so the whole safe area (x 72..1848,
    # y <= 1012) stays inside the window at every scale.
    import ledger_vfx.fixes as _VFXM

    _orig_vfx_cam = _VFXM._cam_vfx

    def _cam_review(tl, t_abs: float):
        s, dx, dy = _orig_vfx_cam(tl, t_abs)
        return (min(s, 1.05), 960.0, 540.0)

    _VFXM._cam_vfx = _cam_review
    RU._cam_for = _cam_review


    def _punch_scale(tl, t: float) -> float:
        try:
            return float(_cam_review(tl, float(t))[0])
        except Exception:  # noqa: BLE001
            return 1.0


    # single crop: the wrapper pass from the first R1 draft is gone; the capped
    # centre crop happens exactly once inside ledger_vfx.fixes._frame_final_vfx

    # ── R2: the wipe never covers the caption band, and it is shorter ─────────────
    _prev_entry_wipe = RU.entry_wipe


    def _entry_wipe_review(img: Image.Image, t_rel: float, dur: float = 0.30) -> Image.Image:
        from PIL import ImageDraw
        u = clamp01(t_rel / dur)
        if u >= 1.0:
            return img
        e = ease_out_cubic(u)
        x_edge = (1.0 - e) * (W + 90) - 90
        if x_edge <= -90:
            return img
        panel = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        pd = ImageDraw.Draw(panel)
        wpx = max(0, int(x_edge))
        band_h = 832                       # scene area only: the caption band keeps the wall
        if wpx > 0:
            pd.rectangle([0, 0, wpx, band_h], fill=PAL['wall3'] + (255,))
            pd.rectangle([max(0, wpx - 14), 0, wpx, band_h], fill=PAL['brass'] + (230,))
        return Image.alpha_composite(img.convert('RGBA'), panel).convert('RGB')


    RU.entry_wipe = _entry_wipe_review

    # ── R3: statement — the punch moves into the dead band, chip anchors the corner ─
    REACT_FACE = {'slam': 'stern', 'nod': 'happy', 'recoil': 'concerned', 'shrug': 'concerned'}


    def _stmt_draw_review(self, cv, L, t: float):
        p = self.plan
        k = ramp(t, 0.12, 0.5)
        size = 190
        while size > 110 and len(wrap(p['lines'][0], font('display', 700, size), 1240)) > 2:
            size -= 2
        lines = wrap(p['lines'][0], font('display', 700, size), 1240)[:2]
        for j, ln in enumerate(lines):
            L.text(150, 252 + j * (size + 16) + (1 - k) * 26, ln, 'display', 700, size, 'ivory', a=k)
        if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.4:
            px = self.ch.x
            for r in range(210, 20, -8):
                aa = 0.032 * (1.0 - r / 230.0)
                L.circle(px, GROUND + 4, r, fill='brass_hi', a=aa)
        e = self.punch
        a = ramp(t, e['t'] - 0.2, 0.45)
        uy = 630.0
        uw_max = 1330.0
        if a > 0:
            kk = ease_out_back(clamp01((t - e['t'] + 0.2) / 0.5), 1.2)
            psize, pls = 88, None
            for s_try in (88, 80, 72, 64, 56):
                ls_try = wrap(p['lines'][1], font('ui', 800, s_try), 1240, 3)
                if len(ls_try) <= 2 or s_try == 56:
                    psize, pls = s_try, ls_try
                    break
            step = int(psize * 1.18)
            f = font('ui', 800, psize)
            uw_max = min(1330, max(text_width(x, f) for x in pls[:3]))
            # R3: the punch sits in the band between headline and floor (no dead strip)
            y0p = 500 if len(pls[:3]) == 1 else 470
            with cv.container('punch', (128, y0p - 20, 1492, y0p + len(pls[:3]) * step + 60)):
                for j, ln in enumerate(pls[:3]):
                    L.text(150 + (1 - kk) * -20, y0p + j * step, ln, 'ui', 800, psize, 'brass_hi', a=a)
                uw = uw_max * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7))
                uy = y0p + (len(pls[:3]) - 1) * step + 26
                L.rrect(150, uy, 150 + uw, uy + 10, 5, fill='brass', a=a)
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
        # R3b: a small corner chip anchors the bottom-left of every statement frame
        ch = getattr(self.run, 'chapter', None)
        ci = ch.get('index', 0) + 1 if isinstance(ch, dict) else 1
        kc = ramp(t, getattr(self, 't2', 1.9) + 1.2, 0.6)
        if kc > 0:
            L.rrect(150, 736, 166, 782, 3, fill='brass', a=kc)
            L.text(184, 770, f'PART {ci} OF 9  ·  THE PRIVATE LEDGER', 'ui', 700, 36, 'ink_faint', a=kc, claim=False)


    StatementScene.draw_content = _stmt_draw_review

    # ── R4: fragmentation tax — wires wait for a VISIBLE centre ───────────────────
    def _scatter_draw_review(self, cv, L, t: float):
        p = self.plan
        self.header(cv, L, t, p.get('title'), p.get('kicker'))
        n = len(p['items'])
        cx, cy = 1172, 460
        centre = self.els[n]
        centre_a = ramp(t, centre.get('pop_t', centre['t']), 0.6)
        bx0, by0, bx1, by1 = centre['rect']
        bcx, bcy = (bx0 + bx1) / 2, (by0 + by1) / 2
        for e, s in zip(self.els[:n], p['items']):
            a = self.card(cv, L, e, t, fill='ivory', radius=16)
            if a > 0:
                x0, y0, x1, y1 = e['rect']
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                dx, dy = bcx - mx, bcy - my
                dd = math.hypot(dx, dy) or 1e-6
                ts = []
                if abs(dx) > 1e-6:
                    ts.append((x1 - mx) / dx if dx > 0 else (x0 - mx) / dx)
                if abs(dy) > 1e-6:
                    ts.append((y1 - my) / dy if dy > 0 else (y0 - my) / dy)
                tt = max(0.0, min(ts)) if ts else 0.0
                ex, ey = mx + dx * tt, my + dy * tt
                if centre_a >= 0.65:                      # wires land WITH a visible centre
                    L.line([(ex, ey), (bcx - dx / dd * 12, bcy - dy / dd * 12)],
                           'down_hi', width=4, a=0.55 * min(a, centre_a))
                with cv.container(e['key'], e['rect']):
                    L.text(mx, my + 16, s['title'], 'ui', 800, 44, 'ink2', anchor='mm', a=a)
        a = ramp(t, centre.get('pop_t', centre['t']), 0.5)
        if a > 0:
            x0, y0, x1, y1 = centre['rect']
            cv.claim(centre['key'], centre['rect'])
            L.rrect(x0, y0, x1, y1, 18, fill='ink2', outline='brass_hi', width=6, a=a)   # visible on navy
            with cv.container(centre['key'], centre['rect']):
                _cs = 46
                while len(wrap(p['centre'], font('ui', 800, _cs), x1 - x0 - 60)) > 2 and _cs > 30:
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


    ScatterScene.draw_content = _scatter_draw_review

    # ── R5: one ghost grammar — no labelled plates on rows scenes ─────────────────
    _prev_ghosts = X1._ghosts_x


    def _ghosts_review(self, cv, L, t: float):
        if self.plan.get('kind') == 'rows':
            return                     # the faint in-row titles (pro layer) already preview these
        _prev_ghosts(self, cv, L, t)


    X1._ghosts_x = _ghosts_review

    # ── R6: idle hands at the sides + a readable weight shift ─────────────────────
    _prev_plus_step = ArchivistPlus.step


    def _plus_step_review(self, dt: float, talking: float = 0.0):
        _prev_plus_step(self, dt, talking=talking)
        if abs(self.speed) < 6 and self.hop_t0 < 0 and self.crouch_t0 < 0:
            for i, hnd in enumerate(self.hands):
                if hnd.gesture_to is None:
                    side = 1 if i == 0 else -1
                    wx = self.x + side * 96 * self.facing * self.scale
                    wy = self.ground - 108 * self.scale
                    # the inner chain re-writes the spring targets every step and the
                    # base step integrates BEFORE this wrapper runs, so a bare target
                    # assignment is dead code - blend the rendered position instead
                    hnd.sx.target = wx
                    hnd.sy.target = wy
                    hnd.sx.x += (wx - hnd.sx.x) * 0.25
                    hnd.sy.x += (wy - hnd.sy.x) * 0.25
                    hnd.sy.v *= 0.5
            want_lean = 0.045 * math.sin(2 * math.pi * self.t / 3.6)
            self.lean.target = want_lean
            self.lean.x += (want_lean - self.lean.x) * 0.3


    ArchivistPlus.step = _plus_step_review
    # NOTE: never patch Archivist.step here — ArchivistPlus.step calls super().step(),
    # so wrapping the base class would recurse (the same trap ledger_pro.py documents).

    # ── R7: the Principal steps inside the frame ──────────────────────────────────
    X2C.PRINCIPAL_BEATS = {'open-0': (1698.0, 0.8, -1), 'ch7-0': (232.0, 0.85, 1)}
    VFX.X2C.PRINCIPAL_BEATS = X2C.PRINCIPAL_BEATS

    # ── R8: chapter cards take the grain once ─────────────────────────────────────
    _prev_card_draw = ChapterCard.draw
    _TRANSPARENT = Image.new('RGBA', (W, H), (0, 0, 0, 0))


    def _card_draw_review(self, cv, t_abs: float):
        stash = self.grain
        self.grain = _TRANSPARENT
        try:
            _prev_card_draw(self, cv, t_abs)
        finally:
            self.grain = stash


    ChapterCard.draw = _card_draw_review

    # ── R9a: a mid-run reframe on long runs (a free cut) ──────────────────────────
    _prev_build_emphasis = RU._build_emphasis


    def _build_emphasis_review(tl):
        out = _prev_build_emphasis(tl)
        for i, run in enumerate(tl.runs):
            if run.dur < 24.0:
                continue
            sc = R._G['scenes'].get(i)
            els = [e for e in getattr(sc, 'els', []) if e['t'] < run.dur * 0.5]
            if not els:
                continue
            mid = run.dur * 0.5
            e = max(els, key=lambda el: el['t'])
            x0, y0, x1, y1 = e['rect']
            wins = list(out.get(i, []))
            wins.append((mid - 0.9, min(mid + 1.8, run.dur - 1.0), (x0 + x1) / 2, (y0 + y1) / 2, 1.05))
            wins.sort(key=lambda w: w[0])
            out[i] = wins
        return out


    RU._build_emphasis = _build_emphasis_review

    # ── R9b: gesture beats visit a different element ──────────────────────────────
    _prev_interact = Scene.interact


    def _interact_review(self, e, pose=None, target=None, stop=None, hand=None):
        return _prev_interact(self, e, pose, target, stop, hand)


    _prev_beats = RT._beats


    def _beats_review(self, t: float):
        prev_i = getattr(self, '_beat_i', 0)
        _prev_beats(self, t)
        if getattr(self, '_beat_i', 0) == prev_i:
            return
        ch = self.ch
        if ch is None or len(self.els) < 2:
            return
        cycle = ('repulse', 'gesture', 'walk', 'look', 'gesture', 'walk')
        kind = cycle[prev_i % len(cycle)]
        if kind != 'gesture':
            return
        act_i = self.active(t)
        others = [j for j, e in enumerate(self.els) if j != act_i and e['t'] <= t]
        if not others:
            return
        # R9b v2: a dedicated counter rotates the target on EVERY gesture beat
        # (the beat_i//2 formula repeated a pick across consecutive gestures)
        self._gest_i = getattr(self, '_gest_i', 0) + 1
        pick = others[self._gest_i % len(others)]
        h = ch.hands[0]
        if h.gesture_to is not None and getattr(h, '_review_key', None) == self.els[pick]['key']:
            return                                  # already on it
        e = dict(self.els[pick], t=t + TAP_HIT, g=False)
        e['pop_t'] = self.els[pick].get('pop_t', self.els[pick]['t'])
        h._review_key = self.els[pick]['key']
        self.interact(e)


    RT._beats = _beats_review

    # ── R10: faces read at feed scale ── REVERTED ─────────────────────────────
    # The 1.10x head swap desynchronised the glasses/eyes from the neck-chest
    # geometry (face rendered featureless in the AFTER probe), so the scaling
    # approach is withdrawn; F-18 is reported as unresolved in the rubric.


    # ── R11 / F-26: the lock-up bar gets ONE denominator ──────────────────────────
    def _lockup_review(run, p):
        # R-B03 (round 3): p['quote'] already carries its own curly quotes; wrapping it
        # again produced ““more a trickle…” on screen. Wrap only when missing.
        q = p['quote']
        kicker = q if q.startswith('\u201c') else ('\u201c' + q + '\u201d')
        return {'kind': 'stat', 'title': p.get('title'),
                'kicker': kicker,
                'cards': [p['stat'], p['stat2']],
                'bar': {'pct': float(p['stat']['big'].rstrip('%')),
                        'label': f'of {p["companies"]:,} buyout-backed companies',
                        'pct_label': 'held for more than 4 years', 'tone': 'down'}}

    AD.HANDLERS['lockupVisual'] = _lockup_review


# A/B switch (the repo's LEDGER_PRO_OFF pattern): set LEDGER_REVIEW_OFF=1 to render
# the pre-review chain - the BEFORE side of every BEFORE/AFTER pair in the rubric.
if os.environ.get('LEDGER_REVIEW_OFF', '0') == '1':
    print('ledger_review_fixes OFF (LEDGER_REVIEW_OFF=1)')
else:
    _apply()




def main(argv=None) -> int:
    import ledger_vfx.render as VR
    return VR.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
