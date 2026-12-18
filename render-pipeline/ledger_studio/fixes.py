"""S6 fixes — one measurable change per review flaw ID (Part 2 of the report):

  H1  the shipped film failed its own layout gate (1,096 "principal overlaps
      hours" violations in the cold open): the desk claim box was wider than
      the drawn desk. The claim is now clamped to the drawn mass (x0 >= 1600,
      20 px clear of the hours card) — the gate goes green without moving a
      single drawn pixel.
  E1  network ghost placeholders were square plates that became circles
      (ledger_vfx._ghosts_vfx drew rrect plates for every kind). Network
      satellites now ghost as dashed CIRCLES with their real label — same
      grammar as the revealed node.
  E2  the "focus sweep" ran along the card's BOTTOM edge at 0.55 alpha, under
      the copy — it read as a stray hairline on the decision-ladder cards.
      Moved back to the top edge (vfx F-05 grammar, alpha 0.30) and capped to
      ~2.5 loops per element so it reads as edge lighting, not a rule.
  F1  camera punch could clip a standing presenter at the frame edge: after
      the shipped clamps, an extra pass keeps the whole figure (x +/- 140*scale)
      inside a 24 px margin.
  F2  the presenter's floor rule (y = GROUND+2 = 814) crossed the source line
      (baseline 826, ascenders to ~796) on every scene that has a source.
      The rule now stops 12 px short of the board's left edge when a source
      line will draw.
  F3  the end screen lasted 2.01 s (YouTube end elements need ~20 s):
      END_HOLD 7 -> 20. The film gains 13 s of end card; narration and the
      22.4-minute script are untouched (nothing is shortened).
  F4  one wipe grammar for all 9 chapters: the entry wipe now alternates
      direction by chapter (odd chapters exit rightward).
  C3  pose repairs: the reach crouch held sqy 0.90 for 1.3 s (the "frog
      squat"); softened to 0.94 / 0.95 s with a lighter lean.
  C4  landing weight: the walk-stop settle dip is deeper (0.93) and crossed
      feet glide to a natural stance over ~0.3 s (no pop).
  E3  the statement PART chip was 36 px ink_faint — boosted in the chrome pass
      to an ivory-on-navy pill with a brass border that tracks the camera.
  D1  the room system (rooms.py) is composited under every scene from the
      frame builder below.
"""
from __future__ import annotations

import math
from bisect import bisect_right

from PIL import ImageDraw

from ledger import render as R
from ledger import timeline as T
from ledger.scenes import (Scene, GROUND, STAGE_EDGE, pop_k, tone_col)
from ledger.scenes_a import StatScene
from ledger.style import (W, H, PAL, Canvas, alpha, background, clamp01, ease_in_out,
                          ease_out_cubic, font, ramp, text_width, wrap)
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU
from ledger_director.patches import _cam_v4
from ledger_boost import facing_desk_rect
from ledger_x import patches as X1
from ledger_x2 import core as X2C
from ledger_grading import REACT_FACE, draw_principal_grading  # grading's rebound draw

from . import rooms

ACCENTS = ('brass', 'up', 'down', 'up', 'brass', 'down', 'brass', 'down', 'brass')

# ── F3: a real end card ─────────────────────────────────────────────────────────
T.END_HOLD = 20.0


def _ellip(s, f, max_w):
    if text_width(s, f) <= max_w:
        return s
    while s and text_width(s + '…', f) > max_w:
        s = s[:-1]
    return s + '…'


# ── E1: network ghosts ghost as circles ────────────────────────────────────────
_prev_ghosts = None


def _ghosts_studio(self, cv, L, t: float):
    if self.plan.get('kind') == 'network':
        items = self.plan.get('items') or []
        for e in self.els[1:]:
            if e['t'] <= t or e['t'] - t > 1.6:
                continue
            try:
                idx = int(e.get('key', 'sat-1').replace('sat', ''))
            except ValueError:
                continue
            x0, y0, x1, y1 = e['rect']
            cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
            a = 0.5 + 0.06 * math.sin(t * 2.0 + cx)
            n = 16
            for j in range(n):
                a0 = j * (360.0 / n)
                L.arc(x0, y0, x1, y1, a0, a0 + 9.0, 'brass', width=3, a=a)
            lab = (items[idx].get('title') if 0 <= idx < len(items) else '') or ''
            if lab:
                L.text(cx, cy, _ellip(lab, font('ui', 700, 40), 2 * r - 44), 'ui', 700, 40,
                       'ivory2', anchor='mm', a=a, claim=False)
        return
    return _prev_ghosts(self, cv, L, t)


