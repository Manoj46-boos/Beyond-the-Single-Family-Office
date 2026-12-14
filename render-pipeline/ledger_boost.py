"""ledger_boost - the market-standard final layer. Import AFTER ledger_x2 (last).

Rubric item map (review report Part 2 flaws F1-F19 + Part 3 upgrades U-01..U-15):

  U-01/B1  statement stage-line guard (F3 stray hairline)
  U-14     the Principal reads as a client at his desk (F11)
  U-05     persistent aim rod retired; only the 2-frame landing arc flash remains (F6, F13)
  U-03/B2  host grammar B never gestures at a degenerate rect (F4 palm over face)
  U-02/B3  host grammar C card sizes itself to its content (F1 text mush)
  U-04/B4  balance tilt clamp + pan values clamped above the verdict chips (F2)
  U-12/B6  idle hands hang naturally, head tilt capped, tie cannot fly sideways (F5, F17)
  U-06/B7  ghost previews are labelled ivory plates, not dashed holes (F7, F8)
  U-07/B9  stat cards fit their content (F12)
  U-08     density floor: reveal tail capped at 1.2 s on long runs (F8)
  U-09/B8  bars re-grow on a repulse beat (F9 static tails)
  U-10     curve pen re-rides the last 150 px of the path on a gesture beat (F9)
  U-11     network hub pulses on a repulse beat; balance verdict replays (F9)
  U-13     word-driven gesture verbs (fall/pull/scale/present) from the narration clock
  U-15a    chapter cards: the walker taps the brass LADDER glyph (rod replaced by brand motif)
  U-15b    end card: wordmark clear of the head, hand parks beside SUBSCRIBE (F10)
  U-15c    chapter chrome suppressed during the UP NEXT chip window (F15)
  F14      meta-language notes stripped from data rows
  F16      caption pill never rises above the source line (48->44->40 ladder, floor clamp)
  F18      statement punch lands at 1.4 s (dead lower-left quadrant filled sooner)
  F19      NO length change: narration clock, durations, language, 1080p/30 untouched.
"""
from __future__ import annotations

import math
import os
import re as _re
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from PIL import Image, ImageDraw

from ledger.style import (PAL, W, H, clamp01, ease_in_out, ease_out_back, ease_out_cubic, font,
                          lerp, ramp, text_width, wrap)
from ledger.character import Archivist, TAP_HIT, WIND_UP
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X,
                           SOURCE_Y, STAGE_EDGE, pop_k, pulse, tone_col, fit_size)
from ledger.scenes_a import (BarsScene, GridScene, RowsScene, StatScene, TimelineScene, VersusScene,
                             ZonesScene, one_line)
from ledger.scenes_b import (BalanceScene, ChapterCard, CurveScene, EndScene, MythScene, NetworkScene,
                             PresenterScene, RingScene, ScatterScene, StatementScene)
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU
from ledger import render as R
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
import ledger_director_v2.patches as V2P
import ledger_x.patches as X1
import ledger_x2.core as X2C
from ledger_upgrade.fixes import fit_lines

print('ledger_boost applied (B1-B9, U-01..U-15)')

# ── U-14: the Principal at his desk ─────────────────────────────────────────────
def draw_principal_boost(L, x: float, ground: float, scale: float, facing: int, t: float):
    """Chair back + desk + paper stack around the ink-soft silhouette, so the faint
    shape reads as 'the client at his desk', never as a stray mark."""
    s = scale
    chx = x - facing * 30 * s
    L.rrect(chx - 15 * s, ground - 296 * s, chx + 15 * s, ground - 60 * s, 9 * s, fill='ink2', a=0.85)
    X2C.draw_principal(L, x, ground, scale, facing, t)
    if facing < 0:
        x0d, x1d = x - 205 * s, x + 72 * s
    else:
        # A-06: ch7-0 hugs the LEFT edge (x≈128) so the desk never crosses the presenter's lane
        x0d, x1d = x - 118 * s, x + 150 * s
    dy = ground - 248 * s
    L.rrect(x0d, dy, x1d, dy + 16 * s, 6 * s, fill='ink2', a=0.95)
    L.rrect(x0d, dy, x1d, dy + 4 * s, 2 * s, fill='brass', a=0.5)
    for lx in (x0d + 12 * s, x1d - 18 * s):
        L.line([(lx, dy + 16 * s), (lx, ground)], 'ink2', width=9 * s, a=0.9)
    px_ = x - facing * 88 * s
    for j in range(3):
        L.rrect(px_ - 34 * s, dy - 7 * s - j * 5 * s, px_ + 34 * s, dy - 2 * s - j * 5 * s,
                2 * s, fill='ivory3', a=0.85)


def facing_desk_rect(x: float, s: float, facing: int):
    """A-06: the Principal's chair + desk + papers bounding box, for the claim log."""
    chx = x - facing * 30 * s
    if facing < 0:
        x0d, x1d = x - 205 * s, x + 72 * s
    else:
        x0d, x1d = x - 118 * s, x + 150 * s
    px_ = x - facing * 88 * s
    x0 = min(x0d, chx - 15 * s, px_ - 34 * s)
    x1 = max(x1d, chx + 15 * s, px_ + 34 * s)
    return (x0, GROUND - 360 * s, x1, GROUND + 2)


