"""ledger_vfx — the review implementation layer.

Import AFTER the full shipped chain (ledger_x2.render already applies ledger →
premium → upgrade → director → director_v2 → final → pro → x → x2 → boost → apex).
Implements every flaw fix (F-03..F-17) and upgrade (U-01..U-07) from
"VFX_REVIEW_the-private-ledger". F-01/F-02 live in ledger_premium (audio_up.py,
render_up.py) because they are pipeline-level.

Timing-neutral by contract: narration clock, run boundaries, film length,
language, 1920x1080/30 are untouched. All visuals only.

Design choices (benchmark in parentheses):
  U-01 tier context plates  - the full table stays on screen with the active tier
                              lit (Modern MBA: every claim gets a designed diagram;
                              report F-03)
  U-02 host rule            - rule follows the measured copy, never crosses it
                              (report F-04; typographic discipline of Ben Felix)
  U-03 props vs type        - wall props yield to 190 px headlines (Kurzgesagt:
                              one idea owns the frame; report F-06)
  U-04 Principal restage    - the client reads as a person at a desk inside the
                              frame (report F-09)
  U-05 ghost grammar        - every preview plate carries its real label; empty
                              plates are skipped; previews brightened (report
                              F-08/F-11; How Money Works: state is always legible)
  U-06 statement keyword    - the punch word gets a marker highlight with overshoot
                              (How Money Works emphasis; report F-13)
  sweep calm                - the travelling brass bar drops to 0.22 alpha and
                              insets 8 px (report F-05)
  camera calm               - outer idle wobble 0.6% -> 0.2%, drift 3 px -> 1.2 px,
                              punch cap 1.06 -> 1.09 (report F-10)
  walk settle               - beat-engine walks get 1.45 s to land (report F-17)
  open-1 kicker             - meta-language replaced by the beat's own claim
                              (report F-15)
  hero open                 - $20B pairs with a 48 HOURS card so the opening
                              explains itself (report F-14)
"""
from __future__ import annotations

import math
import os
import re as _re
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from ledger.style import (clamp01, ease_in_out, ease_out_back, ease_out_cubic, font,
                          ramp, text_width, wrap)
from ledger.character import Archivist
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1,
                           CLOSE_X, STAGE_EDGE, pop_k, tone_col, fit_size)
from ledger.scenes_a import (BarsScene, GridScene, RowsScene, StatScene, TimelineScene,
                             VersusScene, ZonesScene, one_line)
from ledger.scenes_b import (BalanceScene, ChapterCard, CurveScene, EndScene, MythScene,
                             NetworkScene, PresenterScene, PromptScene, RingScene,
                             ScatterScene, StatementScene)
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU
from ledger_premium.scenes_fix import plan_for_fixed
from ledger import render as R
import ledger.adapter as AD
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
import ledger_upgrade.fixes as FX
import ledger_director_v2.patches as V2P
import ledger_x.patches as X1
import ledger_x2.core as X2C
import ledger_boost as BOOST

print('ledger_vfx applied (F-03..F-17, U-01..U-07)')

# ── U-01 / F-03: tier beats carry the full table + a progress chip ────────────
_TABLES = {'decisionLadder': AD.LADDER, 'threeWays': AD.WAYS,
           'trapdoorList': AD.TRAP, 'pillarTrio': AD.PILLARS}
_CHIP_LABEL = {'decisionLadder': 'TIER', 'threeWays': 'WAY', 'trapdoorList': 'TRAP',
               'pillarTrio': 'PILLAR'}


def _ghost_row_label(table, i):
    row = table[i]
    return str(row[0]) if len(str(row[0])) > 6 else str(row[1])


_prev_rows_build = RowsScene.build