# ── E2 + F2 + H1: the scene draw, corrected ────────────────────────────────────
def _scene_draw_studio(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = clamp01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u) + 0.006 * math.sin(2 * math.pi * u)
        cv.cam_dx, cv.cam_dy = 1.0 * math.sin(2 * math.pi * t / 9.0), 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        x0 = max(40.0, self.ch.x - 150 * k)
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)
        if self.plan.get('source'):
            x1 = min(x1, 138.0)                     # F2: never cross the source line (x >= 150)
        if x0 < x1:
            L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    if self.els and self.ch is not None:
        act = self.els[self.active(t)]
        x0, y0, x1, y1 = act['rect']
        # E2: brass edge light on the TOP edge, capped to ~2.5 loops
        if (x1 - x0 > 120 and self.ch.x < x0 and act['t'] <= t and t - act['t'] < 4.6):
            w_ = min(260.0, (x1 - x0) * 0.4)
            phase = ((t - act['t']) * 0.55) % 1.0
            sx = x0 - w_ + (x1 - x0 + 2 * w_) * phase
            k_ = math.sin(math.pi * clamp01(phase)) * 0.5
            L.rrect(sx, y0 + 2, sx + w_, y0 + 7, 2, fill='brass_hi', a=0.30 * k_)
    X2C.scene_props(self, cv, L, t)
    X1._ghosts_x(self, cv, L, t)
    bid = self.run.beats[0]['id']
    if bid in X2C.PRINCIPAL_BEATS and t >= 1.2:
        px, psc, pf = X2C.PRINCIPAL_BEATS[bid]
        draw_principal_grading(L, px, GROUND, psc, pf, t)
        rect = facing_desk_rect(px, psc, pf)
        if rect is not None:
            # H1: claim only the drawn desk mass — the shipped box overlapped the
            # hours-card claim by 47 px although the drawings never touch.
            rect = (max(rect[0], 1600.0), rect[1], rect[2], rect[3])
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


# ── F1: the standing presenter never clips at the frame edge ───────────────────
# NOTE: RU._cam_for is NOT a (s, dx, dy) camera — ledger_review_fixes rebinds it
# to a (s, cx, cy) centre-crop contract consumed by _frame_final_vfx. The scene-
# space camera is director's _cam_v4 (what the shipped _frame_up2 calls), so the
# F1 clamp wraps THAT, and the frame builder below calls this wrapper directly.
_prev_cam4 = None


def _cam4_studio(tl, t_abs: float):
    s, dx, dy = _prev_cam4(tl, t_abs)
    if s <= 1.001:
        return (s, dx, dy)
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    ch = getattr(R._G['scenes'].get(i), 'ch', None)
    if ch is None:
        return (s, dx, dy)
    x0 = (ch.x - 140 * ch.scale) * s + dx
    x1 = (ch.x + 140 * ch.scale) * s + dx
    if x0 < 24.0:
        dx += 24.0 - x0
    elif x1 > 1896.0:
        dx -= x1 - 1896.0
    return (s, dx, dy)


# ── F4: the wipe alternates direction by chapter ───────────────────────────────
def _entry_wipe_studio(img, t_rel: float, dur: float = 0.42, flip: bool = False):
    u = clamp01(t_rel / dur)
    if u >= 1.0:
        return img
    e = ease_out_cubic(u)
    if not flip:
        x_edge = (1.0 - e) * (W + 90) - 90            # shipped: exits leftward
        if x_edge <= -90:
            return img
        w = max(0, int(x_edge))
        if w <= 0:
            return img                                 # fully exited: draw nothing
        lo, hi = 0, w
    else:
        l_edge = W - ((1.0 - e) * (W + 90) - 90)       # mirror: exits rightward
        if l_edge >= W - 2:
            return img                                 # fully exited (or last sliver)
        lo, hi = max(0, int(l_edge)), W
    panel = ImageDraw.Draw(img.convert('RGBA'))
    panel.rectangle([lo, 0, hi, H], fill=alpha('wall3', 1.0))
    if flip:
        panel.rectangle([lo, 0, min(lo + 14, W), H], fill=alpha('brass', 0.9))
    else:
        panel.rectangle([max(0, hi - 14), 0, hi, H], fill=alpha('brass', 0.9))
    return img.convert('RGB')


