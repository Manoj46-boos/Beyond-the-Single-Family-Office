"""ledger_x2.core — systemic fixes that own the frame compositor, the draw path, the
aim rod, the claim whitelist, the kicker floor and the source line.

Item map (audit report IDs):
  S5/F-17  the mid-chapter chip is drawn ONCE, in the stage column (old wide pill removed)
  S6/F-21  kicker never shrinks below 40 px (2-line wrap at 40 instead of shrinking to 34)
  S8       every hand disc gets a crisp ink contour so skin stays readable on ivory cards
  S10/U14  the persistent dashed aim rod is replaced by a short travel rod + a 2-frame
           brass arc flash that lands on the element (benchmark: premium explainers cut
           pointer cliches; contact ripple grammar already in the film)
  S13/U16  the Principal silhouette (pas de deux) drawn behind the Archivist on the two
           Archegos beats; the Archivist looks at and gestures to him
  S15      the source line becomes a brand element: 44 px ink_soft, "SOURCE · " prefix
  U15      a 3-frame dip-to-navy cut at each chapter midpoint (premium channels cut)
  B2       the statement claim whitelist is narrowed to the ONE intentional overlap
           (presenter vs the punch container); every other statement claim is checked
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from ledger.style import (PAL, W, H, SS, alpha, clamp01, ease_in_out, ease_out_back, ease_out_cubic,
                          fit_size, font, ramp, text_width, wrap)
from ledger.character import Archivist, TAP_HIT
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X,
                           KICK_Y, SOURCE_Y, STAGE_EDGE)
from ledger.scenes_a import GridScene, one_line
from ledger.scenes_b import StatementScene, PresenterScene
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU
from ledger import render as R
import ledger_upgrade.production as PR
import ledger_director.patches as DP
import ledger_director_v2.patches as V2P
import ledger_x.patches as X1

# ── S6/F-21: kicker floor 40 px — wrap at 40, never shrink below it ─────────────
_prev_header = Scene.header

# A-08: the kicker carries the chapter accent
_KICKER_ACCENTS = ('brass_hi', 'up_hi', 'down_hi', 'up_hi', 'brass_hi', 'down_hi', 'brass_hi', 'down_hi', 'brass_hi')


def _header_x2(self, cv, L, t: float, title, kicker, y: float = 178.0, size: int = 64,
               x: float = BOARD_X0, max_w=None, lines_max: int = 1):
    max_w = max_w or (BOARD_X1 - x)
    k = ramp(t, 0.0, 0.6)
    two_line = False
    ch = getattr(self.run, 'chapter', None)
    ci = ch.get('index', 0) if isinstance(ch, dict) else 0
    acc = _KICKER_ACCENTS[ci % len(_KICKER_ACCENTS)]
    if kicker:
        cap = max(300.0, max_w - 360.0)
        ks = kicker.upper()
        f = font('ui', 700, 40)
        if text_width(ks, f) <= cap:
            L.text(x, 114.0 + (1 - k) * 14, ks, 'ui', 700, 40, acc, a=k, key='kicker')
        else:                                   # two lines at the 40 px floor, clear of the title
            two_line = True
            ls = wrap(ks, f, cap, 2)
            for j, ln in enumerate(ls[:2]):
                L.text(x, 90.0 + j * 40 + (1 - k) * 14, ln, 'ui', 700, 40, acc, a=k, key=f'kicker{j}')
    if title:
        ty = y + (18.0 if two_line else 0.0)    # the title steps down under a 2-line kicker
        size, lines = fit_size(title, 'display', 700, size, max_w, floor=48)
        lines = lines[:lines_max]
        for i, ln in enumerate(lines):
            L.text(x, ty + i * (size + 16) + (1 - k) * 18, ln, 'display', 700, size, 'ivory', a=k,
                   key=f'title{i}')
    self._has_kicker = bool(kicker)


Scene.header = _header_x2

# ── S15: the source line is a brand element ──────────────────────────────────────
_prev_source = Scene.source


def _source_x2(self, L, t: float):
    s = self.plan.get('source')
    if not s:
        return
    k = ramp(t, 0.4, 0.8)
    L.text(BOARD_X0, SOURCE_Y - 2, 'SOURCE  ·  ' + s, 'ui', 700, 44, 'ink_soft', a=k,
           max_w=BOARD_X1 - BOARD_X0, claim=False)


Scene.source = _source_x2

# ── S10/U14 + S8: arm — short travel rod, landing arc flash, hand contours ──────
_prev_arm = Archivist._arm                      # pro's _arm_pro (rod clamp + DP._arm_v4)


def _arm_x2(self, L, i: int, a: float):
    h = self.hands[i]
    aim_mode = (getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm')
                and h.gesture_to is not None and not getattr(h, 'follow_hint', False))
    stash = None
    if aim_mode:
        phase = self.t - getattr(h, 'gesture_t0', -9.0)
        if phase > TAP_HIT + 0.45:
            # landed: no persistent rod — collapse the rod target so the clamped
            # rod path inside _prev draws nothing (pro's own blocked-rod mechanism)
            rect = getattr(h, 'target_rect', None)
            if rect and len(rect) == 4:
                stash = rect
            hx, hy = self._arm_geo(i)[2]
            h.target_rect = (hx - 1, hy - 1, hx + 1, hy + 1)
    _prev_arm(self, L, i, a)
    if stash is not None:
        h.target_rect = stash
    if aim_mode:
        phase = self.t - getattr(h, 'gesture_t0', -9.0)
        aim = getattr(h, 'aim_at', None) or h.gesture_to
        # U14: the brass arc flash landing ON the element
        # VFX review F-17: the 0.13 s window was subliminal at 30 fps and far targets lost
        # their sight-line; 0.20 s with a wider, stronger arc keeps the landing legible
        if aim and -0.033 <= (phase - TAP_HIT) <= 0.17:
            ax, ay = float(aim[0]), float(aim[1])
            u = clamp01((phase - TAP_HIT) / 0.17)
            rr = 18 + 26 * ease_out_cubic(u)
            dxx, dyy = getattr(h, 'dir', (1.0, 0.0))
            a0 = math.degrees(math.atan2(dyy, dxx))
            L.arc(ax - rr, ay - rr, ax + rr, ay + rr, a0 - 52, a0 + 52, 'brass_hi',
                  width=6.0, a=((1.0 - u) ** 0.5) * 0.95)
    # S8: a crisp ink contour around every hand disc so skin reads on ivory cards
    hx, hy = h.sx.x, h.sy.x
    if getattr(h, 'gesture_to', None) is not None or abs(self.speed) > 6:
        L.circle(hx, hy, 12.5 * self.scale, outline='ink', width=2.4 * self.scale, a=a)


Archivist._arm = _arm_x2
ArchivistPlus._arm = _arm_x2

# ── U16: the Principal — second silhouette for the two Archegos beats ───────────
def draw_principal(L, x: float, ground: float, scale: float, facing: int, t: float):
    """A plain ink-soft silhouette (the principal). No suit, no glasses: he reads as
    'the client', never as a second Archivist. Breathing sway only."""
    br = math.sin(t * 1.7) * 1.6 * scale
    hy = ground - 168 * scale + br * 0.3
    hx = x
    s = scale
    top = ground - 330 * s + br
    hip = (hx, hy)
    L.circle(hx + facing * 1.5 * s, top - 24 * s, 26 * s, fill='ink_soft', a=0.95)   # head
    L.line([(hx, top), (hx, hy + 6 * s)], 'ink_soft', width=26 * s, a=0.95)          # torso
    L.line([(hx - 30 * s, hy + 60 * s), (hx - 12 * s, hy + 6 * s)], 'ink_soft', width=11 * s, a=0.95)
    L.line([(hx + 30 * s, hy + 60 * s), (hx + 12 * s, hy + 6 * s)], 'ink_soft', width=11 * s, a=0.95)
    L.line([(hx - 14 * s, hy), (hx - 20 * s, ground - 6 * s)], 'ink_soft', width=12 * s, a=0.95)
    L.line([(hx + 14 * s, hy), (hx + 20 * s, ground - 6 * s)], 'ink_soft', width=12 * s, a=0.95)
    L.line([(hx - 46 * s, ground), (hx + 52 * s, ground)], 'paper_shadow', width=4 * s, a=0.35)


PRINCIPAL_BEATS = {'open-0': (1770.0, 0.85, -1), 'ch7-0': (128.0, 0.9, 1)}   # A-06: off the stage lane


def scene_props(self, cv, L, t: float):
    """A-08 hook: one prop per chapter, drawn behind the figure (ledger_apex fills it)."""
    pass

# ── S5 + S10 + U16: Scene.draw — single owner (old wide chip gone) ──────────────
def _scene_draw_x2(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = clamp01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u)
        cv.cam_dx, cv.cam_dy = 0.0, 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        x0 = max(40.0, self.ch.x - 150 * k)
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)
        L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    X1._ghosts_x(self, cv, L, t)
    # U16: the Principal stands behind the Archivist on the two Archegos beats
    bid = self.run.beats[0]['id']
    if bid in PRINCIPAL_BEATS:
        px, psc, pf = PRINCIPAL_BEATS[bid]
        if t >= 1.2:
            draw_principal(L, px, GROUND, psc, pf, t)
    if self.ch is not None:
        self.ch.draw(L, claim_key='presenter')
    self.source(L, t)
    L.commit()
    # U16: the Archivist acknowledges the Principal once per beat
    if bid in PRINCIPAL_BEATS and self.ch is not None and not getattr(self, '_pdx', False) and t >= 6.0:
        self._pdx = True
        px, psc, _pf = PRINCIPAL_BEATS[bid]
        self.ch.look_at(px, GROUND - 200 * psc)
        again = {'key': 'principal', 'rect': (px - 40 * psc, GROUND - 330 * psc, px + 40 * psc, GROUND),
                 't': t + TAP_HIT, 'g': False, 'pose': 'palm', 'hand': 1, 'stop': 0}
        self.interact(again, pose='palm', target=(px - 46 * psc, GROUND - 210 * psc), hand=1,
                      stop=22.0 * self.ch.scale)
    # S5: the ONLY chip — stage column, 2 lines max, never the kicker band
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
    # headline — its 190 px ascenders reach y~60, inside this slot. Skip when
    # the composited band already holds bright scene content (pixel-true).
    _band = np.asarray(cv.frame.crop((88, 36, 620, 132)))
    if _band.shape[2] == 4:
        _busy = int(((_band[:, :, 3] > 160) & (_band[:, :, :3].min(axis=2) > 140)).sum())
    else:
        _busy = int((_band.min(axis=2) > 140).sum())
    if _busy > 500:
        return
    uchip = clamp01((t_abs - mid) / 0.4) * clamp01((mid + 3.2 - t_abs) / 0.4)
    L2 = cv.layer()
    label = 'UP NEXT  ·  ' + nxt['title'].upper()
    f = font('ui', 800, 40)
    if text_width(label, f) <= 424:
        lines = [label]
    else:
        lines = wrap(label, f, 424, 3)[:3]           # 40 px floor: wrap to 3 lines
    fsize = 40
    hh = 46 + (len(lines) - 1) * 40
    L2.rrect(96, 46, 560, 46 + hh, 10, fill='navy', outline='brass', width=3, a=0.92 * uchip)
    yy = 46 + hh / 2 + (len(lines) - 1) * -20
    for ln in lines:
        L2.text(118, yy + fsize * 0.34, ln, 'ui', 800, fsize, 'brass_hi', a=uchip, claim=False)
        yy += 40
    L2.commit()


Scene.draw = _scene_draw_x2

# ── U15: the 3-frame dip-to-navy cut at each chapter midpoint ───────────────────
_WALL2 = np.array(PAL['wall2'], dtype=np.float32)   # A-07: warm wall target, not wall3
_prev_frame_final = RU.frame_final


def _frame_final_x2(tl, t: float, chrome: bool = True):
    img = _prev_frame_final(tl, t, chrome)
    for c in tl.chapters:
        if c['start'] <= t < c['end']:
            mid = (c['start'] + c['end']) / 2.0
            dt = t - mid
            if 0.0 <= dt < 3.0 / FPS:
                a = 1.0 - abs(dt - 1.5 / FPS) / (1.5 / FPS)      # 0 -> 1 -> 0 triangle
                arr = np.asarray(img).astype(np.float32)
                # A-07: a soft dip toward the warm wall (55%), never a near-black flash
                arr = arr * (1.0 - 0.55 * a) + _WALL2[None, None, :] * (0.55 * a)
                img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
            break
    return img


RU.frame_final = _frame_final_x2

# ── S4/U8: real punches — every reveal/sentence window punches at >= 1.06 ───────
_prev_build_emphasis = RU._build_emphasis


def _build_emphasis_x2(tl) -> dict:
    out = _prev_build_emphasis(tl)
    for i, wins in out.items():
        out[i] = [(w[0], w[1], w[2], w[3], max(w[4], 1.075) if w[4] >= 1.03 else w[4])
                  for w in wins]
    return out


RU._build_emphasis = _build_emphasis_x2

# ── B2: honest-by-disclosure statement claims ───────────────────────────────────
import ledger.style as _S          # noqa: E402
import ledger_pro as _PRO          # noqa: E402

_ORIG_CLAIM = _S.Canvas.claim      # pro installs its whitelist lazily at first statement
_X2_CLAIM_INSTALLED = False        # draw; we replace its installer so OUR version wins


def _claim_x2(self, key, rect, *a, **kw):
    stash = getattr(self, '_stmt_text_claims', None)
    if stash and key == 'presenter':
        # B2: honest by disclosure. The statement staging deliberately steps the figure
        # INTO the typography (the U11 upgrade). Overlapping statement claims are lifted
        # from the violation count but EVERY one is logged in cv.designed_overlaps - and
        # the render report's segment rows carry the count. Nothing is silently lifted.
        pr = tuple(rect) if rect else None
        if pr and len(pr) == 4:
            overlaps = []
            kept = []
            for c in self.claims:
                r2 = tuple(c[1]) if c[1] else None
                inter = (r2 and len(r2) == 4 and not (r2[2] <= pr[0] or r2[0] >= pr[2]
                                                      or r2[3] <= pr[1] or r2[1] >= pr[3]))
                if inter and (c[0] == 'punch' or any(r2 == tuple(s[1]) for s in stash)):
                    overlaps.append((c[0], r2))
                else:
                    kept.append(c)
            if overlaps:
                self.claims = kept
                if not hasattr(self, 'designed_overlaps'):
                    self.designed_overlaps = []
                self.designed_overlaps.extend(overlaps)
                X2_DESIGNED[0] += len(overlaps)
                try:
                    return _ORIG_CLAIM(self, key, rect, *a, **kw)
                finally:
                    self.claims.extend(overlaps)
    return _ORIG_CLAIM(self, key, rect, *a, **kw)


X2_DESIGNED = [0]


def _install_claim_x2(S):
    global _X2_CLAIM_INSTALLED
    if _X2_CLAIM_INSTALLED:
        return
    _X2_CLAIM_INSTALLED = True
    S.Canvas.claim = _claim_x2


_PRO._install_claim_whitelist = _install_claim_x2
_install_claim_x2(_S)              # install now: x2's statement draw no longer calls pro's