def _rows_build_vfx(self):
    _prev_rows_build(self)
    b0 = self.run.beats[0]
    table = _TABLES.get(b0['type'])
    if not table:
        return
    pos = [i for i, b in enumerate(self.run.chapter.get('beats', []))
           if b.get('type') == b0['type']]
    bi = next((k for k, pi in enumerate(pos)
               if self.run.chapter['beats'][pi].get('id') == b0['id']), 0)
    if len(self.els) == 1 and len(table) > 1:
        others = [i for i in range(len(table)) if i != bi]
        gap = 14.0
        top = self.els[0]['rect'][3] + 30.0
        h = min(86.0, (BOARD_Y1 - top - gap * (len(others) - 1)) / max(1, len(others)))
        self.ctx_els = []
        for k, i in enumerate(others):
            y0 = top + k * (h + gap)
            self.ctx_els.append(dict(key=f'ctx{i}', idx=i,
                                     rect=(BOARD_X0, y0, BOARD_X1, y0 + h),
                                     t=self.els[0]['t'] + 0.5 + k * 0.25, g=True, pose=None))
    self.tier_chip = (bi + 1, len(table))


RowsScene.build = _rows_build_vfx


_prev_rows_draw = RowsScene.draw_content


def _rows_draw_vfx(self, cv, L, t: float):
    _prev_rows_draw(self, cv, L, t)
    chip = getattr(self, 'tier_chip', None)
    if chip is None:
        return
    b0 = self.run.beats[0]
    table = _TABLES[b0['type']]
    for ce in getattr(self, 'ctx_els', []):
        x0, y0, x1, y1 = ce['rect']
        a = 0.34 * ramp(t, ce['t'], 0.5)
        if a <= 0:
            continue
        idx = ce['idx']
        L.rrect(x0, y0, x1, y1, 14, fill='ivory', a=a * 0.5)
        L.rrect(x0, y0, x1, y1, 14, outline='rim', width=2, a=a)
        lab = _ghost_row_label(table, idx)
        sub = ''
        if b0['type'] == 'decisionLadder':
            lab, sub = table[idx][0], table[idx][1]
        elif len(table[idx]) > 2:
            sub = table[idx][2]
        size = 38
        f = font('ui', 700, size)
        # VFX review F-05: for the non-ladder tables this bright label duplicates the
        # pro layer's faint ghost title on the same row (double text). One grammar:
        # the ladder keeps its tier label; other tables keep plate + sub only.
        if b0['type'] != 'decisionLadder':
            size = 0
        while size > 30 and text_width(lab, f) > 300:
            size -= 2
            f = font('ui', 700, size)
        lw = text_width(lab, f) if size else 0
        if size:
            L.text(x0 + 28, (y0 + y1) / 2 + 14, lab, 'ui', 700, size, 'ivory2', a=a * 1.5, claim=False)
        # the cost column only when it is a short figure, never prose (F-03 fix pass)
        cost = table[idx][3] if (b0['type'] == 'decisionLadder' and len(table[idx]) > 3) else ''
        cost_w = 0
        if cost and text_width(cost, font('display', 700, 40)) <= 240:
            cost_w = text_width(cost, font('display', 700, 40)) + 36
            L.text(x1 - 24, (y0 + y1) / 2 + 14, cost, 'display', 700, 40, 'ink_faint',
                   anchor='rs', a=a * 1.4, claim=False)
        if sub:
            sx = x0 + 28 + lw + 26
            L.text(sx, (y0 + y1) / 2 + 14, sub, 'ui', 500, 34, 'ink_faint', a=a * 1.4,
                   max_w=max(120, x1 - sx - cost_w - 20), claim=False)
    # progress chip (F-12: bottom-left of the board, clear of headline tops,
    # chapter chrome and the context plates)
    n_now, n_all = chip
    label = f'{_CHIP_LABEL[b0["type"]]} {n_now} OF {n_all}'
    f = font('ui', 800, 30)
    w = text_width(label, f) + 40
    a = 0.8 * ramp(t, 0.8, 0.5)
    if a > 0:
        # VFX review F-05 (second collision): at the board bottom the chip overlapped the
        # ghost rows' sub text on tier beats; the stage column above the figure is free
        # of rows, exhibits and the caption band, so the chip lives there (x2's S5 rule:
        # progress chips belong in the stage column)
        L.rrect(96, 150, 96 + w, 196, 9, fill='navy2', outline='rim', width=2, a=a)
        L.text(116, 180, label, 'ui', 800, 30, 'muted', a=a, claim=False)


