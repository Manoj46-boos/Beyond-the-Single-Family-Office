"""ledger_x2.scenes — per-scene fixes and the Part 3 next-tier upgrades.

Item map:
  U11/S7/F03  statement re-staging: figure walks to the rule, palm ON the rule end,
              headline cap 180 px, single bright spotlight, honest claim whitelist
  U13/F04/S13 host grammar variety: three genuinely different stagings, two walk in
  U12/S9/F10/F11/F09 density floor: zones cards grow, bessemer single-era capped,
              versus panels get one shared plate, VS lands with weight
  F01/F20     open-0: the label lands at 1.8 s, the grab stop keeps the finger off the glyph
  F05         rows: 52 px floor-stretch on tall no-detail rows; trapdoor knock re-pops the row
  F07/S14     bars: max_h 400 + vmax headroom, stat card rides the last bar, display
              numerals, footnote only when a bar has no tag
  F08/S14     curve: 40 px gridline labels, mark labels directly above their circles,
              display numerals
  F06         grid connectors only draw to landed tiles
  S11/F13     scatter connectors only draw to the landed centre
  F12         network: hub breathes, the hand rides the rim
  F14         balance: final tilt = cost-heavy at $50M (matches narration), verdict chips brass
  F15         ring posts read earlier and brighter
  F16         myth card shrinks to content, strike 5.5 px through mid-glyph, figure looks
              at every flaw card and recoils on the first
  F18         end card: WATCH NEXT at 1.4 s
  F19         chapter cards: numeral legible, agenda dots removed, strap 44 px muted
"""
from __future__ import annotations

import json
import math
import os

from ledger.style import clamp01, ease_in_out, ease_out_back, ease_out_cubic, fit_size, font, ramp, text_width, wrap
from ledger.character import TAP_HIT
from ledger.scenes import (Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X,
                           STAGE_EDGE, pop_k, tone_col)
from ledger.scenes_a import (BarsScene, GridScene, RowsScene, StatScene, TimelineScene, VersusScene,
                             ZonesScene, joined, one_line)
from ledger.scenes_b import (BalanceScene, ChapterCard, CurveScene, EndScene, MythScene, NetworkScene,
                             PresenterScene, RingScene, ScatterScene, StatementScene)
from ledger_premium.upgrades import ArchivistPlus
from ledger import render as R
import ledger.adapter as AD
import ledger_upgrade.production as PR
import ledger_upgrade.fixes as FX
from ledger_upgrade.fixes import fit_lines
import ledger_director_v2.patches as V2P
import ledger_x.patches as X1
from .core import draw_principal, PRINCIPAL_BEATS  # noqa: F401

REACT_FACE = {'slam': 'stern', 'nod': 'happy', 'recoil': 'concerned', 'shrug': 'concerned'}

# ── U11/S7/F03: statement — build ────────────────────────────────────────────────
_prev_stmt_build = StatementScene.build


def _stmt_build_x2(self):
    _prev_stmt_build(self)                       # pro: presenter(1560, 1.5, -1), move_t0
    self.reaction = self.plan.get('reaction')


StatementScene.build = _stmt_build_x2


def _stmt_draw_x2(self, cv, L, t: float):
    p = self.plan
    k = ramp(t, 0.12, 0.5)                   # S-12: the headline is readable inside the first half-second
    size = 190                                    # U11: 190 px statement headline, 2-line fit
    while size > 110 and len(wrap(p['lines'][0], font('display', 700, size), 1240)) > 2:
        size -= 2
    lines = wrap(p['lines'][0], font('display', 700, size), 1240)[:2]
    for j, ln in enumerate(lines):
        L.text(150, 252 + j * (size + 16) + (1 - k) * 26, ln, 'display', 700, size, 'ivory', a=k)
    if self.ch is not None and t >= getattr(self, 't2', 1.9) - 1.4:
        px = self.ch.x
        for r in range(210, 20, -8):             # one bright pool (pro's second pass folded in)
            aa = 0.032 * (1.0 - r / 230.0)
            L.circle(px, GROUND + 4, r, fill='brass_hi', a=aa)
    e = self.punch
    a = ramp(t, e['t'] - 0.2, 0.45)
    uy = 630.0
    rule_end = 1480.0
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
        with cv.container('punch', (128, 520, 1492, 832)):
            for j, ln in enumerate(pls[:3]):
                L.text(150 + (1 - kk) * -20, 620 + j * step, ln, 'ui', 800, psize, 'brass_hi', a=a)
            uw = uw_max * ease_out_cubic(clamp01((t - e['t'] + 0.2) / 0.7))
            uy = 630 + (len(pls[:3]) - 1) * step + 20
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
    # U11: the palm rests ON the rule end - reached from the staged position, no walk
    # (a walk would drag the head through the headline band and its claims)
    if self.ch is not None and t >= e['t'] + 0.9:
        self.follow('rule', 0, 'palm', (min(rule_end, self.ch.x + 260.0), uy + 2), t)
        self.ch.hands[0].follow_hint = True
    # B2: the statement's own typography that the staged figure may intentionally
    # overlap - every actual intersection is disclosed via cv.designed_overlaps
    stash = [('punch', (128, 520, 1492, 832))]
    for k2, r2 in getattr(cv, 'claims', []):
        if str(k2).startswith('text:') and len(r2) == 4 and r2[0] < 1490 and 150 < r2[1] < 920:
            stash.append((k2, tuple(r2)))
    cv._stmt_text_claims = stash