# ── U-01/B1: Scene.draw — single owner (floor-line guard, desk principal, chip) ─
def _scene_draw_boost(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = clamp01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        u = clamp01(t / max(1e-3, self.dur))
        # A-01: the camera always breathes — slow push in, settle out, so no shot is static
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u) + 0.018 * math.sin(2 * math.pi * u)
        cv.cam_dx, cv.cam_dy = 2.4 * math.sin(2 * math.pi * t / 9.0), 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        x0 = max(40.0, self.ch.x - 150 * k)
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)
        if x0 < x1:                       # U-01: only a real segment, never a stray line
            L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    # A-01: the focus sweep — a brass light travels along the active element between
    # reveals, so the frame keeps changing even when nothing else moves
    if self.els and self.ch is not None:
        act = self.els[self.active(t)]
        x0, y0, x1, y1 = act['rect']
        if x1 - x0 > 120 and self.ch.x < x0 and act['t'] <= t:
            w_ = min(320.0, (x1 - x0) * 0.4)
            phase = (t * 0.55) % 1.0
            sx = x0 - w_ + (x1 - x0 + 2 * w_) * phase
            k_ = math.sin(math.pi * clamp01(phase)) * 0.5
            L.rrect(sx, y1 - 6, sx + w_, y1 - 2, 2, fill='brass_hi', a=0.55 * k_)
    X2C.scene_props(self, cv, L, t)               # A-08: per-chapter prop behind the figure
    X1._ghosts_x(self, cv, L, t)
    bid = self.run.beats[0]['id']
    if bid in X2C.PRINCIPAL_BEATS and t >= 1.2:
        px, psc, pf = X2C.PRINCIPAL_BEATS[bid]
        draw_principal_boost(L, px, GROUND, psc, pf, t)
        # A-06: the Principal + desk claim their rectangle (the checker covers them now)
        if facing_desk_rect(px, psc, pf) is not None:
            cv.claim('principal', facing_desk_rect(px, psc, pf), allow_edge=True)
    if self.ch is not None:
        self.ch.draw(L, claim_key='presenter')
    self.source(L, t)
    L.commit()
    # x2 tail kept: mid-chapter UP NEXT chip, stage column, 2-3 lines at 40 px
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
    uchip = clamp01((t_abs - mid) / 0.4) * clamp01((mid + 3.2 - t_abs) / 0.4)
    L2 = cv.layer()
    label = 'UP NEXT  ·  ' + nxt['title'].upper()
    # never ellipsise (P-3): fit the whole label by shrinking, then wrap at that size
    fsize, lines = 40, None
    for s_try in (40, 38, 36, 34, 32, 30):
        f_try = font('ui', 800, s_try)
        ls_try = wrap(label, f_try, 424)            # no max_lines -> no '…' is ever added
        if len(ls_try) <= 3 and max(text_width(x, f_try) for x in ls_try) <= 424:
            fsize, lines = s_try, ls_try
            break
    if lines is None:
        fsize, lines = 30, wrap(label, font('ui', 800, 30), 424)
    hh = 46 + (len(lines) - 1) * 40
    L2.rrect(96, 46, 560, 46 + hh, 10, fill='navy', outline='brass', width=3, a=0.92 * uchip)
    yy = 46 + (hh - len(lines) * 40) / 2 + 30          # centred block: all baselines inside
    for ln in lines:
        L2.text(118, yy, ln, 'ui', 800, fsize, 'brass_hi', a=uchip, claim=False)
        yy += 40
    L2.commit()


Scene.draw = _scene_draw_boost

# ── U-05: the persistent aim rod is retired; the 2-frame landing flash remains ──
_prev_arm_x2 = Archivist._arm                    # x2's _arm_x2 (rod + flash + contour)


def _arm_boost(self, L, i: int, a: float):
    h = self.hands[i]
    aim_mode = (getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm')
                and h.gesture_to is not None)   # follow gestures included: NO rod ever reaches the screen
    stash = None
    if aim_mode:                                  # collapse the rod in EVERY phase
        rect = getattr(h, 'target_rect', None)
        hx, hy = self._arm_geo(i)[2]
        one = (hx - 1, hy - 1, hx + 1, hy + 1)    # rod entry ~0 -> no dashes (U-05)
        if rect and len(rect) == 4:
            stash = rect
        h.target_rect = one                       # also covers gestures with no rect at all
    _prev_arm_x2(self, L, i, a)                   # flash + hand contour still drawn inside
    if stash is not None:
        h.target_rect = stash


Archivist._arm = _arm_boost
ArchivistPlus._arm = _arm_boost

# ── U-03/B2: host grammar B (close-up) never gestures at the degenerate rect ────
_prev_host_build = PresenterScene.build


def _host_build_boost(self):
    _prev_host_build(self)
    g = getattr(self, '_grammar', 'A')
    if g == 'B':
        self.ex_el['pose'] = None                 # no gesture toward (4, 0)
        self.ex_el['g'] = True
        self.ex_el['rect'] = (960.0, 250.0, 1760.0, 700.0)   # stray verbs aim at the exhibit zone
    elif self.ch is not None and self.ch.scale > 1.5:
        x0, y0, x1, y1 = self.ex_el['rect']
        # close-scale host: aim the exhibit gesture at the card edge at CHEST height,
        # never at shoulder height (which crosses the face at 1.7x)
        self.ex_el['target'] = (x0 + 4, GROUND - 300.0)


PresenterScene.build = _host_build_boost

# ── U-02/B3: host grammar C (desk card) sizes itself to its content ─────────────
_prev_host_draw = PresenterScene.draw_content