RowsScene.draw_content = _rows_draw_vfx

# ── U-02 / F-04: host grammars A and B owned here — the rule follows the copy ─
# boost's _host_draw_boost owns grammar C (desk card) and delegates A/B upward;
# this layer takes A/B over completely so the rule can be placed from measurement.
_prev_host_draw = PresenterScene.draw_content
_HOST_STOPWORDS = ('for', 'and', 'the', 'a', 'an', 'of', 'to', 'in', 'on', 'at', 'by',
                   'with', '—', '-', '·', '=')
_HOST_NUM = _re.compile(r'(\$?[0-9][\d.,]*\s?(%|M|B|hrs?|hours?)?|\$\d+[.,]\d+[MB])', _re.I)


def _host_draw_vfx(self, cv, L, t: float):
    g = getattr(self, '_grammar', 'A')
    if g not in ('A', 'B'):
        _prev_host_draw(self, cv, L, t)          # grammar C: boost's desk card, unchanged
        return
    p = self.plan
    e = self.ex_el
    if g == 'A':
        # final2's layout, with the card height computed from the DRAW metrics
        # (44 px sub, 52 px step) and the rule placed under the measured copy
        x0c, y0c, x1c, _y1c = e['rect']
        bsize, blines = fit_size(p['big'], 'display', 700, 76, x1c - x0c - 88, floor=48)
        blines = blines[:3]
        sub = p.get('sub') or ''
        parts = [s.strip() for s in sub.split('·') if s.strip()] if '·' in sub else []
        n_sub = min(3, len(wrap(sub, font('ui', 600, 44), x1c - x0c - 88))) if sub else 0
        content_h = 66 + 40 + len(blines) * (bsize + 10) + 24
        strip = len(parts) >= 2 and (_y1c - y0c - content_h) >= 220
        if strip:
            content_h += 2 * 74 + 16
        elif n_sub:
            content_h += n_sub * 52 + 20
        new_y1 = min(_y1c, y0c + max(300.0, content_h + 46))
        if new_y1 < _y1c - 30:
            e['rect'] = (x0c, y0c, x1c, new_y1)
        a = self.card(cv, L, e, t, fill='ivory')
        if a <= 0:
            return
        x0, y0, x1, y1 = e['rect']
        with cv.container(e['key'], e['rect']):
            L.text(x0 + 44, y0 + 66, p['kicker'].upper(), 'ui', 800, 40, 'brass_deep', a=a,
                   max_w=x1 - x0 - 88)
            for j, ln in enumerate(blines):
                L.text(x0 + 44, y0 + 170 + j * (bsize + 10), ln, 'display', 700, bsize, 'ink2', a=a)
            ty = y0 + 170 + len(blines) * (bsize + 10) + 10
            room = (y1 - 40) - ty
            bottom = ty
            if strip and room >= 150:
                for j, item in enumerate(parts[:2]):
                    yy = ty + 4 + j * 74
                    L.circle(x0 + 56, yy + 10, 7, fill='brass', a=a)
                    self.text_block(L, x0 + 82, yy, item, 'ui', 600, 40, 'ink_soft',
                                    x1 - x0 - 130, 2, 46, a)
                bottom = ty + 4 + min(2, len(parts)) * 74
            elif sub:
                self.text_block(L, x0 + 44, ty, sub, 'ui', 600, 44, 'ink_soft', x1 - x0 - 88, 3, 52, a)
                bottom = ty + (n_sub - 1) * 52
            ry = min(bottom + 26, y1 - 14)       # F-04: rule clears descenders, stays inside
            L.rrect(x0 + 44, ry, x0 + 44 + (x1 - x0 - 88) * ease_out_cubic(clamp01((t - e['t']) / 1.2)),
                    ry + 6, 3, fill='brass', a=a)
        return
    # grammar B: x2's close-up typography with the rule/sub gap opened 44 -> 56 px
    k = ramp(t, 0.12, 0.5)
    L.text(BOARD_X0, 260, p['kicker'].upper(), 'ui', 800, 44, 'brass_deep', a=k, max_w=1180)
    size, lines = fit_size(p['big'], 'display', 700, 96, 1180, floor=56)
    for j, ln in enumerate(lines[:3]):
        L.text(BOARD_X0, 380 + j * (size + 14) + (1 - k) * 20, ln, 'display', 700, size, 'ivory', a=k)
    ty = 380 + len(lines[:3]) * (size + 14) + 16
    L.rrect(BOARD_X0, ty, BOARD_X0 + 300 * ease_out_cubic(clamp01((t - 0.8) / 0.9)), ty + 8, 4,
            fill='brass', a=k)
    if p.get('sub'):
        self.text_block(L, BOARD_X0, ty + 56, p['sub'], 'ui', 600, 46, 'ink_soft', 1180, 3, 54,
                        ramp(t, 1.4, 0.7))
    if self.ch is not None and t > 1.0:
        self.ch.look_at(980, 420)