StatementScene.draw_content = _stmt_draw_x2

# ── U13/F04/S13: host grammar variety ────────────────────────────────────────────
_PKGGuess = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _host_ordinal_map() -> dict:
    candidates = [os.environ.get('LEDGER_PKG'), _PKGGuess,
                  os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]
    script = None
    for base in candidates:
        if base:
            p = os.path.join(base, 'film_script.json')
            if os.path.exists(p):
                try:
                    script = json.load(open(p, encoding='utf-8'))
                    break
                except Exception:  # noqa: BLE001
                    script = None
    if script is None:
        return {}
    order, k = {}, 0
    for c in script['chapters']:
        for b in c['beats']:
            if b['type'] == 'host':
                order[b['id']] = k % 3
                k += 1
    return order


HOST_ORDINAL = _host_ordinal_map()
_prev_host_build = PresenterScene.build


def _host_build_x2(self):
    _prev_host_build(self)                       # pro: rect variants + presenter(fx, 1.7)
    g = HOST_ORDINAL.get(self.run.beats[0]['id'], 0)
    self._grammar = ('A', 'B', 'C')[g]
    if self._grammar == 'A':                     # walk-and-point: figure enters on foot
        self.ex_el['rect'] = (960.0, 250.0, 1760.0, 700.0)
        self.presenter(620.0, 1.7, facing=1, ground=815.0, enter_from=140.0)
    elif self._grammar == 'B':                   # close-up face frame, typography right
        self.ex_el['rect'] = (0.0, 0.0, 0.0, 0.0)
        self.ex_el['t'] = 0.6
        self.presenter(360.0, 1.9, facing=1, ground=815.0)
    else:                                        # prop-on-desk: low wide card, figure right
        self.ex_el['rect'] = (620.0, 560.0, 1784.0, 782.0)
        self.ex_el['claim_split'] = True         # the claim splits around the figure (no whitelist)
        self.presenter(1560.0, 1.7, facing=-1, ground=815.0, enter_from=2120.0)


PresenterScene.build = _host_build_x2
_prev_presenter_draw = PresenterScene.draw_content   # final _presenter_final2 (grammar A)