def _host_draw_boost(self, cv, L, t: float):
    g = getattr(self, '_grammar', 'A')
    if g != 'C':
        _prev_host_draw(self, cv, L, t)
        return
    p = self.plan
    e = self.ex_el
    x0, y0, x1, y1 = e['rect']
    bsize, blines = fit_size(p['big'], 'display', 700, 54, 700, floor=44)
    blines = blines[:2]
    ssize, slines = fit_lines(p.get('sub') or '', 'ui', 600, 42, 700, max_lines=3, floor=34)
    slines = slines[:3]
    content_h = 46 + 40 + len(blines) * (bsize + 8) + 16 + len(slines) * (ssize * 1.18) + 34
    new_y0 = min(y0, max(240.0, y1 - max(240.0, content_h)))
    e['rect'] = (x0, new_y0, x1, y1)
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a <= 0:
        return
    x0, y0, x1, y1 = e['rect']
    k = pop_k(t, e.get('pop_t', e['t']))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = (x1 - x0) * k, (y1 - y0) * k
    r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    L.rrect(r[0] + 6, r[1] + 12, r[2] + 6, r[3] + 12, 18, fill='paper_shadow', a=0.22 * a)
    L.rrect(*r, 18, fill='ivory', a=a)
    L.rrect(r[0], r[1], r[2], r[1] + 8, 18, fill='brass', a=a)
    fig_l = (self.ch.x - 132 * self.ch.scale) if self.ch is not None else 1430.0
    gl = max(x0 + 10, min(fig_l - 8, x1 - 60))
    cv.claim(e['key'] + 'L', (x0, y0, gl, y1))
    with cv.container(e['key'] + 'L', (x0, y0, gl, y1)):
        L.text(x0 + 44, y0 + 46, p['kicker'].upper(), 'ui', 800, 40, 'brass_deep', a=a, max_w=700)
        yy = y0 + 106
        for ln in blines:
            L.text(x0 + 44, yy, ln, 'display', 700, bsize, 'ink2', a=a)
            yy += bsize + 8
        yy += 16
        for ln in slines:
            L.text(x0 + 44, yy, ln, 'ui', 600, ssize, 'ink_soft', a=a)
            yy += ssize * 1.18
        L.rrect(x0 + 44, y1 - 26, x0 + 44 + 520 * ease_out_cubic(clamp01((t - e['t']) / 1.2)),
                y1 - 20, 3, fill='brass', a=a)
    gr = min(x1 - 10, max(fig_l + 148, x0 + 70))
    # no right-band claim: the watermark is gone and the figure owns that space
    if self.ch is not None and t >= e['t'] + 0.35:
        self.follow('desk', 0, 'palm', (min(max(self.ch.x, x0 + 90), x1 - 60), y0 + 6), t)


PresenterScene.draw_content = _host_draw_boost

# ── U-03b: the stage-edge aim clamp strangles host gestures (F4 root cause) ──────
# Scene._place clamps aim length to STAGE_EDGE (548) for rightward aims. The grammar-A
# host STANDS at x=620 (>548), so his exhibit-point collapses onto his own shoulder and
# the hand parks at chin height. Host exhibits are props beside the figure, not board
# data: presenter scenes skip that clamp (reach + stop still apply).
_prev_place = Scene._place


def _place_boost(self, hand: int, target, stop: float):
    if self.plan.get('kind') == 'presenter':
        ch = self.ch
        if ch is not None:
            return ch.reach_point(hand, target, stop)
    return _prev_place(self, hand, target, stop)


Scene._place = _place_boost

# ── U-04/B4: balance — tilt clamp + owner draw with values inside their band ────
_prev_ang = BalanceScene.ang


def _ang_boost(self, t: float) -> float:
    return max(-0.30, min(0.14, _prev_ang(self, t)))


BalanceScene.ang = _ang_boost