PresenterScene.draw_content = _host_draw_vfx

# ── U-03 / F-06: wall props never compete with typographic scenes ─────────────
_prev_scene_props = X2C.scene_props


def _scene_props_vfx(self, cv, L, t: float):
    if self.plan.get('kind') in ('statement', 'presenter', 'end', 'myth', 'prompt'):
        return
    _prev_scene_props(self, cv, L, t)


X2C.scene_props = _scene_props_vfx

# ── U-04 / F-09: the Principal stands inside the frame, off the stage lane ────
X2C.PRINCIPAL_BEATS = {'open-0': (1770.0, 0.85, -1), 'ch7-0': (170.0, 0.9, 1)}

# ── U-05 / F-08 + F-11: one ghost grammar — labelled, bright, never empty ─────
_prev_ghost_label = BOOST._ghost_label_for


def _ghost_label_vfx(sc, e: dict) -> str:
    lab = _prev_ghost_label(sc, e)
    if lab:
        return lab
    kind = sc.plan.get('kind')
    key = e.get('key', '')
    if kind == 'versus':
        if key in ('left', 'right'):
            return str((sc.plan.get(key) or {}).get('title') or '')
        if key == 'verdict':
            v = sc.plan.get('verdict')
            if isinstance(v, list):
                v = v[0] if v else ''
            return str(v or '')
    return ''


def _ghosts_vfx(self, cv, L, t: float):
    kind = self.plan.get('kind')
    if kind == 'curve':
        BOOST._ghosts_boost(self, cv, L, t)     # the curve preview is its own grammar
        return
    if kind in ('grid', 'timeline', 'network', 'scatter', 'bars', 'zones', 'stat',
                'balance', 'prompt', 'versus', 'rows'):
        for e in self.els:
            if e['t'] <= t:
                continue
            x0, y0, x1, y1 = e['rect']
            x0, y0 = max(x0, 72.0), max(y0, 48.0)
            x1, y1 = min(x1, 1848.0), min(y1, 1008.0)
            if x1 - x0 < 60 or y1 - y0 < 44:
                continue
            lab = _ghost_label_vfx(self, e)
            if not lab:
                continue                        # F-08: no label, no plate
            a = 0.85 + 0.05 * math.sin(t * 2.0 + x0)
            L.rrect(x0, y0, x1, y1, 14, fill='ivory', a=0.34)   # U-5: brighter plate
            L.rrect(x0, y0, x1, y1, 14, outline='rim', width=2, a=0.5)
            if kind == 'grid':
                continue    # R-B03 (round 2): grid tiles already carry their faint title;
                #               a second label on the same plate doubled the word on screen
            if y1 - y0 >= 56:
                size = 40
                f = font('ui', 700, size)
                while size > 28 and text_width(lab, f) > x1 - x0 - 48:
                    size -= 2
                    f = font('ui', 700, size)
                lls = wrap(lab, f, x1 - x0 - 48)[:3]
                if len(lls) * int(size * 1.15) > y1 - y0 - 24:
                    lls = lls[:max(1, int((y1 - y0 - 24) / (size * 1.15)))]
                ly = (y0 + y1) / 2 + 14 - (len(lls) - 1) * size * 0.6
                for ln in lls:
                    # U-5 (round 2): on a 34%-alpha plate over the navy wall the readable
                    # ink is BRIGHT (ivory), not dark — dark ink had ~1.2:1 contrast.
                    L.text(x0 + 24, ly, ln, 'ui', 700, size, 'ivory', a=a, claim=False)
                    ly += size * 1.15
        return
    BOOST._ghosts_boost(self, cv, L, t)         # any kind added later keeps its grammar