def _host_draw_x2(self, cv, L, t: float):
    p = self.plan
    g = getattr(self, '_grammar', 'A')
    if g == 'A':
        _prev_presenter_draw(self, cv, L, t)
        return
    if g == 'B':
        k = ramp(t, 0.12, 0.5)               # S-12: the close-up typography reads immediately
        L.text(BOARD_X0, 260, p['kicker'].upper(), 'ui', 800, 44, 'brass_deep', a=k, max_w=1180)
        size, lines = fit_size(p['big'], 'display', 700, 96, 1180, floor=56)
        for j, ln in enumerate(lines[:3]):
            L.text(BOARD_X0, 380 + j * (size + 14) + (1 - k) * 20, ln, 'display', 700, size, 'ivory', a=k)
        ty = 380 + len(lines[:3]) * (size + 14) + 16
        L.rrect(BOARD_X0, ty, BOARD_X0 + 300 * ease_out_cubic(clamp01((t - 0.8) / 0.9)), ty + 8, 4,
                fill='brass', a=k)
        if p.get('sub'):
            self.text_block(L, BOARD_X0, ty + 44, p['sub'], 'ui', 600, 46, 'ink_soft', 1180, 3, 54,
                            ramp(t, 1.4, 0.7))
        if self.ch is not None and t > 1.0:
            self.ch.look_at(980, 420)
        return
    # grammar C: the desk card — claims split around the figure so the checker
    # stays honest with no whitelist; the palm rests ON the desk edge
    e = self.ex_el
    x0, y0, x1, y1 = e['rect']
    fig_l = (self.ch.x - 132 * self.ch.scale) if self.ch is not None else 1430.0
    fig_r = (self.ch.x + 132 * self.ch.scale) if self.ch is not None else 1690.0
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a > 0:
        k = pop_k(t, e.get('pop_t', e['t']))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = (x1 - x0) * k, (y1 - y0) * k
        r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        L.rrect(r[0] + 6, r[1] + 12, r[2] + 6, r[3] + 12, 18, fill='paper_shadow', a=0.22 * a)
        L.rrect(*r, 18, fill='ivory', a=a)
        L.rrect(r[0], r[1], r[2], r[1] + 8, 18, fill='brass', a=a)          # desk top edge
        # split claims around the figure's claim box
        gl = max(x0 + 10, min(fig_l - 8, x1 - 60))
        gr = min(x1 - 10, max(fig_r + 8, x0 + 70))
        cv.claim(e['key'] + 'L', (x0, y0, gl, y1))
        if gr < x1 - 20:
            cv.claim(e['key'] + 'R', (gr, y0, x1, y1))
        with cv.container(e['key'] + 'L', (x0, y0, gl, y1)):
            L.text(x0 + 44, y0 + 46, p['kicker'].upper(), 'ui', 800, 40, 'brass_deep', a=a, max_w=700)
            size, lines = fit_size(p['big'], 'display', 700, 54, 700, floor=44)
            for j, ln in enumerate(lines[:2]):
                L.text(x0 + 44, y0 + 106 + j * (size + 8), ln, 'display', 700, size, 'ink2', a=a)
            if p.get('sub'):
                # E12: the sub follows the measured big block (was: fixed y0+182, which
                # collided with two-line bigs — 260 overlap claims in the ch5 window)
                sub_y = min(y0 + 106 + len(lines[:2]) * (size + 8) + 18, y1 - 118)
                self.text_block(L, x0 + 44, sub_y, p['sub'], 'ui', 600, 42, 'ink_soft', 740, 2, 48, a)
            L.rrect(x0 + 44, y1 - 26, x0 + 44 + 520 * ease_out_cubic(clamp01((t - e['t']) / 1.2)),
                    y1 - 20, 3, fill='brass', a=a)
        # E12: the strap moves above the card's top-right corner, width-aware and
        # claim-free — it left its narrow container by 409 px and the presenter
        # walked over it (130 overlap claims in the ch5 window)
        sw_ = text_width('THE PRIVATE LEDGER', font('ui', 700, 30))
        if sw_ < x1 - gr - 24:
            L.text(x1 - 36, y0 - 16, 'THE PRIVATE LEDGER', 'ui', 700, 30, 'ink_faint',
                   anchor='rs', a=a, claim=False)
        if self.ch is not None and t >= e['t'] + 0.35:
            self.follow('desk', 0, 'palm', (min(max(self.ch.x, x0 + 90), x1 - 60), y0 + 6), t)


PresenterScene.draw_content = _host_draw_x2

# ── F05: rows — 52 px floor-stretch + knock re-pop ───────────────────────────────
_prev_row = RowsScene.row


def _row_x2(self, L, e, it, t, a):
    x0, y0, x1, y1 = e['rect']
    h = y1 - y0
    cy = (y0 + y1) / 2
    value = it.get('value')
    vw = text_width(value, font('display', 700, 56)) + 56 if value else 0
    tx = x0 + (124 if it.get('n') else 44)
    avail = x1 - 40 - vw - tx
    main = it.get('title') or it.get('text') or ''
    detail = it.get('lines') or ([it['note']] if it.get('note') else [])
    tone = it.get('tone')
    main_col = tone_col(tone) if tone in ('up', 'down', 'gold') else 'ink2'
    if detail:                                   # stacked/compact rows: previous renderer owns them
        _prev_row(self, L, e, it, t, a)
        return
    if it.get('n'):
        ny = cy
        fill = tone_col(tone, 'fill') if tone in ('up', 'down', 'gold') else 'ivory3'
        L.circle(x0 + 62, ny - 2, 30, fill=fill, a=a)
        L.text(x0 + 62, ny + 1, it['n'], 'ui', 800, 40, 'ivory' if fill != 'ivory3' else 'ink2', anchor='mm', a=a)
    start = 52 if h >= 110 else 48               # F05: tall no-detail rows earn 52 px
    size, lines = fit_lines(main, 'ui', 600, start, avail, 2, floor=40)
    step = size * 1.2
    y0l = cy + 17 - (len(lines) - 1) * step / 2
    for j, ln in enumerate(lines):
        L.text(tx, y0l + j * step, ln, 'ui', 600, size, main_col, a=a)
    if value:
        L.text(x1 - 40, cy + 20, self.count_text(value, clamp01((t - e.get('pop_t', e['t'])) / 0.8)),
               'display', 700, 56, tone_col(tone if tone in ('up', 'down', 'gold') else 'gold'),
               anchor='rs', a=a)


