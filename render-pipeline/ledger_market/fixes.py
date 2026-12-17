"""ledger_market.fixes — every Part-2 flaw fix and remaining Part-3 upgrade from the
visual review, applied on import AFTER ledger_market.patches (which already applied
the full shipped chain plus M1/M4/M6/M7).

Fix IDs match the review's flaw report (A-1..L-5). M8 (length cut) is cancelled by
owner instruction — the film keeps its full 22.4-minute narration clock. Every
change is patch-based; the only shipped-file edits live in ledger/render.py (P-3
chip clamp) and ledger_premium/render_up.py (P-2 mux fix).

Timing-neutral: narration clock, run boundaries, film length, language and
1920x1080/30 are untouched. Free libraries only.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

import ledger_market.patches as MP  # noqa: F401  (full chain + M layer first)
from ledger import render as R  # noqa: F401
from ledger import scenes as S
from ledger import style as ST
from ledger.character import Archivist
from ledger_premium.upgrades import ArchivistPlus
from ledger.scenes import (BOARD_X0, BOARD_X1, FPS, GROUND, Scene, clamp01, ease_in_out, ease_out_cubic, fit_size,
                           font, pop_k, pulse, ramp, text_width, tone_col, wrap)

print('ledger_market.fixes applying (B-1..L-4)')

from ledger.scenes_a import BarsScene, RowsScene, one_line  # noqa: E402
from ledger.scenes_b import ChapterCard  # noqa: E402
import ledger_boost as BOOST  # noqa: E402
import ledger_grading as G  # noqa: E402,F401
import ledger_upgrade.production as PROD  # noqa: E402
import ledger_vfx.fixes as VFX  # noqa: E402

X2C = VFX.X2C
X1 = BOOST.X1


# ── B-2: sub-label contrast — ink_soft darkens to AA on ivory ──────────────────
# (90,102,120) on ivory (246,241,227) is ~3.9:1; (64,76,94) is ~5.9:1 (WCAG AA for
# the 40 px sub-lines). ink_soft is only used on ivory cards, so navy is untouched.
ST.PAL['ink_soft'] = (64, 76, 94)


# ── I-4: the source line rises from ink_faint to muted (readable on the wall) ──
def _source_market(self, L, t: float):
    s = self.plan.get('source')
    if not s:
        return
    k = ramp(t, 0.4, 0.8)
    L.text(BOARD_X0, S.SOURCE_Y, 'SOURCE  ' + s, 'ui', 600, 40, 'muted', a=k * 0.95,
           max_w=BOARD_X1 - BOARD_X0, claim=False)


Scene.source = _source_market


# ── B-3: animated grain — eight cached tiles cycle at 30 Hz ────────────────────
_GRAIN_TILES: list[Image.Image] = []


def _grain_tiles() -> list[Image.Image]:
    if _GRAIN_TILES:
        return _GRAIN_TILES
    for seed in range(8):
        rng = np.random.default_rng(seed)
        n = rng.normal(0, 5.2, (ST.H // 2, ST.W // 2)).astype(np.float32)
        n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)[:ST.H, :ST.W]
        a = np.clip(np.abs(n) * 9, 0, 34).astype(np.uint8)
        rgb = np.where(n[..., None] > 0, 255, 0).astype(np.uint8) * np.ones((1, 1, 3), dtype=np.uint8)
        _GRAIN_TILES.append(Image.fromarray(np.dstack([rgb, a]), 'RGBA'))
    return _GRAIN_TILES


# ── E-1 / E-3: face polish — calmer eyes, readable expressions ─────────────────
def _head_market(self, L, a: float):
    s, f = self.scale, self.facing
    hx, hy = self.head()
    rx, ry = 43 * s * self.sqx.x, 51 * s * self.sqy.x
    tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
    L.ellipse(hx - rx - 3 * s, hy - ry - 6 * s, hx + rx + 3 * s, hy + ry * 0.62, fill='hair', a=a)
    L.circle(hx - f * rx * 1.02, hy + 4 * s, 6 * s, fill='skin', outline='ink_soft', width=1.4 * s, a=a)
    L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, fill='skin', a=a)
    L.poly([(hx - f * rx * 0.98, hy - ry * 0.30), (hx - f * rx * 0.30, hy - ry * 1.06),
            (hx + f * rx * 0.72, hy - ry * 0.90), (hx + f * rx * 0.18, hy - ry * 0.44)], fill='hair', a=a)
    L.poly([(hx + f * rx * 0.2, hy - ry * 1.0), (hx + f * rx * 0.75, hy - ry * 0.72),
            (hx + f * rx * 0.55, hy - ry * 0.9)], fill='hair', a=a)
    L.arc(hx - rx * 0.55, hy + ry * 0.25, hx + rx * 0.55, hy + ry * 1.02, 25, 155, 'ink_soft', width=1.6 * s, a=0.5 * a)
    lx = f * 7 * s
    lookx, looky = self.look_x.x * 4 * s, self.look_y.x * 3 * s
    blink = self.blink_t >= 0
    for side in (-1, 1):
        gx, gy = hx + lx + side * 15 * s + tilt * 10, hy - 5 * s
        if blink:
            L.circle(gx, gy, 9.8 * s, outline='brass', width=3.0 * s, a=a)
            L.line([(gx - 6 * s, gy), (gx + 6 * s, gy)], 'ink', width=2.6 * s, a=a)
        else:
            # E-1: smaller sclera inside the ring reads calm, not startled; an upper
            # lid line grounds the eye under the brow
            L.circle(gx, gy, 9.8 * s, outline='brass', width=3.0 * s, a=a)
            L.circle(gx + lookx, gy + looky, 4.9 * s, fill='ivory2', a=a)
            L.circle(gx + lookx * 1.3, gy + looky * 1.3, 2.7 * s, fill='ink', a=a)
            L.line([(gx - 6.5 * s, gy - 6.2 * s), (gx + 6.5 * s, gy - 7.6 * s)], 'ink_soft',
                   width=2.2 * s, a=0.85 * a)
    L.line([(hx + lx - 2 * s, hy - 5 * s), (hx + lx + 2 * s, hy - 5 * s)], 'brass', width=2.8 * s, a=a)
    L.line([(hx + lx - 24 * s, hy - 5 * s), (hx - f * rx * 0.94, hy - 3 * s)], 'brass', width=2.4 * s, a=a)
    b = 0.0
    if self.expression in ('aha', 'happy'):
        b = -7.5 * s
    elif self.expression == 'concerned':
        b = 4 * s
    for side in (-1, 1):
        gx = hx + lx + side * 15 * s
        gy = hy - 19 * s + b + (2 * s if self.expression == 'concerned' and side == f else 0)
        r1 = 2.6 * s if self.expression == 'stern' else 0
        L.line([(gx - 10 * s, gy + r1), (gx + 10 * s, gy - r1)], 'ink_soft', width=5.6 * s, a=a)
    L.line([(hx + lx + f * 2 * s, hy + 9 * s), (hx + lx + f * 6 * s, hy + 13 * s)], 'ink_soft', width=2.2 * s, a=a)
    mw, mo = 17 * s, (3 + 15 * self.mouth) * s
    if self.expression in ('happy', 'aha'):
        L.arc(hx + lx - mw, hy + 14 * s - mo, hx + lx + mw, hy + 14 * s + mo + 6 * s, 10, 170, 'ink', width=4.2 * s, a=a)
    elif self.expression == 'concerned':
        L.arc(hx + lx - mw, hy + 22 * s + mo, hx + lx + mw, hy + 24 * s - mo + 4 * s, 190, 350, 'ink', width=3.8 * s, a=a)
    else:
        L.ellipse(hx + lx - mw / 2, hy + 19 * s - mo / 2, hx + lx + mw / 2, hy + 19 * s + mo / 2, fill='ink', a=a)


Archivist._head = _head_market
ArchivistPlus._head = _head_market


# ── G-3: contact discipline — the G7 copy-clearance bump is halved ─────────────
_prev_interact_mkt = Scene.interact


def _interact_market(self, e, pose=None, target=None, stop=None, hand=None):
    ch = self.ch
    if pose is None:
        pose = e.get('pose')
    if pose in ('point', 'palm') and stop is None and not e.get('stop') and ch is not None:
        base = 27 if pose == 'point' else 20
        stop = (base + 6 + 4) * ch.scale          # was +10 (G7); +4 lands nearer the edge
        return _prev_interact_mkt(self, e, pose=pose, target=target, stop=stop, hand=hand)
    return _prev_interact_mkt(self, e, pose=pose, target=target, stop=stop, hand=hand)


Scene.interact = _interact_market


# ── G-1 / M5 / E-2 / H-2: idle life — lean into the board, folio in the back hand
_prev_step_presenter_mkt = Scene.step_presenter


def _step_presenter_market(self, t: float):
    ch = self.ch
    if ch is not None:
        talking = any(t0 <= t <= t0 + d for (t0, d, _tx, _wd) in self.run.sentences)
        idle = t - self.last_gesture > 2.0 and ch.reaction[0] is None
        if idle and talking:
            ch.lean.target = 0.07 * ch.facing          # weight into the explanation
        if idle and ch.hands[1].gesture_to is None and not getattr(ch, '_folio_hold', False):
            cx, cy = ch.chest()
            ch.gesture(1, 'hold', (cx - ch.facing * 16 * ch.scale, cy + 52 * ch.scale), ch.t, stop=0)
            ch._folio_hold = True
        if not idle and ch.hands[1].gesture_to is not None and getattr(ch, '_folio_hold', False) \
                and ch.t - ch.hands[1].gesture_t0 > 0.4 and self.last_gesture >= 0 and t - self.last_gesture < 0.4:
            ch._folio_hold = False                     # a fresh front-hand gesture frees the folio
    prev = _prev_step_presenter_mkt(self, t)
    if ch is not None and getattr(ch, '_folio_hold', False) and ch.hands[1].gesture_to is None:
        ch._folio_hold = False                         # the hold was released underneath us
    return prev


Scene.step_presenter = _step_presenter_market


# the folio rides the back hand while the hold flag is set (X8 carry-over, idle edition)
_prev_arch_draw_mkt = Archivist.draw


def _arch_draw_market(self, L, a: float = 1.0, claim_key: str | None = None):
    folio = getattr(self, '_folio_hold', False) and self.reaction[0] is None and a > 0.01
    if folio:
        h1 = self.hands[1]
        bx, by = h1.sx.x, h1.sy.x
        s = self.scale
        L.rrect(bx - 24 * s, by - 32 * s, bx + 24 * s, by + 32 * s, 5, fill='oxblood2', a=a)
        L.rrect(bx - 20 * s, by - 28 * s, bx + 20 * s, by + 28 * s, 4, fill='oxblood', a=a)
        L.line([(bx - 13 * s, by + 16 * s), (bx + 13 * s, by + 16 * s)], 'brass_hi', width=2.6 * s, a=a)
        L.circle(bx + 9 * s, by + 9 * s, 4 * s, fill='brass_hi', a=a)
    return _prev_arch_draw_mkt(self, L, a=a, claim_key=claim_key)


Archivist.draw = _arch_draw_market
ArchivistPlus.draw = _arch_draw_market


# ── I-3: the tier value never loses its second number ──────────────────────────
# RowsScene.row drew count-up values at a fixed 56 px with a right anchor; narrow
# tiers could clip the tail ("0.5% -"). Shrink to a 40 px floor instead — the same
# one_line contract every other single-line value in the film uses.
def _row_market(self, L, e: dict, it: dict, t: float, a: float):
    x0, y0, x1, y1 = e['rect']
    h = y1 - y0
    cy = (y0 + y1) / 2
    value = it.get('value')
    vw = 0.0
    if value:
        _vs, _vl = one_line(value, 'display', 700, 56, max(120.0, (x1 - x0) * 0.42), floor=40)
        vw = text_width(value, font('display', 700, _vs)) + 56
    tx = x0 + (124 if it.get('n') else 44)
    avail = x1 - 40 - vw - tx
    main = it.get('title') or it.get('text') or ''
    detail = it.get('lines') or ([it['note']] if it.get('note') else [])
    detail_text = '  ·  '.join(detail) if detail else ''
    tone = it.get('tone')
    main_col = tone_col(tone) if tone in ('up', 'down', 'gold') else 'ink2'
    if it.get('n'):
        ny = y0 + 46 if (detail and h >= 128) else cy
        fill = tone_col(tone, 'fill') if tone in ('up', 'down', 'gold') else 'ivory3'
        L.circle(x0 + 62, ny - 2, 30, fill=fill, a=a)
        L.text(x0 + 62, ny + 1, it['n'], 'ui', 800, 40, 'ivory' if fill != 'ivory3' else 'ink2', anchor='mm', a=a)
    if not detail:
        size = 48
        while size > 40 and len(wrap(main, font('ui', 600, size), avail, 2)) > 1:
            size -= 2
        f = font('ui', 600, size)
        lines = wrap(main, f, avail, 2)
        if len(lines) == 1:
            L.text(tx, cy + 17, lines[0], 'ui', 600, size, main_col, a=a)
        else:
            for j, ln in enumerate(lines):
                L.text(tx, cy - 10 + j * 54, ln, 'ui', 600, size, main_col, a=a)
    elif h >= 128:
        self.text_block(L, tx, y0 + 46, main, 'ui', 800, 48, main_col, avail, 1, 50, a)
        if detail_text:
            # I-3 companion: detail lines are wrapped explicitly at the 40 px floor
            # (Scene.text_block's shrink-to-floor drops an extra line that escapes
            # the row container); a capped wrap ellipsises at the END, never mid-line
            f_d = font('ui', 500, 40)
            fit_n = max(1, int((y1 - 12 - (y0 + 92)) / 44) + 1)
            for j, ln in enumerate(wrap(detail_text, f_d, avail, min(2 if h >= 144 else 1, fit_n))):
                L.text(tx, y0 + 92 + j * 44, ln, 'ui', 500, 40, 'ink_soft', a=a)
    else:
        mw = min(text_width(main, font('ui', 800, 48)), avail * 0.44)
        self.text_block(L, tx, y0 + 42, main, 'ui', 800, 48, main_col, mw, 1, 50, a)
        if detail_text:
            f_d = font('ui', 500, 40)
            max_wd = max(120.0, x1 - 40 - vw - tx)
            ln = wrap(detail_text, f_d, max_wd, 1)[0]
            L.text(tx, y0 + 88, ln, 'ui', 500, 40, 'ink_soft', a=a)
    if value:
        vs2, _ = one_line(value, 'display', 700, 56, max(120.0, (x1 - x0) * 0.42), floor=40)
        L.text(x1 - 40, cy + 20, self.count_text(value, clamp01((t - e['t']) / 0.8)), 'display', 700, vs2,
               tone_col(tone if tone in ('up', 'down', 'gold') else 'gold'), anchor='rs', a=a)


RowsScene.row = _row_market


# ── M3 / I-1: chart scale law — no bar under 34 px of visual mass, label always ─
def _bars_market(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(BOARD_X0, self.base_y, BOARD_X1, self.base_y + 4, 2, fill='ink_faint', a=0.6)
    act = self.active(t)
    for i, (e, b) in enumerate(zip(self.els[:len(p['bars'])], p['bars'])):
        x0, y0, x1, y1 = e['rect']
        h_data = self.bar_h(i, t)
        h = max(h_data, 34.0) if p['bars'][i]['value'] > 0 else h_data   # M3 scale floor
        a = ramp(t, e['t'] - 0.2, 0.4)
        dim = 0.75 if (act != i and t > e['t'] + 3) else 1.0
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        vlab = p['bars'][i]['value'] * ease_out_cubic(u)
        unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
        lab = PROD._fmt_val(vlab)[:-1] + unit if unit else PROD._fmt_val(vlab)
        if a > 0 and h > 0:
            top = self.base_y - h
            cv.claim(e['key'], (x0, top, x1, self.base_y))
            L.rrect(x0, top, x1, self.base_y, 12, fill=tone_col(b.get('tone'), 'fill'), a=a)
            with cv.container(e['key'], (x0, top, x1, self.base_y)):
                if h >= 80:
                    vs = 60
                    while vs > 40 and text_width(lab, font('ui', 800, vs)) > x1 - x0 - 20:
                        vs -= 2
                    L.text((x0 + x1) / 2, top + 46, lab, 'ui', 800, vs, 'ivory', anchor='ms', a=a * dim)
            if h < 80:
                # M3: the value label is drawn for EVERY bar, including the tiny
                # ones that used to vanish (adoptionJump / barsCompare / vintageChart)
                L.text((x0 + x1) / 2 + 130, top - 24, lab, 'ui', 800, 44,
                       tone_col(b.get('tone'), 'wall'), anchor='ms', a=a * dim)
            self.ripple(L, e, t)
        ty = 678.0
        for ln in wrap(b['label'], font('ui', 600, 40), 250, 2):
            L.text((x0 + x1) / 2, ty, ln, 'ui', 600, 40, 'ivory' if dim > 0.9 else 'muted',
                   anchor='ms', a=dim)
            ty += 40
        if b.get('tag'):
            L.text((x0 + x1) / 2, 768.0, b['tag'], 'ui', 600, 40, 'brass_hi', anchor='ms',
                   a=ramp(t, e['t'] + 1.2, 0.5) * dim, max_w=300)
    if self.stat:
        e = self.els[-1]
        a = self.card(cv, L, e, t, fill='navy', radius=16, outline='brass')
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'], e['rect']):
                size, _ = fit_size(self.stat['big'], 'display', 700, 84, x1 - x0 - 60, floor=56)
                L.text(x0 + 30, y0 + 72, self.count_text(self.stat['big'], clamp01((t - e.get('pop_t', e['t'])) / 0.8)),
                       'display', 700, size, 'brass_hi', a=a)
                ssize, slines = PROD.fit_stacked(self.stat['label'], 'ui', 600, 38, x1 - x0 - 60, 112, y1 - y0, floor=34)
                for j, ln in enumerate(slines):
                    L.text(x0 + 30, y0 + 112 + j * ssize * 1.15, ln, 'ui', 600, ssize, 'ivory', a=a)
    if p.get('footnote') and not self.stat:
        self.text_block(L, BOARD_X1, 268.0, p['footnote'], 'ui', 600, 40, 'muted', 480, 2, 44,
                        ramp(t, self.els[len(p['bars']) - 1]['t'] + 1.5, 0.6), anchor='rs')


BarsScene.draw_content = _bars_market


# ── B-1 / M2: queued elements become designed slates, not washed ghosts ────────
def _ghosts_market(self, cv, L, t: float):
    kind = self.plan.get('kind')
    if kind == 'curve':
        _curve_ghost_branch(self, cv, L, t)          # the shipped preview grammar, verbatim
        return
    if kind in ('grid', 'timeline', 'network', 'scatter', 'bars', 'zones', 'stat', 'balance',
                'prompt', 'versus', 'rows'):
        for e in self.els:
            if e['t'] <= t:
                continue
            x0, y0, x1, y1 = e['rect']
            x0, y0 = max(x0, 72.0), max(y0, 48.0)
            x1, y1 = min(x1, 1848.0), min(y1, 1008.0)
            if x1 - x0 < 60 or y1 - y0 < 44:
                continue
            # M2 slate: solid ink plate + brass hairline + corner ticks — the queued
            # element reads as deliberate staging, not as a broken box
            L.rrect(x0, y0, x1, y1, 14, fill='ink2', a=0.85)
            L.rrect(x0, y0, x1, y1, 14, outline='brass', width=2, a=0.75)
            tk = 16
            for cx0, cy0, dx, dy in ((x0 + 6, y0 + 6, 1, 1), (x1 - 6, y0 + 6, -1, 1),
                                     (x0 + 6, y1 - 6, 1, -1), (x1 - 6, y1 - 6, -1, -1)):
                L.line([(cx0, cy0), (cx0 + dx * tk, cy0)], 'brass_hi', width=3, a=0.9)
                L.line([(cx0, cy0), (cx0, cy0 + dy * tk)], 'brass_hi', width=3, a=0.9)
            lab = BOOST._ghost_label_for(self, e)
            if lab and y1 - y0 >= 56:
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
                    L.text(x0 + 24, ly, ln, 'ui', 700, size, 'muted', a=0.92, claim=False)
                    ly += size * 1.15
        return


def _curve_ghost_branch(self, cv, L, t: float):
    """The shipped curve-ghost branch, kept verbatim (F8 preview dots)."""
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
                ly = last_y - 34
            L.text(mk['x'], ly, mk['label'], 'ui', 700, size, 'ink_faint',
                   a=a, anchor='ms', max_w=230, claim=False)
            last_x1, last_y = mk['x'] + 115, ly


X1._ghosts_x = _ghosts_market


# ── H-1: chapter environment — numeral watermark + ruled-ledger wall lines ─────
def _draw_wall_motifs(cv, sc, t: float):
    """Environment motifs under the scene content (drawn straight onto the canvas
    base so they behave like the baked background and never touch the cards)."""
    ch = getattr(sc.run, 'chapter', None)
    if not isinstance(ch, dict):
        return
    d = ImageDraw.Draw(cv.frame, 'RGBA')
    ci = ch.get('index', 0) + 1
    f = font('display', 700, 340)
    num = f'{ci:02d}'
    bbox = d.textbbox((0, 0), num, font=f)
    xw, xh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    a_num = int(255 * (0.13 + 0.015 * math.sin(t * 0.5)))
    d.text((1770 - xw / 2, 330 - xh / 2), num, font=f, fill=(*ST.PAL['navy'], a_num), anchor='mm')
    for yy in (236, 245, 254):
        d.line([(120, yy), (1800, yy)], fill=(*ST.PAL['brass_deep'], int(255 * 0.10)), width=2)


# ── C-2 / C-3 / C-4: scene furniture drawn over content, under ghosts ──────────
def _draw_scene_furniture(L, sc, t: float):
    kind = sc.plan.get('kind')
    if kind == 'rows' and any(it.get('n') for it in sc.plan.get('items', [])) and len(sc.els) >= 2:
        act = sc.active(t)
        e0, e1 = sc.els[0], sc.els[min(act, len(sc.els) - 1)]
        ya = e0['rect'][1] + 46 if (e0['rect'][3] - e0['rect'][1]) >= 128 else (e0['rect'][1] + e0['rect'][3]) / 2
        yb = e1['rect'][1] + 46 if (e1['rect'][3] - e1['rect'][1]) >= 128 else (e1['rect'][1] + e1['rect'][3]) / 2
        if yb - ya > 40:
            L.line([(e0['rect'][0] + 62, ya + 30), (e0['rect'][0] + 62, yb - 30)], 'brass_deep',
                   width=3, a=0.5)
    if kind == 'stat' and getattr(sc, 'bar', None):
        b = sc.bar
        a = ramp(t, sc.bar_t - 0.4, 0.6)
        if a > 0:
            gx, gy, gr = BOARD_X1 - 132, 630.0, 58.0
            pct = clamp01(b['pct'] / 100.0)
            L.circle(gx, gy, gr, outline='ink_faint', width=8, a=0.7 * a)
            if pct > 0.01:
                L.arc(gx - gr + 8, gy - gr + 8, gx + gr - 8, gy + gr - 8, -90, -90 + 360 * pct,
                      'brass_hi', width=8, a=a)
            ang = math.radians(-90 + 360 * pct)
            L.line([(gx, gy), (gx + (gr - 16) * math.cos(ang), gy + (gr - 16) * math.sin(ang))],
                   'brass', width=4, a=a)
            L.circle(gx, gy, 6, fill='brass_hi', a=a)
            L.rrect(gx - 12, gy - 26, gx + 12, gy - 10, 4, outline='brass_hi', width=3, a=a)   # lock glyph
            L.arc(gx - 8, gy - 38, gx + 8, gy - 22, 180, 360, 'brass_hi', width=3, a=a)
    if kind == 'ring':
        bx0, by0, bx1, by1 = sc.box
        if sc.u(t) >= 1:
            n = 14
            for i in range(n):
                px, py = sc.border_point(i / n)
                L.line([(px - 5, py + 5), (px + 5, py - 5)], 'brass_deep', width=5, a=0.8)
            a_in = ramp(t, sc.inside_t + 0.3, 0.5)
            if a_in > 0:
                for dx, dy in ((-1, 0.28), (0.4, 0.34), (-0.2, 0.42)):
                    L.circle(bx0 + (bx1 - bx0) * (0.5 + 0.30 * dx), by0 + (by1 - by0) * dy, 12,
                             fill='down_hi', a=0.85 * a_in)
            a_out = ramp(t, sc.outside_t + 0.3, 0.5)
            if a_out > 0:
                ox0, oy0, ox1, oy1 = sc.out_rect
                for dx, dy in ((0.2, 0.82), (0.6, 0.2), (0.9, 0.6)):
                    L.circle(ox0 + (ox1 - ox0) * dx, oy0 + (oy1 - oy0) * dy, 12, fill='up', a=0.9 * a_out)


_prev_scene_props_mkt = X2C.scene_props


def _scene_props_market(self, cv, L, t: float):
    prev = _prev_scene_props_mkt(self, cv, L, t)
    if self.plan.get('kind') in ('statement', 'presenter', 'end', 'myth', 'prompt'):
        return prev
    _draw_scene_furniture(L, self, t)
    return prev


X2C.scene_props = _scene_props_market


# ── A-4 / D-2 / M4-camera: motion terms applied at the camera choke point ──────
# Six shipped layers fight over Scene._cam_override; composing through it is
# fragile (their frame functions reassign it per frame). Instead the market terms
# (reveal punch, statement push, long-scene close-up) are stored per frame on the
# canvas and applied inside Canvas.cam() — the single function every layer
# samples for both pixels AND claims, so guards and geometry can never disagree.
_prev_scene_draw_mkt = Scene.draw


def _scene_draw_market(self, cv, t_abs: float):
    t = max(0.0, t_abs - self.run.start)
    dur = max(1e-3, self.dur)
    u = clamp01(t / dur)
    self.grain = _grain_tiles()[int(round(t_abs * FPS)) % 8]   # B-3: animated grain
    _draw_wall_motifs(cv, self, t)                             # H-1: environment motifs
    k = 1.0                                                    # M4 punch
    for e in self.els:
        dt_ = t - e['t']
        if 0.0 <= dt_ <= 0.5:
            ue = ease_out_cubic(clamp01(dt_ / 0.5))
            k *= 1.0 + 0.045 * math.sin(math.pi * (1 - ue))
    kind = self.plan.get('kind')
    if kind == 'statement':                                    # A-4: slow push-in on holds
        k *= 1.0 + 0.05 * ease_in_out(u)
    dx_m = 0.0
    # D-2: the focus-group scenes (ladder / ways / pillars / trapdoor / eras /
    # playbook beats the narration walks through) re-stage themselves: the
    # presenter walks toward the board, then a 1.12 close-up settles on the
    # active element for the last third of the run (the shipped chain runs these
    # beats as 10-15 s sentence-level runs, so the window is per run).
    focus = self.run.beats[0].get('type') in (
        'decisionLadder', 'threeWays', 'pillarTrio', 'trapdoorList',
        'bessemerTimeline', 'playbookLadder')
    if kind in ('rows', 'timeline') and focus and dur >= 8 and self.els:
        if t >= dur * 0.58 and not getattr(self, '_walked_close', False):
            self._walked_close = True
            if self.ch is not None:
                self.go(S.CLOSE_X - 12.0, dur=1.2)
        if t >= dur * 0.62 and getattr(self, '_walked_close', False):
            uc = ease_in_out(clamp01((t - dur * 0.62) / max(1e-3, dur * 0.30)))
            k *= 1.0 + 0.12 * uc
            act = self.els[min(self.active(t), len(self.els) - 1)]
            ex = (act['rect'][0] + act['rect'][2]) / 2
            dx_m = max(-115.0 * uc, min(115.0 * uc, (960.0 - ex) * (1.0 + 0.12 * uc))) * uc
    ch = self.ch
    xs0 = [BOARD_X0] + [e['rect'][0] for e in self.els]
    xs1 = [BOARD_X1] + [e['rect'][2] for e in self.els]
    tops = [58.0 if self.plan.get('kicker') else 1e9,
            114.0 if self.plan.get('title') else 1e9] + [e['rect'][1] for e in self.els]
    bots = [e['rect'][3] for e in self.els]
    if ch is not None:
        xs0.append(ch.x - 90 * ch.scale)
        xs1.append(ch.x + 90 * ch.scale)
        tops.append(GROUND - 404 * ch.scale)
        bots.append(GROUND + 4 * ch.scale)
    cv._mkt = (k, dx_m, max(min(xs0), 72.0), min(max(xs1), 1848.0),
               max(min(tops), 48.0), min(max(bots), 840.0))
    return _prev_scene_draw_mkt(self, cv, t_abs)


Scene.draw = _scene_draw_market

_orig_canvas_cam = ST.Canvas.cam


def _canvas_cam_market(self, x: float, y: float):
    sx, sy = _orig_canvas_cam(self, x, y)
    m = getattr(self, '_mkt', None)
    if m is None:
        return sx, sy
    k, dx_m, x_left, x_right, top_min, bot_max = m
    if k == 1.0 and dx_m == 0.0:
        return sx, sy                       # no market motion this frame: shipped camera untouched
    s = self.cam_scale * k
    lo_x = 76.0 - (960.0 + (x_left - 960.0) * s)
    hi_x = 1848.0 - (960.0 + (x_right - 960.0) * s)
    lo_y = 48.0 - (540.0 + (top_min - 540.0) * s)
    hi_y = 840.0 - (540.0 + (bot_max - 540.0) * s)
    ot_x = min(max(self.cam_dx * k + dx_m, lo_x), hi_x)     # effective x offset, guarded
    ot_y = min(max(self.cam_dy * k, lo_y), hi_y)            # effective y offset, guarded
    return 960.0 + (sx - 960.0) * k + (ot_x - self.cam_dx * k), \
        540.0 + (sy - 540.0) * k + (ot_y - self.cam_dy * k)


ST.Canvas.cam = _canvas_cam_market


# ── A-2: chapter cards gain the seal stamp + animated grain ─────────────────────
# The shipped card (ledger_final._chapter_draw_final + ledger_pro wrap) already
# moves: walk-in, title cascade, rule draw, agenda dots, strap. This wrapper adds
# the notary seal (stamped with overshoot at t=1.15) and the animated grain; the
# seal sits at x 1450, clear of the numeral (spans ~1560..1784) and the strap.
_prev_card_draw_mkt = ChapterCard.draw


def _chapter_card_draw_market(self, cv, t_abs: float):
    self.grain = _grain_tiles()[int(t_abs * FPS) % 8]           # B-3: animated grain
    prev = _prev_card_draw_mkt(self, cv, t_abs)
    t = max(0.0, t_abs - self.start)
    L = cv.layer()
    sk = pop_k(t, 1.15, 0.5)
    if sk > 0.01:
        sx, sy, sr = 1450.0, 296.0, 88.0 * sk
        L.circle(sx, sy, sr, outline='brass_hi', width=6, a=sk)
        L.circle(sx, sy, sr * 0.78, outline='brass', width=3, a=sk * 0.9)
        L.text(sx, sy + 8, 'PL', 'ui', 800, 44, 'brass_hi', anchor='mm', a=sk)
    L.commit()
    return prev


ChapterCard.draw = _chapter_card_draw_market

# ── B-3 (final path): the shipped frame_up2 never composites the style grain —
# the film ships with NO film grain at all (the style layer's grain is dead code
# on this path). The market layer adds ANIMATED grain in the same post-frame hook
# the final chain already runs, so the whole film gets living texture.
_prev_light_sweep_mkt = None


def _install_grain_hook():
    from ledger_premium import render_up as RUP
    global _prev_light_sweep_mkt
    _prev_light_sweep_mkt = RUP.light_sweep

    def _light_sweep_market(img, t: float, *a, **kw):
        from PIL import Image as _I
        tile = _grain_tiles()[int(round(t * FPS)) % 8]
        was_rgb = img.mode == 'RGB'
        if not was_rgb:
            img = img.convert('RGB')
        out = _I.alpha_composite(img.convert('RGBA'), tile)
        out = out.convert('RGB')
        return _prev_light_sweep_mkt(out, t, *a, **kw)

    RUP.light_sweep = _light_sweep_market


_install_grain_hook()



print('ledger_market.fixes applied (B-1..L-4)')