X1._ghosts_x = _ghosts_vfx

# ── F-05: the travelling sweep calms down (rewritten draw, same behaviour) ────
_prev_scene_draw = Scene.draw


def _scene_draw_vfx(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    self.advance(t)
    u = clamp01(t / max(1e-3, self.dur))
    ov = getattr(self, '_cam_override', None)
    if ov is not None:
        cv.cam_scale, cv.cam_dx, cv.cam_dy = ov
    else:
        # VFX review F-24: calm the scene-space wobble (1.8% -> 0.6%, drift 2.4 -> 1.0 px)
        # so anchor numbers hold near-still between punches
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u) + 0.006 * math.sin(2 * math.pi * u)
        cv.cam_dx, cv.cam_dy = 1.0 * math.sin(2 * math.pi * t / 9.0), 0.0
    L = cv.layer()
    if self.ch is not None:
        k = self.ch.scale
        x0 = max(40.0, self.ch.x - 150 * k)
        x1 = min(self.ch.x + 130 * k, STAGE_EDGE)
        if x0 < x1:
            L.line([(x0, GROUND + 2), (x1, GROUND + 2)], 'rim', width=3, a=0.22)
    self.draw_content(cv, L, t)
    # F-05: same travelling light, moved to the card's TOP edge (alpha 0.30) —
    # reads as the brass edge lighting the active card, never as a stray rule
    # (the boost version ran 0.55 alpha along the bottom edge, under the copy)
    if self.els and self.ch is not None:
        act = self.els[self.active(t)]
        x0, y0, x1, y1 = act['rect']
        if x1 - x0 > 120 and self.ch.x < x0 and act['t'] <= t:
            w_ = min(260.0, (x1 - x0) * 0.4)
            phase = (t * 0.55) % 1.0
            sx = x0 - w_ + (x1 - x0 + 2 * w_) * phase
            k_ = math.sin(math.pi * clamp01(phase)) * 0.5
            L.rrect(sx, y0 + 2, sx + w_, y0 + 7, 2, fill='brass_hi', a=0.30 * k_)
    X2C.scene_props(self, cv, L, t)
    X1._ghosts_x(self, cv, L, t)
    bid = self.run.beats[0]['id']
    if bid in X2C.PRINCIPAL_BEATS and t >= 1.2:
        px, psc, pf = X2C.PRINCIPAL_BEATS[bid]
        BOOST.draw_principal_boost(L, px, GROUND, psc, pf, t)
        if BOOST.facing_desk_rect(px, psc, pf) is not None:
            cv.claim('principal', BOOST.facing_desk_rect(px, psc, pf), allow_edge=True)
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


Scene.draw = _scene_draw_vfx

# ── F-10: the outer camera settles — less wobble, a punch you can feel ────────
def _cam_vfx(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    t = t_abs - tl.runs[i].start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.4)
            v = clamp01((t1 - t) / 0.55)
            k = ease_in_out(min(u, v))
            best = (min(1.09, s), cx, cy)
            break
    if best is None:
        s = 1.0 + 0.002 * math.sin(t_abs * 2 * math.pi / 21.0)
        return (s, 0.0, max(0.001, 456.0 * s - 466.0))
    s, cx, _cy = best
    dx_hi = 888.0 - 824.0 * s
    dx_lo = -884.0 + 829.0 * s
    dx = 960.0 - cx * s
    dx = max(min(dx_lo, dx_hi), min(dx, dx_hi))
    dy = max(0.001, 456.0 * s - 466.0)
    s2 = s * (1.0 + 0.002 * math.sin(2.0 * math.pi * t_abs / 47.0))
    dx += 1.2 * math.sin(2.0 * math.pi * t_abs / 31.0 + 1.3)
    return (s2, dx, dy)