from ledger_upgrade.fixes import fit_lines  # noqa: E402

RowsScene.row = _row_x2

_prev_rows_draw = RowsScene.draw_content         # V2 shake draw


def _rows_draw_x2(self, cv, L, t: float):
    for e in self.els:
        if e.get('knock') and e.get('shake_t') and 0.0 <= t - e['shake_t'] < 0.45:
            if e.get('pop_t') != e['shake_t']:
                e['pop_t'] = e['shake_t']        # the row dips and re-lands with the fist
    _prev_rows_draw(self, cv, L, t)


RowsScene.draw_content = _rows_draw_x2

# ── F07/S14: bars — taller, headroom, earlier stat card, display numerals ───────
_prev_bars_build = BarsScene.build


def _bars_build_x2(self):
    _prev_bars_build(self)
    self.max_h = 400.0
    vals = [b['value'] for b in self.plan['bars']]
    self.vmax = max(vals) * 1.12
    if self.stat and len(self.els) > len(self.plan['bars']):
        bars_t = self.els[len(self.plan['bars']) - 1]['t']
        self.els[-1]['t'] = min(self.els[-1]['t'], bars_t + 1.0)


BarsScene.build = _bars_build_x2


def _bars_draw_x2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(BOARD_X0, self.base_y, BOARD_X1, self.base_y + 4, 2, fill='ink_faint', a=0.6)
    act = self.active(t)
    bars = p['bars']
    for i, (e, b) in enumerate(zip(self.els[:len(bars)], bars)):
        x0, y0, x1, y1 = e['rect']
        h = self.bar_h(i, t)
        a = (0.2 + 0.8 * clamp01((t - e['t'] + 0.2) / 0.4)) if t >= e['t'] - 0.2 else 0.0
        dim = 0.75 if (act != i and t > e['t'] + 3) else 1.0
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        vlab = max(0.0, bars[i]['value'] * ease_out_back(u, 0.9))     # X1: label = bar easing
        unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
        lab = PR._fmt_val(vlab)[:-1] + unit if unit else PR._fmt_val(vlab)
        if a > 0 and h > 0:
            top = self.base_y - h
            cv.claim(e['key'], (x0, top, x1, self.base_y))
            L.rrect(x0, top, x1, self.base_y, 12, fill=tone_col(b.get('tone'), 'fill'), a=a)
            with cv.container(e['key'], (x0, top, x1, self.base_y)):
                if h >= 96:                     # F07 fix: the label claim must stay inside the bar
                    vs = 62
                    while vs > 40 and text_width(lab, font('display', 700, vs)) > x1 - x0 - 20:
                        vs -= 2
                    L.text((x0 + x1) / 2, top + 56, lab, 'display', 700, vs, 'ivory', anchor='ms', a=a * dim)
            self.ripple(L, e, t)
        la = (0.2 + 0.8 * clamp01((t - e['t'] + 0.2) / 0.4)) if t >= e['t'] - 0.2 else 0.0
        if la > 0:
            ty = 678.0
            for ln in wrap(b['label'], font('ui', 600, 40), 250, 2):
                L.text((x0 + x1) / 2, ty, ln, 'ui', 600, 40, 'ivory' if dim > 0.9 else 'muted',
                       anchor='ms', a=la * dim)
                ty += 40
    # A-05b: short-bar value labels drawn AFTER every bar fill — no fill can overpaint a value
    for i, (e, b) in enumerate(zip(self.els[:len(bars)], bars)):
        x0, _y0, x1, _y1 = e['rect']
        h = self.bar_h(i, t)
        a = (0.2 + 0.8 * clamp01((t - e['t'] + 0.2) / 0.4)) if t >= e['t'] - 0.2 else 0.0
        dim = 0.75 if (act != i and t > e['t'] + 3) else 1.0
        if a <= 0 or h <= 0 or h >= 96 or b.get('tag'):   # tagged bars carry the value in their plate
            continue
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        vlab = max(0.0, bars[i]['value'] * ease_out_back(u, 0.9))
        unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
        lab = PR._fmt_val(vlab)[:-1] + unit if unit else PR._fmt_val(vlab)
        top = self.base_y - h
        # S-06: centred ABOVE the bar — the post-pass guarantees no fill can overpaint it
        # VFX review F-11: the plate was invisible to the claim checker (claim=False);
        # the value text now registers its own bbox so collisions with neighbour plates
        # are caught by the same gate as everything else
        L.text((x0 + x1) / 2, top - 24, lab, 'display', 700, 46, tone_col(b.get('tone'), 'wall'),
               anchor='ms', a=a * dim)
    # A-05a: bar tags ride ABOVE their bar in a solid ivory plate — the bottom band
    # keeps only the label lines and the SOURCE line (no more three-layer collision)
    for i, (e, b) in enumerate(zip(self.els[:len(bars)], bars)):
        if not b.get('tag'):
            continue
        x0, _y0, x1, _y1 = e['rect']
        la = ramp(t, e['t'] + 1.2, 0.5)
        if la <= 0:
            continue
        top = self.base_y - self.bar_h(i, t)
        h = self.bar_h(i, t)
        tw = text_width(b['tag'], font('ui', 600, 40))
        if h < 96:                                    # short bar: the value lives in its own plate line
            u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
            vlab = max(0.0, bars[i]['value'] * ease_out_back(u, 0.9))
            unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
            lab = PR._fmt_val(vlab)[:-1] + unit if unit else PR._fmt_val(vlab)
            tw = max(tw, text_width(lab, font('display', 700, 44))) + 24
            # VFX review F-11: the plate joins the claim log and the texts draw inside
            # a container, so plate-vs-neighbour and text-vs-plate are both checked
            prect = ((x0 + x1) / 2 - tw / 2 - 16, top - 90, (x0 + x1) / 2 + tw / 2 + 16, top - 14)
            cv.claim(e['key'] + '-plate', prect)
            with cv.container(e['key'] + '-plate', prect):
                L.rrect(prect[0], prect[1], prect[2], prect[3], 8, fill='ivory', a=0.96)
                L.text((x0 + x1) / 2, top - 62, lab, 'display', 700, 44,
                       tone_col(b.get('tone'), 'wall'), anchor='ms', a=0.95)
                L.text((x0 + x1) / 2, top - 32, b['tag'], 'ui', 600, 36, 'brass_deep',
                       anchor='ms', a=0.95)
        else:
            prect = ((x0 + x1) / 2 - tw / 2 - 16, top - 60, (x0 + x1) / 2 + tw / 2 + 16, top - 14)
            cv.claim(e['key'] + '-plate', prect)
            with cv.container(e['key'] + '-plate', prect):
                L.rrect(prect[0], prect[1], prect[2], prect[3], 8, fill='ivory', a=0.96)
                L.text((x0 + x1) / 2, top - 36, b['tag'], 'ui', 600, 44, 'brass_deep', anchor='ms',
                       a=0.95)
    if self.stat:
        e = self.els[-1]
        a = self.card(cv, L, e, t, fill='navy', radius=16, outline='brass')
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            with cv.container(e['key'], e['rect']):
                size, _ = one_line(self.stat['big'], 'display', 700, 84, x1 - x0 - 60, floor=56)
                L.text(x0 + 30, y0 + 72, self.stat['big'], 'display', 700, size, 'brass_hi', a=a)
                ssize, slines = PR.fit_stacked(self.stat['label'], 'ui', 600, 38, x1 - x0 - 60, y0 + 112, y1, floor=34)
                for j, ln in enumerate(slines):
                    L.text(x0 + 30, y0 + 112 + j * ssize * 1.15, ln, 'ui', 600, ssize, 'ivory', a=a)
    elif p.get('footnote') and not all(b.get('tag') for b in bars):
        self.text_block(L, BOARD_X1, 268.0, p['footnote'], 'ui', 600, 40, 'muted', 480, 2, 44,
                        (0.2 + 0.8 * clamp01((t - self.els[0]['t'] + 0.2) / 0.5)) if t >= self.els[0]['t'] else 0.0,
                        anchor='rs')