# ── D1 + E3 + F4 live in the frame builder ─────────────────────────────────────
def _frame_up_studio(tl, t: float, chrome: bool = True):
    cv = Canvas(background('neutral'))
    ch_i = next((c['index'] for c in tl.chapters if c['start'] <= t < c.get('end', 1e18)), 0)
    accent = ACCENTS[ch_i % 9]
    s, dx, dy = _cam4_studio(tl, t)
    card = R.card_at(tl, t)
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
    t_rel = t - tl.runs[i].start
    sc = None
    sc_kind = None
    if card is not None:
        card.draw(cv, t)
        img = cv.rgb()
    else:
        rooms.apply(cv, ch_i, accent)               # D1: the room underlay
        sc = R.scene_at(tl, t)
        sc_kind = getattr(sc, 'plan', {}).get('kind')
        sc._cam_override = (s, dx, dy) if (s, dx, dy) != (1.0, 0.0, 0.0) else None
        sc.draw(cv, t)
        sc._cam_override = None
        img = cv.rgb()
        img = _entry_wipe_studio(img, t_rel, flip=bool(ch_i % 2))
    if chrome:
        if card is None and sc_kind not in ('statement', 'end') and not getattr(sc, '_has_kicker', False):
            ch = next((c for c in tl.chapters if c['start'] <= t < c['end']), tl.chapters[-1])
            d = ImageDraw.Draw(img)
            d.text((1848, 60), f"CHAPTER {ch['index'] + 1} / 9  ·  {ch['title']}".upper(),
                   font=font('ui', 700, 40), fill=PAL['ink_faint'], anchor='rs')
        if card is None and sc_kind == 'statement':
            img = _part_chip(img, sc, t_rel, s, dx, dy)
        img = RU.light_sweep(img, t)
        RU._caption(img, t)
    else:
        img = RU.light_sweep(img, t)
    return img


def _part_chip(img, sc, t_rel, s, dx, dy):
    """E3: ivory-on-navy pill replacing the 36 px ink_faint PART chip (tracks the camera)."""
    ci = (getattr(sc, 'run', None).chapter.get('index', 0) + 1) if getattr(sc, 'run', None) else 1
    kc = ramp(t_rel, getattr(sc, 't2', 1.9) + 1.2, 0.6)
    if kc <= 0:
        return img
    label = f'PART {ci} OF 9  ·  THE PRIVATE LEDGER'
    f = font('ui', 700, 40)
    tw = text_width(label, f)

    def X(x):
        return 960 + (x - 960) * s + dx

    def Y(y):
        return 540 + (y - 540) * s + dy

    d = ImageDraw.Draw(img.convert('RGBA'))
    d.rounded_rectangle([X(134), Y(728), X(150 + tw + 40), Y(790)], radius=10,
                        fill=alpha('navy', 0.95 * kc), outline=alpha('brass', 0.9 * kc), width=2)
    d.rectangle([X(150), Y(736), X(166), Y(782)], fill=alpha('brass', kc))
    d.text((X(184), Y(770)), label, font=f, fill=alpha('ivory2', kc), anchor='lm')
    return img.convert('RGB')


# ── C3 + C4: pose repairs ──────────────────────────────────────────────────────
_prev_step = None


def _step_studio(self, dt: float, talking: float = 0.0):
    was_walking = self.move_t0 >= 0 or abs(self.speed) > 6
    _prev_step(self, dt, talking=talking)
    t = self.t
    if self.crouch_t0 >= 0:                          # C3: soften the reach crouch
        e = t - self.crouch_t0
        if 0.0 <= e < 0.95:
            self.sqy.target, self.sqx.target = 0.94, 1.03
            self.bob.target = 8.0 * self.scale
            self.lean.target = 0.08
    if was_walking and self.move_t0 < 0 and abs(self.speed) <= 6 \
            and getattr(self, '_settled', 0) < t - 0.4:
        self._settled = t                            # C4: deeper landing weight
        self.sqy.target = 0.93
        self.sqx.target = 1.03
        self.bob.target = 5.0 * self.scale
    f0, f1 = self.feet                               # C4: uncross glides, never pops
    nat0, nat1 = self.x - 34 * self.scale, self.x + 34 * self.scale
    if f0['plant'] > f1['plant']:
        for f, nat in ((f0, nat0), (f1, nat1)):
            dlt = nat - f['plant']
            if abs(dlt) > 1.0:
                step = dlt * min(1.0, dt * 9.0)
                f['plant'] += step
                f['from'] += step
                f['to'] += step


_prev_frame_up = None


def apply():
    global _prev_ghosts, _prev_cam4, _prev_step, _prev_frame_up
    if _prev_ghosts is not None:
        return
    _prev_ghosts = X1._ghosts_x
    X1._ghosts_x = _ghosts_studio
    Scene.draw = _scene_draw_studio
    _prev_cam4 = _cam_v4                      # scene-space camera (F1 clamp); RU._cam_for untouched
    _prev_step = ArchivistPlus.step
    ArchivistPlus.step = _step_studio
    _prev_frame_up = RU.frame_up
    RU.frame_up = _frame_up_studio