RU._cam_for = _cam_vfx

# ── F-10 (part 2): the punch became dead code when the x2 refactor moved the
# crop into Layer.commit — nothing consumed _cam_for any more, so shots never
# punched. Apply the camera as a post-composite center zoom: windows still come
# from the emphasis builder; at ≤1.09 the crop (44 px per edge) stays inside the
# safe area, so the caption band and header keep their visibility.
_prev_frame_final = RU.frame_final


def _frame_final_vfx(tl, t: float, chrome: bool = True):
    img = _prev_frame_final(tl, t, chrome)
    try:
        cam = _cam_vfx(tl, float(t))
        s = float(cam[0]) if cam else 1.0
    except Exception:
        s = 1.0
    if s <= 1.004:
        return img
    w, h = img.size
    cw, chh = int(w / s), int(h / s)
    cx, cy = 960.0, 540.0
    if len(cam) >= 3:
        cx, cy = float(cam[1]), float(cam[2])
    x0 = int(max(0, min(w - cw, cx - cw / 2)))
    y0 = int(max(0, min(h - chh, cy - chh / 2)))
    return img.crop((x0, y0, x0 + cw, y0 + chh)).resize((w, h), _PILImage.LANCZOS)


from PIL import Image as _PILImage  # noqa: E402
RU.frame_final = _frame_final_vfx

# ── F-07: versus panels shrink to their measured content ─────────────────────
_prev_versus_build = VersusScene.build


def _panel_content_bottom(side: dict, y0: float, pw: float) -> float:
    bottom = y0 + 110.0
    sub = side.get('sub')
    if sub:
        n = min(3 if not side.get('items') else 2,
                len(wrap(sub, font('ui', 600, 40), pw - 88)))
        bottom = max(bottom, y0 + 136 + (n - 1) * 46 + 16)
    ty = y0 + (240 if sub else 160)
    for it in side.get('items', [])[:4]:
        two = text_width(it, font('ui', 600, 44)) > pw - 130
        bottom = max(bottom, ty + (50 if two else 20))
        ty += 104 if two else 58
    return bottom


def _versus_build_vfx(self):
    _prev_versus_build(self)
    p = self.plan
    if p.get('verdict'):
        return
    pw_l = self.els[0]['rect'][2] - self.els[0]['rect'][0]
    pw_r = self.els[1]['rect'][2] - self.els[1]['rect'][0]
    bottoms = [_panel_content_bottom(p['left'], self.els[0]['rect'][1], pw_l),
               _panel_content_bottom(p['right'], self.els[1]['rect'][1], pw_r)]
    py1 = min(BOARD_Y1 - 8, max(bottoms) + 26)
    py1 = max(py1, self.els[0]['rect'][1] + 240)            # keep title+sub room
    self.py1 = py1
    for e in self.els[:2]:
        x0, y0, x1, _ = e['rect']
        e['rect'] = (x0, y0, x1, py1)


VersusScene.build = _versus_build_vfx

# ── U-06 / F-13: the punch keyword gets a marker highlight with overshoot ─────
_prev_stmt_draw = StatementScene.draw_content