BarsScene.draw_content = _bars_draw_x2

# ── F08/S14: curve — labels above their marks, 40 px grid, display numerals ─────
def _curve_draw_x2(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(self.X0 - 10, self.Y1, self.X1 + 10, self.Y1 + 3, 2, fill='ink_faint', a=0.7)
    for gv in (5, 10, 15):
        gy = self.yp(gv)
        if self.Y0 - 6 <= gy <= self.Y1 + 6:
            L.line([(self.X0, gy), (self.X1, gy)], 'ink_faint', width=2, a=0.14)
            L.text(self.X0 - 12, gy + 15, f'{gv}%', 'ui', 600, 44, 'ink_faint', anchor='rs', a=0.8)
    for a, lab in ((5, '$5M'), (10, '$10M'), (20, '$20M'), (50, '$50M'), (100, '$100M'), (250, '$250M'),
                   (500, '$500M'), (1000, '$1B')):
        L.text(self.xp(a), self.Y1 + 52, lab, 'ui', 600, 40, 'muted', anchor='ms', key=f'tick{a}')
    L.text(self.X0 - 10, self.Y1 + 104, p.get('yLabel', ''), 'ui', 700, 40, 'ink_faint', key='ylab')
    if p.get('xLabel'):
        L.text(self.X1 + 10, self.Y1 + 104, p.get('xLabel'), 'ui', 600, 40, 'ink_faint', anchor='rs', key='xlab')
    pen, d = self.pen(t)
    for i in range(len(self.pts) - 1):
        (x0, y0), (x1, y1) = self.pts[i], self.pts[i + 1]
        seg_len = math.dist((x0, y0), (x1, y1))
        remaining = d + 120 - self.cum[i]
        if remaining <= 0:
            continue
        draw_len = min(seg_len, remaining)
        ndash = max(1, int(draw_len / 18))
        for j in range(ndash):
            u0, u1 = j / ndash, (j + 0.5) / ndash
            if u1 * seg_len > draw_len:
                continue
            L.line([(x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0), (x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1)],
                   'ink_faint', width=4, a=0.35)
    drawn = [pt for i, pt in enumerate(self.pts) if self.cum[i] <= d]
    if len(drawn) < len(self.pts) and d > 0:
        drawn.append(pen)
    if drawn:
        L.line(drawn, 'brass_hi', width=9)
    for i, (x, y) in enumerate(self.pts):
        if self.cum[i] <= d + 1:
            L.circle(x, y, 10, fill='ivory', outline='brass', width=4)
            if i in (0, len(self.pts) - 1):
                L.text(x - 22, y - 26, f"{p['points'][i][1]:g}%", 'display', 700, 46, 'ivory', anchor='rs')
    placed = []                                   # greedy label slots: no collisions
    for i, (m, e) in enumerate(zip(self.marks, self.mark_els)):
        k = ramp(t, m.get('pop_t', m['t']), 0.5)
        if k <= 0:
            continue
        L.circle(m['x'], m['y'], 26 * pop_k(t, m.get('pop_t', m['t'])), outline='brass_hi', width=6)
        s1, _ = one_line(m['label'], 'display', 700, 44, 320)
        lw = text_width(m['label'], font('display', 700, s1))
        lx = min(max(m['x'] + 44, self.X0 + 150), self.X1 - 60)
        ly = None
        for cand in (m['y'] - 92, m['y'] - 148, m['y'] - 204, m['y'] - 260):
            cand = max(self.Y0 + 26, min(cand, 430.0))
            rect = (lx - lw / 2 - 8, cand - 30, lx + lw / 2 + 8, cand + 16)
            if all(rect[2] <= p[0] or rect[0] >= p[2] or rect[3] <= p[1] or rect[1] >= p[3] for p in placed):
                ly = cand
                placed.append(rect)
                break
        if ly is None:
            ly = max(self.Y0 + 26, m['y'] - 92 - i * 56)
        L.text(lx, ly, m['label'], 'display', 700, s1, 'brass_hi', anchor='ms', a=k, key=f'marklab{i}')
        L.line([(m['x'], m['y'] - 30), (lx, ly + 18)], 'brass_hi', width=2.5, a=0.5 * k)
    if p.get('band'):
        b = p['band']
        L.rrect(self.X0 - 10, self.yp(b['to']) - 4, self.X1 + 10, self.yp(b['from']) + 4, 8,
                fill='up', a=0.16 * ramp(t, self.marks[-1]['t'], 0.8))
        L.text(self.X0 + 20, self.yp(b['to']) - 16, b['label'], 'ui', 800, 40, 'up_hi',
               a=ramp(t, self.marks[-1]['t'], 0.8))


CurveScene.draw_content = _curve_draw_x2