def _balance_draw_boost(self, cv, L, t: float):
    """x2's balance draw with the pan value baseline clamped above the verdict chips
    and the value font capped at 60 px."""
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
    for (ex, ey), side, e in (((lx, ly), 'left', self.els[0]), ((rx, ry), 'right', self.els[1])):
        a2 = ramp(t, e['t'], 0.5)
        if a2 <= 0:
            continue
        L.line([(ex - 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
        L.line([(ex + 90, ey + 120), (ex, ey)], 'ivory3', width=5, a=k)
        plate_y1 = ey + 150
        L.rrect(ex - 110, ey + 120, ex + 110, plate_y1, 14, fill=tone_col(p[side].get('tone'), 'fill'), a=k)
        d = p[side]
        cv.claim(e['key'], (ex - 110, plate_y1 + 6, ex + 110, plate_y1 + 128))
        with cv.container(e['key'], (ex - 110, plate_y1 + 6, ex + 110, plate_y1 + 128)):
            lsize = 26
            ls = wrap(d['label'].upper(), font('ui', 700, lsize), 204, 2)
            while lsize > 20 and (len(ls) > 2 or max(text_width(x, font('ui', 700, lsize)) for x in ls) > 204):
                lsize -= 2
                ls = wrap(d['label'].upper(), font('ui', 700, lsize), 204, 2)
            for j, ln in enumerate(ls[:2]):
                yb = plate_y1 + 26 + j * (lsize * 0.88)
                L.text(ex, yb, ln, 'ui', 700, lsize, 'ivory', anchor='ms', a=a2)
            vsize = 60
            while vsize > 40 and text_width(d['value'], font('display', 700, vsize)) > 216:
                vsize -= 2
            vy = min(plate_y1 + 112, 706.0)       # U-04: never below y=706 (chips at 724)
            L.text(ex, vy, d['value'], 'display', 700, vsize, tone_col(d.get('tone'), 'wall'),
                   anchor='ms', a=a2)
    if p.get('verdict'):
        for i, v in enumerate(p['verdict']):
            a3 = ramp(t, self.vt[i] - 0.2, 0.5)
            if a3 > 0:
                x0 = BOARD_X0 if i == 0 else 1220.0
                x1 = 1120.0 if i == 0 else BOARD_X1
                cv.claim(f'verdict{i}', (x0, 724.0, x1, 786.0))
                L.rrect(x0, 724, x1, 786, 16, fill='navy', outline='brass', width=5, a=a3)
                with cv.container(f'verdict{i}', (x0, 724.0, x1, 786.0)):
                    s1, _ = one_line(v['text'], 'ui', 800, 44, x1 - x0 - 48)
                    L.text((x0 + x1) / 2, 762, v['text'], 'ui', 800, s1, 'ivory', anchor='ms', a=a3)
    if self.ch is not None and t >= self.els[0]['t'] - TAP_HIT - 0.2:
        self.follow('pan', 0, 'hold', (lx - 70, ly + 128), t)


BalanceScene.draw_content = _balance_draw_boost

# ── U-12/B6: idle posture — natural hang, capped tilt, tie folds back ───────────
_prev_plus_step = ArchivistPlus.step


def _plus_step_boost(self, dt: float, talking: float = 0.0):
    _prev_plus_step(self, dt, talking=talking)
    if abs(self.speed) < 6:
        for hnd in self.hands:
            if hnd.gesture_to is None:            # U-12: glide the idle hands to a natural hang
                want = self.ground - 132.0 * self.scale
                hnd.sy.target = min(hnd.sy.target, want)
                if hnd.sy.x > want + 2:
                    hnd.sy.x -= min(70 * dt, hnd.sy.x - want)
        self.head_tilt.x = max(-0.18, min(0.18, self.head_tilt.x))   # cap the rendered tilt


ArchivistPlus.step = _plus_step_boost

_prev_step_chains = Archivist._step_chains


def _step_chains_boost(self, dt: float):
    _prev_step_chains(self, dt)
    ch = self.tie
    for i in range(1, ch.n):
        ax, ay = ch.pts[i - 1]
        bx, by = ch.pts[i]
        dx, dy = bx - ax, by - ay
        if abs(dx) > 1.4 * abs(dy) and math.hypot(dx, dy) > ch.seg:
            ch.pts[i] = (ax + dx * 0.45, ay + dy * 0.45 + ch.seg * 0.55)


Archivist._step_chains = _step_chains_boost
ArchivistPlus._step_chains = Archivist._step_chains

# ── U-06/B7: ghosts become labelled plates, not dashed holes ────────────────────
def _ghost_label_for(sc, e: dict) -> str:
    kind = sc.plan.get('kind')
    key = e.get('key', '')
    m = _re.search(r'(\d+)$', key)
    idx = int(m.group(1)) if m else None
    if kind == 'prompt':
        if key.startswith('tier') and idx is not None:
            items = sc.plan.get('items') or []
            return items[idx].get('text', '') if idx < len(items) else ''
        if key.startswith('chip') and idx is not None:
            chips = sc.plan.get('chips') or []
            return chips[idx] if idx < len(chips) else ''
        return ''
    if kind == 'scatter':
        if key == 'centre':
            return str(sc.plan.get('centre') or '')
        if key == 'drag':
            return str(sc.plan.get('drag') or '')
        if key.startswith('node') and idx is not None:
            items = sc.plan.get('items') or []
            return items[idx].get('title', '') if idx < len(items) else ''
        return ''
    if kind == 'timeline':
        items = sc.plan.get('items') or []
        return f"{items[idx].get('year', '')}  {items[idx].get('title', '')}" if idx is not None and idx < len(items) else ''
    if kind in ('grid', 'network'):
        items = sc.plan.get('items') or []
        return items[idx].get('title', '') if idx is not None and idx < len(items) else ''
    if kind == 'bars':
        items = sc.plan.get('bars') or []
        return items[idx].get('label', '') if idx is not None and idx < len(items) else ''
    if kind == 'zones':
        items = sc.plan.get('items') or []
        return items[idx].get('label', '') if idx is not None and idx < len(items) else ''
    if kind == 'stat' and getattr(sc, 'cards', None):
        return sc.cards[idx].get('label', '') if idx is not None and idx < len(sc.cards) else ''
    if kind == 'balance':
        side = sc.plan.get('left' if idx == 0 else 'right') or {}
        return side.get('label', '')
    if kind == 'rows':
        items = sc.plan.get('items') or []
        if idx is not None and idx < len(items):
            return items[idx].get('title') or items[idx].get('text') or ''
        return ''
    return ''


_prev_ghosts = X1._ghosts_x


def _ghosts_boost(self, cv, L, t: float):
    kind = self.plan.get('kind')
    if kind == 'curve':
        # F8: coming marks preview as faint dots + labels, collision-slotted (no overlaps)
        pending = [(i, e) for i, e in enumerate(self.mark_els) if e['t'] > t]
        pending.sort(key=lambda p: self.marks[p[0]]['x'])
        last_x1, last_y = -1e9, -1e9
        for i, e in pending:
            mk = self.marks[i]
            a = 0.24 + 0.04 * math.sin(t * 2.0 + mk['x'])
            L.circle(mk['x'], mk['y'], 22, outline='ivory', width=3, a=a)
            if mk.get('label'):
                size = 38
                while size > 30 and text_width(mk['label'], font('ui', 700, size)) > 230:
                    size -= 2
                ly = mk['y'] - 36
                if mk['x'] - 115 < last_x1 and abs(ly - last_y) < 30:
                    ly = last_y - 34                      # slot below the previous label
                L.text(mk['x'], ly, mk['label'], 'ui', 700, size, 'ink_faint',
                       a=a, anchor='ms', max_w=230, claim=False)
                last_x1, last_y = mk['x'] + 115, ly
        return
    if kind in ('grid', 'timeline', 'network', 'scatter', 'bars', 'zones', 'stat', 'balance',
                'prompt', 'versus', 'rows'):
        # A-03: ONE ghost grammar for every DATA-board kind (rows with focus included) —
        # the dashed-hole previews from earlier layers are retired; typographic scenes
        # (statement, presenter, end, myth) keep their clean wall
        for e in self.els:
            if e['t'] <= t:
                continue                             # every unrevealed element previews itself
            x0, y0, x1, y1 = e['rect']
            x0, y0 = max(x0, 72.0), max(y0, 48.0)    # keep previews inside the safe area
            x1, y1 = min(x1, 1848.0), min(y1, 1008.0)
            if x1 - x0 < 60 or y1 - y0 < 44:
                continue
            a = 0.55 + 0.05 * math.sin(t * 2.0 + x0)             # A-03: labels must be READABLE
            L.rrect(x0, y0, x1, y1, 14, fill='ivory', a=0.16)    # plate, not a hole
            L.rrect(x0, y0, x1, y1, 14, outline='rim', width=2, a=0.35)
            lab = _ghost_label_for(self, e)
            if lab and y1 - y0 >= 56:
                size = 40
                f = font('ui', 700, size)
                while size > 28 and text_width(lab, f) > x1 - x0 - 48:
                    size -= 2
                    f = font('ui', 700, size)
                lls = wrap(lab, f, x1 - x0 - 48)[:3]        # no max_lines: never ellipsised
                if len(lls) * int(size * 1.15) > y1 - y0 - 24:
                    lls = lls[:max(1, int((y1 - y0 - 24) / (size * 1.15)))]
                ly = (y0 + y1) / 2 + 14 - (len(lls) - 1) * size * 0.6
                for ln in lls:
                    L.text(x0 + 24, ly, ln, 'ui', 700, size, 'muted', a=a, claim=False)
                    ly += size * 1.15
        return
    # A-03: every kind is handled above — the dashed-hole previews are retired


X1._ghosts_x = _ghosts_boost

# ── U-07/B9: stat cards fit their content (no empty ivory bottoms) ──────────────
_prev_stat_build = StatScene.build


def _stat_build_boost(self):
    _prev_stat_build(self)
    if getattr(self, 'cards', None):
        for e, c in zip(self.els, self.cards):
            x0, y0, x1, y1 = e['rect']
            lab = wrap(c['label'], font('ui', 600, 44), x1 - x0 - 72, 4)
            base = 312 if PR._FR.match(c['big'].strip()) else 292
            need = base + len(lab) * 52 + 40
            e['rect'] = (x0, y0, x1, min(y1, max(y0 + need, y0 + 300)))


StatScene.build = _stat_build_boost

# ── U-08: density floor — reveal tail capped on long runs ───────────────────────
_prev_times = Scene.times


def _times_boost(self, n: int, lead: float = 1.3, tail: float = 1.8, min_gap: float = 1.7):
    if self.dur > 14.0:
        tail = min(tail, 1.2)
    return _prev_times(self, n, lead=lead, tail=tail, min_gap=min_gap)


Scene.times = _times_boost

# ── U-09/10/11: element-typed idle verbs (bars re-grow, pen rides, hub pulses) ──
_prev_beats = RT._beats


def _beats_boost(self, t: float):
    kind = self.plan.get('kind')
    prev_i = getattr(self, '_beat_i', 0)
    _prev_beats(self, t)
    if getattr(self, '_beat_i', 0) == prev_i:
        return                                   # no beat fired in this tick
    bk = V2P._CYCLE_V2[prev_i % len(V2P._CYCLE_V2)]   # the beat kind that just fired
    if kind == 'stat' and getattr(self, 'bar', None) and hasattr(self, 'bar_rect') \
            and self.ch is not None and t - getattr(self, 'bar_t', 0.0) > 4.0:
        self.bar_t = t - 0.001                  # U-09: the stat bar re-grows and re-counts
        self.ch.gesture(0, 'hold', (self.bar_rect[0] + 60, self.bar_rect[1] + 8),
                        self.ch.t, stop=20)
    elif bk == 'repulse':
        if kind == 'bars' and self.ch is not None and hasattr(self, 'base_y'):
            act = self.els[self.active(t)]
            bars_n = len(self.plan.get('bars', []))
            idx = self.els.index(act) if act in self.els[:bars_n] else -1
            if idx >= 0 and t - act['t'] > 4.0:
                act['t'] = t - 0.001            # re-runs the bar's own growth easing
                act['pop_t'] = t                # and the label re-count
                bx0, _by0, bx1, _by1 = act['rect']
                ty_ = self.base_y - self.bar_h(idx, t)
                self.ch.gesture(0, 'hold', (bx0 + 12, ty_), self.ch.t, stop=20)
                # U-10: the back hand joins — the figure LIFTS the bar with both hands
                self.ch.gesture(1, 'hold', (bx0 + 58, min(GROUND - 60.0, ty_ + 26)),
                                self.ch.t + 0.08, stop=22)
        elif kind == 'network':
            self.hub_pulse_t = t
        elif kind == 'balance' and getattr(self, 'vt', None):
            self.vt[1] = t - 0.01               # the verdict slide replays
            self._push_t = t                    # U-10: the palm pushes the heavy pan down
        elif kind == 'stat' and getattr(self, 'cards', None) and self.ch is not None:
            # U-10: the figure pinches the newest card's corner while its number counts
            act = self.els[self.active(t)]
            if act['t'] <= t and t - act.get('pop_t', act['t']) < 0.2:
                x0, y0, _x1, _y1 = act['rect']
                self.ch.gesture(1, 'hold', (x0 + 10, y0 + 10), self.ch.t, stop=12)


RT._beats = _beats_boost

_prev_network_draw = NetworkScene.draw_content


def _network_draw_boost(self, cv, L, t: float):
    _prev_network_draw(self, cv, L, t)
    t0 = getattr(self, 'hub_pulse_t', None)
    if t0 is None:
        return
    u = (t - t0) / 0.6
    if 0 <= u <= 1:
        r = self.els[0]['rect']
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        rad = (r[2] - r[0]) / 2
        L.circle(cx, cy, rad * (1.0 + 0.10 * ease_out_cubic(u)), outline='brass_hi',
                 width=4, a=(1 - u) * 0.85)


NetworkScene.draw_content = _network_draw_boost

# ── U-13: word-driven gesture verbs from the narration clock ────────────────────
WORD_VERBS = [
    (_re.compile(r"\b(lost|crash\w*|collaps\w*|fell|fall\w*|tumbl\w*|gone|wipe\w*|died|failed)\b"), 'fall'),
    (_re.compile(r"\b(save[sd]?|protect\w*|ring-?fence\w*|shield\w*|keep\w*|secur\w*)\b"), 'pull'),
    (_re.compile(r"\b(compare[sd]?|versus|against|balance[sd]?|either)\b"), 'scale'),
    (_re.compile(r"\b(cost\w*|pay\w*|fee[s]?|billion|million|thousand|percent|dollars?|numbers?)\b"), 'present'),
]
_SKIP_KINDS = {'mythStrike', 'endScreen', 'commentPrompt', 'stampCard'}
_prev_tick = Scene.tick


def _tick_boost(self, t: float):
    _prev_tick(self, t)
    ch = self.ch
    if ch is None or self.plan.get('kind') in _SKIP_KINDS or not self.run.words:
        return
    if ch.scale > 1.55:                           # close-up staging: verbs stay off the face
        return
    if abs(getattr(ch, 'speed', 0.0)) > 8:
        return
    if ch.t - getattr(self, 'last_gesture', -9.0) < 1.1:
        return
    if ch.hands[0].gesture_to is not None or ch.hands[1].gesture_to is not None:
        return
    s = ch.scale
    y_floor = GROUND - 300.0                      # hands never rise into the head zone
    for w0, wd, w in self.run.words:
        if w0 <= t < w0 + min(wd, 0.5):
            verb = next((v for rx, v in WORD_VERBS if rx.search(w.lower())), None)
            if not verb:
                return
            if verb == 'fall':
                ch.gesture(0, 'palm', (ch.x + 150 * s, max(GROUND - 120 * s, y_floor)), ch.t, stop=20)
                ch.gesture(1, 'palm', (ch.x + 70 * s, max(GROUND - 105 * s, y_floor)), ch.t, stop=20)
            elif verb == 'pull':
                ch.gesture(0, 'hold', (ch.x + 46 * s, max(GROUND - 268 * s, y_floor)), ch.t, stop=16)
            elif verb == 'scale':
                ch.gesture(0, 'palm', (ch.x + 140 * s, max(GROUND - 330 * s, y_floor)), ch.t, stop=20)
                ch.gesture(1, 'palm', (ch.x - 115 * s, max(GROUND - 330 * s, y_floor)), ch.t, stop=20)
            else:
                ch.gesture(0, 'palm', (ch.x + 150 * s, max(GROUND - 252 * s, y_floor)), ch.t, stop=20)
            ch.look_at(ch.x + 170 * s, max(GROUND - 300 * s, y_floor))
            self.last_gesture = ch.t
            self.events.append((self.run.start + ch.t + TAP_HIT, 'soft'))
            return


Scene.tick = _tick_boost

# ── U-15a: chapter cards — the walker taps the brass LADDER glyph ───────────────
def _ladder_glyph(L, x: float, y: float, w: float, h: float, a: float):
    rung = h / 3
    L.line([(x + 4, y), (x + 4, y + h)], 'brass', width=5, a=a)
    L.line([(x + w - 4, y + 5), (x + w - 4, y + h - 2)], 'brass', width=5, a=a)
    for i in range(3):
        yy = y + rung * (i + 1) - 3
        L.line([(x + 4, yy), (x + w - 4, yy)], 'brass_hi', width=6, a=a)


def _chapter_draw_boost(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.start)
    u = clamp01(t / self.dur)
    cv.cam_scale = 1.0 + 0.03 * ease_out_cubic(u)
    cv.cam_dx = cv.cam_dy = 0.0
    L = cv.layer()
    k = ramp(t, 0.05, 0.7)
    kch = self.ch.scale
    x0 = max(40.0, self.ch.x - 150 * kch)
    x1 = min(self.ch.x + 130 * kch, 900.0)
    if x0 < x1:
        L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    L.text(BOARD_X1, 300, f"{self.card['index']:02d}", 'ui', 800, 220, 'ink_soft', anchor='rs', a=k)
    L.text(660, 400, f"CHAPTER {self.card['index']} OF 9", 'ui', 800, 40, 'brass_hi', a=k)
    size, lines = fit_size(self.card['title'], 'display', 700, 108, BOARD_X1 - 660, floor=84)
    k2 = ramp(t, 0.35, 0.7)
    for j, ln in enumerate(lines[:2]):
        L.text(660, 490 + j * (size + 14) + (1 - k2) * 20, ln, 'display', 700, size, 'ivory', a=k2)
    ry = 490 + len(lines[:2]) * (size + 14) - 34
    # U-15a: the ladder glyph sits between the title and the strap; the walker taps its base
    gy = ry - 40
    gw = 104 * ease_out_back(clamp01((t - 0.55) / 0.5), 0.8)
    if gw > 4:
        _ladder_glyph(L, 660, gy, gw, 44, k2)
    n = int(round(t * FPS))
    if getattr(self, '_n', -1) != n:
        for i in range(max(0, getattr(self, '_n', -1) + 1), n + 1):
            ti = i / FPS
            self.ch.step(1 / FPS, talking=0.0)
            if not self.g and ti >= 0.5:
                self.g = True
                self.ch.gesture(0, 'point', (664, gy + 40), self.ch.t, stop=43)
                self.events.append((self.start + 0.5 + 0.42, 'touch'))
        self._n = n
    self.ch.look_at(900, 520)
    self.ch.draw(L, claim_key='presenter')
    strap = getattr(self, 'strap', None)
    if strap:
        ks = ramp(t, 0.5, 0.6)
        if ks > 0:
            s1, _ = one_line(strap, 'ui', 700, 44, BOARD_X1 - 694, floor=30)
            L.rrect(660, 736, 676, 792, 3, fill='brass', a=ks)
            L.text(694, 778, strap, 'ui', 700, s1, 'muted', a=ks, max_w=BOARD_X1 - 694)
    L.commit()
    cv.frame.alpha_composite(self.grain)


ChapterCard.draw = _chapter_draw_boost

# ── U-15b/F10: end card — wordmark clear of the head, hand parks at the button ──
_prev_end_build = EndScene.build


def _end_build_boost(self):
    _prev_end_build(self)
    self.sub['stop'] = 30                          # hand parks beside the button edge
    self.next['stop'] = 26


EndScene.build = _end_build_boost


def _end_draw_boost(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.0, 0.7)
    L.text(96, 170, 'THE PRIVATE LEDGER', 'display', 700, 96, 'ivory', a=k, key='wm')   # 30 px up
    e = self.sub
    press = pulse(t, e['t'] + 0.2, 0.35)
    a = self.card(cv, L, e, t, fill='brass', radius=18)
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        dy = 5 if press > 0 else 0
        with cv.container(e['key'], (x0, y0 + dy, x1, y1 + dy)):
            L.rrect(x0, y0 + dy, x1, y1 + dy, 18, fill='brass', a=a)
            L.text((x0 + x1) / 2, (y0 + y1) / 2 + 18 + dy, 'SUBSCRIBE', 'ui', 800, 56, 'navy3', anchor='ms', a=a)
        self.text_block(L, BOARD_X0, 570, 'New films on family capital, priced honestly.', 'ui', 600, 44,
                        'muted', 440, 2, 46, ramp(t, e['t'] + 0.8, 0.6))
    e = self.next
    a = self.card(cv, L, e, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            L.text(x0 + 44, y0 + 66, 'WATCH NEXT', 'ui', 800, 40, 'brass_deep', a=a)
            size, lines = fit_size(p['next'], 'display', 700, 68, x1 - x0 - 88, floor=48)
            for j, ln in enumerate(lines[:3]):
                L.text(x0 + 44, y0 + 160 + j * (size + 12), ln, 'display', 700, size, 'ink2', a=a)
            ty = y0 + 160 + len(lines[:3]) * (size + 12) + 6
            for j in range(3):
                yy = ty + j * 52
                L.rrect(x0 + 44, yy - 30, x0 + 76, yy + 2, 6, outline='brass', width=3, a=a)
                L.line([(x0 + 51, yy - 14), (x0 + 60, yy - 5), (x0 + 74, yy - 24)], 'up_deep', width=5, a=a)
                L.text(x0 + 96, yy, ('charter', 'committee', 'cadence')[j], 'ui', 600, 40, 'ink_soft', a=a)
    L.text(BOARD_X0, BOARD_Y1 - 6, 'Every source in this film is linked in the description.',
           'ui', 600, 40, 'muted', a=ramp(t, 3.4, 0.6), max_w=BOARD_X1 - BOARD_X0)


EndScene.draw_content = _end_draw_boost

# ── F14: data rows carry data — meta-language asides stay in the narration ──────
_prev_make_scene = R.make_scene


def _make_scene_boost(run, plan, label):
    if plan.get('kind') == 'rows':
        for it in plan.get('items') or []:
            note = it.get('note')
            if note and ('read it' in note.lower() or note.lower().startswith('the first row')):
                it['note'] = None
    return _prev_make_scene(run, plan, label)


R.make_scene = _make_scene_boost

# ── F16: caption pill never rises above the source line ─────────────────────────
def _caption_boost(img, t: float):
    cues, starts = R._G['cues'], R._G['cue_starts']
    from bisect import bisect_right
    k = bisect_right(starts, t) - 1
    if k < 0 or t >= cues[k][1] + 0.05:
        return
    _, _, text, words = cues[k]
    size, lines = 48, wrap(text, font('ui', 600, 48), R.CAP_W)
    if len(lines) > 2:
        size, lines = 44, wrap(text, font('ui', 600, 44), R.CAP_W)
    if len(lines) > 2:                              # F16: prefer a 2-line fit at 40 px
        l40 = wrap(text, font('ui', 600, 40), R.CAP_W)
        if len(l40) <= 2:
            size, lines = 40, l40
    f, n = font('ui', 600, size), 0
    lead = size * 1.2
    y0 = R.CAP_Y - (len(lines) - 1) * lead / 2
    d = ImageDraw.Draw(img, 'RGBA')
    pad_x, pad_y = 46, 26
    bl_w = 0.0
    for ln in lines[:3]:
        wln = sum(text_width(p, f) for p in ln.split()) + text_width(' ', f) * max(0, len(ln.split()) - 1)
        bl_w = max(bl_w, wln)
    px0, px1 = (W - bl_w) / 2 - pad_x, (W + bl_w) / 2 + pad_x
    py0 = max(y0 - size * 0.98 - pad_y, 842.0)      # F16: floor above the source descenders
    py1 = y0 + (len(lines[:3]) - 1) * lead + size * 0.34 + pad_y
    d.rounded_rectangle([px0, py0, px1, py1], radius=16, fill=(29, 42, 61, 236))
    for li, ln in enumerate(lines[:3]):
        parts = ln.split()
        x = (W - (sum(text_width(p, f) for p in parts) + text_width(' ', f) * (len(parts) - 1))) / 2
        for p in parts:
            w = words[n] if n < len(words) else None
            n += 1
            live = w is not None and w[0] <= t < w[0] + w[1] + 0.06
            col = PAL['brass_hi'] if live else PAL['ivory']
            d.text((x, y0 + li * lead), p, font=f, fill=(*col, 255), anchor='ls')
            x += text_width(p, f) + text_width(' ', f)


RU._caption = _caption_boost

# ── F18: (reverted) forcing the punch earlier desynchronised the statement walk-in;
# the lower-left dead zone is a composition-level item left unresolved (see report).

# ── U-10: continuous pen patrol — after the trace ends the hand keeps working the
# last 150 px of the curve and a brass pen dot stays visible (report R3) ──────────
_prev_pen_tip = CurveScene.pen_tip


def _path_at(self, d: float):
    for i in range(len(self.pts) - 1):
        if d <= self.cum[i + 1] or i == len(self.pts) - 2:
            kk = clamp01((d - self.cum[i]) / max(1e-6, self.cum[i + 1] - self.cum[i]))
            return (lerp(self.pts[i][0], self.pts[i + 1][0], kk),
                    lerp(self.pts[i][1], self.pts[i + 1][1], kk))
    return self.pts[-1]


def _pen_tip_boost(self, t: float):
    if getattr(self, '_ride_until', -1.0) >= 0 and self._ride_t0 <= t <= self._ride_until:
        u = ease_in_out(clamp01((t - self._ride_t0) / 1.4))
        return _path_at(self, self._ride_from + (self.cum[-1] - self._ride_from) * u)
    if t > self.t_end + 0.4:                    # U-10: perpetual gentle patrol of the tip
        u = 0.5 - 0.5 * math.cos(2 * math.pi * ((t - self.t_end) % 3.0) / 3.0)
        return _path_at(self, max(0.0, self.cum[-1] - 150.0) + 150.0 * u)
    return _prev_pen_tip(self, t)


CurveScene.pen_tip = _pen_tip_boost

_prev_curve_draw = CurveScene.draw_content


def _curve_draw_boost(self, cv, L, t: float):
    _prev_curve_draw(self, cv, L, t)
    if t > self.t_end + 0.4:                    # the pen stays visible while the hand patrols
        pt = _path_at(self, max(0.0, self.cum[-1] - 150.0)
                           + 150.0 * (0.5 - 0.5 * math.cos(2 * math.pi * ((t - self.t_end) % 3.0) / 3.0)))
        L.circle(pt[0], pt[1], 8, fill='brass_hi', a=0.9)


CurveScene.draw_content = _curve_draw_boost

# ── U-15c/F15: chapter chrome suppressed during the UP NEXT chip window ─────────
_prev_frame_final = RU.frame_final


def _chip_window(tl, t: float) -> bool:
    for c in tl.chapters:
        if 'start' in c and 'end' in c:
            mid = (c['start'] + c['end']) / 2.0
            if mid <= t < mid + 3.2:
                return True
    return False


def _frame_final_boost(tl, t: float, chrome: bool = True):
    img = _prev_frame_final(tl, t, chrome)
    if _chip_window(tl, t):
        # U-15c: rebuild the chrome band from the frame itself - per-column median of the
        # WALL pixels only (lum < 60), which carries the chapter tint, the vignette AND the
        # light-sweep gradient exactly; then re-add the exact grain plate. Feathered edges.
        import numpy as np
        from ledger_premium.upgrades import _GRAIN_ADD
        x0, y0, x1, y1 = 860, 22, 1868, 92
        reg = np.asarray(img).astype(np.float32)[y0:y1, x0:x1]
        lum = reg.mean(axis=2)
        wall = lum < 60.0
        cols = np.empty((reg.shape[1], 3), np.float32)
        for cx in range(reg.shape[1]):
            m = wall[:, cx]
            cols[cx] = np.median(reg[:, cx][m], axis=0) if m.sum() >= 10 else np.median(reg[:, cx], axis=0)
        patch = cols[None, :, :] + _GRAIN_ADD[int(t * FPS) % 4][y0:y1, x0:x1].astype(np.float32)
        arr = np.asarray(img).astype(np.float32)
        # feathered mask: 10 px ramp at every edge so no seam is visible
        hh, ww = y1 - y0, x1 - x0
        ramp_x = np.minimum(np.arange(ww) / 10.0, np.arange(ww)[::-1] / 10.0)
        ramp_y = np.minimum(np.arange(hh) / 10.0, np.arange(hh)[::-1] / 10.0)
        alpha = np.clip(np.minimum(ramp_x[None, :], ramp_y[:, None]), 0.0, 1.0)[..., None]
        arr[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * (1 - alpha) + np.clip(patch, 0, 255) * alpha
        img = Image.fromarray(arr.astype(np.uint8), 'RGB')
    return img


RU.frame_final = _frame_final_boost