def _stmt_draw_vfx(self, cv, L, t: float):
    _prev_stmt_draw(self, cv, L, t)
    e = getattr(self, 'punch', None)
    p = self.plan
    if e is None or len(p.get('lines', [])) < 2:
        return
    hl_t = e['t'] + 0.8
    u = ease_out_back(clamp01((t - hl_t) / 0.5), 1.5)
    if u <= 0:
        return
    psize, pls = 88, None
    for s_try in (88, 80, 72, 64, 56):
        ls_try = wrap(p['lines'][1], font('ui', 800, s_try), 1240, 3)
        if len(ls_try) <= 2 or s_try == 56:
            psize, pls = s_try, ls_try
            break
    # U-06: the emphasized token is the number when the punch has one, else the
    # last content word of the first line (benchmark: How Money Works marks the
    # key fact, never a filler word)
    full = p['lines'][1]
    m = _HOST_NUM.search(full)
    line_words = pls[0].split()
    if m:
        tok = m.group(0)
        wi = next((i for i, w in enumerate(line_words)
                   if w.startswith(tok) or tok.startswith(w.strip('”"“'))), None)
        if wi is None:                              # token crosses the wrap boundary
            return
    else:
        wi = len(line_words) - 1
        while wi > 0 and line_words[wi].strip('.,—–·»«""\u201c\u201d').lower() in _HOST_STOPWORDS:
            wi -= 1
    f = font('ui', 800, psize)
    head = ' '.join(line_words[:wi])
    x0w = 150 + text_width(head, f) + (text_width(' ', f) if head else 0)
    x1w = x0w + text_width(line_words[wi], f)
    yb = 620.0
    L.rrect(x0w - 8, yb - psize * 0.82, x1w + 10, yb + psize * 0.20, 6, fill='brass',
            a=0.15 * clamp01((t - hl_t) / 0.3) * clamp01((t - hl_t) / 0.3 + 0.4))


StatementScene.draw_content = _stmt_draw_vfx

# ── F-14: the opening hero pairs the number with its clock ───────────────────
_prev_stat_build = StatScene.build


def _stat_build_vfx(self):
    _prev_stat_build(self)
    if self.run.beats[0]['id'] != 'open-0' or len(self.els) < 2:
        return
    hero, label = self.els[0], self.els[1]
    # the hero number keeps the full board width (its 96 px floor needs it); the
    # 48 HOURS card moves to the free bottom-right corner instead of beside it
    hero['rect'] = (BOARD_X0, 300.0, 1540.0, 600.0)
    label['rect'] = (BOARD_X0, 630.0, 1180.0, 810.0)
    he = dict(key='hours', rect=(1240.0, 630.0, 1580.0, 810.0),
              t=hero['t'] + 1.6, pose='palm', g=False)
    self.els.append(he)
    for el in self.els:
        el.setdefault('g', False)
        el.setdefault('pose', 'point')
        el.setdefault('hand', 0)
        el.setdefault('stop', 0.0)


StatScene.build = _stat_build_vfx


_prev_stat_draw = StatScene.draw_content


def _stat_draw_vfx(self, cv, L, t: float):
    _prev_stat_draw(self, cv, L, t)
    if self.run.beats[0]['id'] != 'open-0' or len(self.els) < 3:
        return
    e = self.els[2]
    a = self.card(cv, L, e, t, fill='ivory')
    if a <= 0:
        return
    x0, y0, x1, y1 = e['rect']
    with cv.container(e['key'], e['rect']):
        L.text(x0 + 40, y0 + 62, 'GONE IN', 'ui', 800, 40, 'brass_deep', a=a, max_w=x1 - x0 - 80)
        size, _ = fit_size('48 HOURS', 'display', 700, 80, x1 - x0 - 80, floor=44)
        L.text(x0 + 40, y0 + 152, '48 HOURS', 'display', 700, size, 'ink2', a=a)
        L.rrect(x0 + 40, y0 + 178, x0 + 40 + 220 * ease_out_cubic(clamp01((t - e['t']) / 0.8)),
                y0 + 184, 5, fill='brass', a=a)


StatScene.draw_content = _stat_draw_vfx

# ── F-15: the open-1 kicker carries the beat's claim, not meta-language ──────
_prev_make_scene = R.make_scene


def _make_scene_vfx(run, plan: dict, chapter_label: str) -> Scene:
    if run.beats[0]['id'] == 'open-1' and plan.get('kind') == 'stat':
        plan = dict(plan)
        plan['kicker'] = 'HOLD THEM SIDE BY SIDE'
    return _prev_make_scene(run, plan, chapter_label)


R.make_scene = _make_scene_vfx

# ── F-17: beat walks land with a settle, not a snap ──────────────────────────
_prev_walk_to = Archivist.walk_to


def _walk_to_vfx(self, x: float, t0: float, dur: float = 1.2):
    _prev_walk_to(self, x, t0, max(dur, 1.45))


Archivist.walk_to = _walk_to_vfx
ArchivistPlus.walk_to = _walk_to_vfx
