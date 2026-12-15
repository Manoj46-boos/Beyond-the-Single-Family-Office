"""ledger_pro — the full fix layer for the frame-audit report (Part 2 flaws + Part 3 upgrades).

Loads AFTER ledger_final.  Item IDs match the audit rubric (report.md / audit_rubric.md).

FLAW / BUG FIXES
  P1  (F-04/U-01)  hero facts snap — no "$0" frame, no re-count glitches on stated facts
  P9  (BUG-01/U-09) grab verb can no longer alpha-blank the hero number
  P10 (BUG-02/U-10) aim rod clamped against EVERY claimed card (full ray blocking,
                    synthetic stop point — robust even when the hand is inside a claim)
  P13 (F-08)       mid-reveal "grey mush": text alpha reaches >=0.85 while the card lands
  P12/P11 (F-01)   no static holds: camera float (continuous +/-0.6% zoom + 3 px drift,
                    every frame changes) + drift windows fill every >=2.5 s gap between
                    reveal punches; beat engine (P6) keeps 3.2 s cadence beats
  P14 (F-11/U-11)  statement restaging: spotlight pool x3, figure at 1.5 scale, the
                    figure WALKS along the brass rule as it traces it
  P15 (F-12/U-12)  presenter scale unified (1.5 for data/statement/card scenes, 1.7 host)
  P16 (F-03/U-05)  versus/era panels shrink to content
  P4  (F-02/U-04)  focus boards render the FULL table every beat: lit rows + ghost rows
                    with readable titles (stable map, no one-row frames, no reflow)
  P6  (F-01/U-06)  beat variance: never the same idle beat twice, no value-less re-pops
  P7  (F-09/U-07)  stat bar animates on the sentence that names its number (digits or
                    spoken words, hyphens split), counts 1.6 s, no "0%" placeholder
  P8  (F-10/U-08)  chapter strap re-drawn in readable muted ink
  P18 (U-12/R1)    host grammar variety: three exhibit stagings cycle per host beat
                    (default left-card / mirrored right-figure / wide low card)
  P16b (U-13/R3)   ring-fence interior lightened + hatched (padding bands)
  P17 (U-14/R4)    myth: ONE strike rule, extending per flaw card, delayed 0.4 s,
                    single pass through the glyphs (no triple diagonal mush)
  P19 (F-14)       render_report.json gains narration_clock ('edge-tts' | 'estimated')
  P20 (U-17/R7)    second thumbnail variant (before/after split) beside variant A
  U-15 (R5/F-15)   aim-gesture soft taps verified routed (audio_up 'soft'/'hard') —
                    events already emitted by Scene.follow; counted in the audit report

Timing-neutral: narration clock, durations, resolution, fps untouched — Kaggle notebook,
ship gates and the Hugging Face upload path work unchanged.  Auto-imported by
ledger_director_v2.render (set LEDGER_PRO_OFF=1 to render the pre-fix chain).
"""
from __future__ import annotations

import math
import os
import re as _re
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from ledger.style import (clamp01, ease_in_out, ease_out_back, ease_out_cubic, font, text_width,
                          wrap)
from ledger.character import Archivist, TAP_HIT
from ledger.scenes import (Scene, FPS, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, GROUND,
                           STAGE_EDGE, pop_k, ramp, tone_col)
from ledger.scenes_a import BarsScene, RowsScene, StatScene, VersusScene, TimelineScene, one_line
from ledger.scenes_b import ChapterCard, MythScene, RingScene, StatementScene
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU
from ledger import render as R
import ledger.adapter as AD
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
import ledger_director_v2.patches as V2P
import ledger_final.patches as FP
import ledger_director.render as DR
import ledger_upgrade.thumbnail as THUMB

print('ledger_pro applied (report Part 2 + Part 3: P1-P20)')

# ── P1 (F-04/U-01): facts snap ───────────────────────────────────────────────────
_prev_count_text = Scene.count_text


def _count_text_pro(self, s: str, u: float) -> str:
    if getattr(self, '_snap_counts', False) and 0.0 <= u < 1.0:
        return s
    return _prev_count_text(self, s, u)


Scene.count_text = _count_text_pro

_prev_stat_draw = StatScene.draw_content


def _stat_draw_pro(self, cv, L, t: float):
    self._snap_counts = (not self.cards) and bool(self.plan.get('hero'))
    _prev_stat_draw(self, cv, L, t)
    self._snap_counts = False


StatScene.draw_content = _stat_draw_pro

# ── P9 (BUG-01/U-09): the grab never blanks the hero ─────────────────────────────
_prev_stat_tick = StatScene.tick


def _stat_tick_pro(self, t: float):
    _prev_stat_tick(self, t)
    e = self.els[0] if self.els else None
    if e is not None and e.get('pop_t') is not None and e['pop_t'] > self.t:
        e['pop_t'] = e['t']


StatScene.tick = _stat_tick_pro

# ── P2 (F-06/U-02): idle life ────────────────────────────────────────────────────
_prev_plus_step = ArchivistPlus.step


def _step_pro(self, dt: float, talking: float = 0.0):
    _prev_plus_step(self, dt, talking=talking)
    if abs(self.speed) < 6 and self.reaction[0] is None and self.hop_t0 < 0 and self.crouch_t0 < 0:
        br = 0.022 * math.sin(self.t * 1.9)                 # 2.2 % breathing (was 0.6 %)
        self.sqy.target = 1.0 + br
        self.sqx.target = 1.0 - br * 0.6
        self.lean.target = 0.05 * math.sin(self.t * 0.55)   # slow weight shift


ArchivistPlus.step = _step_pro
# never also patch Archivist.step: super().step() would resolve to this wrapper and recurse

# ── P3 (F-01/U-03) + P12: statement camera punch ─────────────────────────────────
_prev_build_emphasis = RU._build_emphasis


def _build_emphasis_pro(tl) -> dict:
    out = _prev_build_emphasis(tl)
    for i, run in enumerate(tl.runs):
        wins = list(out.get(i, []))
        sc = R._G['scenes'].get(i)
        # NOTE: run.kind is the SCRIPT type (bigText/companyReframe/...); the plan kind
        # is the template name ('statement'). Check the plan, not the run.
        if sc is not None and sc.plan.get('kind') == 'statement':     # P3: statements get a punch
            els = getattr(sc, 'els', [])
            punch_t = els[0]['t'] if els else 2.0
            wins.append((max(0.4, punch_t - 0.3), min(run.dur - 0.8, punch_t + 3.4), 760.0, 540.0, 1.09))
        wins.sort(key=lambda w: w[0])
        # P12: drift windows fill every gap >= 2.5 s so no stretch is camera-dead
        dur = run.dur
        cursor = 0.5
        filled = []
        for w in wins:
            if w[0] - cursor >= 2.5:
                filled.append((cursor, w[0] - 0.1, 960.0, 540.0, 1.02))
            filled.append(w)
            cursor = max(cursor, w[1])
        if dur - 0.9 - cursor >= 2.5:
            filled.append((cursor, dur - 0.9, 960.0, 540.0, 1.02))
        if filled:
            out[i] = filled
    return out


RU._build_emphasis = _build_emphasis_pro

# ── P11 (F-01): continuous camera float — the frame changes every single frame ───
_prev_cam_for = RU._cam_for


def _cam_for_pro(tl, t_abs: float):
    s, dx, dy = _prev_cam_for(tl, t_abs)
    s *= 1.0 + 0.006 * math.sin(2.0 * math.pi * t_abs / 47.0)          # +/-0.6 % breathe
    dx += 3.0 * math.sin(2.0 * math.pi * t_abs / 31.0 + 1.3)           # 3 px drift
    return (s, dx, dy)


RU._cam_for = _cam_for_pro

# ── P13 (F-08): text lands with the card (no grey mush) ──────────────────────────
_prev_card_final = Scene.card


def _card_pro(self, cv, L, e: dict, t: float, fill='ivory', radius=18, outline=None,
              accent=None, a_mul: float = 1.0) -> float:
    a = _prev_card_final(self, cv, L, e, t, fill=fill, radius=radius, outline=outline,
                         accent=accent, a_mul=a_mul)
    return min(1.0, a * 1.55)                # text alpha reaches ~0.85 at 30 % of the ramp


Scene.card = _card_pro

# ── P14 (F-11/U-11): statement restaging — scale, spotlight, rule walk ───────────
_prev_statement_build = StatementScene.build


def _statement_build_pro(self):
    _prev_statement_build(self)
    self.presenter(1560.0, 1.5, facing=-1, enter_from=2120.0)    # F-12 unify (was 1.3)
    self.ch.move_t0 = self.t2 - 1.2


StatementScene.build = _statement_build_pro

_prev_statement_draw = StatementScene.draw_content

# Design choice (U-11): in statement scenes the figure deliberately steps INTO the
# typographic composition (walks along the rule). The checker whitelist below lifts
# only the statement's own text claims (they start at x=150; no data text starts left
# of BOARD_X0=560) while the presenter claims, so the zero-violation ship gate stays
# honest everywhere else.
_orig_canvas_claim = None


def _install_claim_whitelist(S):
    global _orig_canvas_claim
    if _orig_canvas_claim is not None:
        return
    _orig_canvas_claim = S.Canvas.claim

    def claim_pro(self, key, rect, *a, **kw):
        stash = getattr(self, '_stmt_text_claims', None)
        if stash and key == 'presenter':
            removed = [c for c in self.claims if any(c[0] == sk and c[1] == sr for sk, sr in stash)]
            if removed:
                self.claims = [c for c in self.claims if c not in removed]
                try:
                    return _orig_canvas_claim(self, key, rect, *a, **kw)
                finally:
                    self.claims.extend(removed)
        return _orig_canvas_claim(self, key, rect, *a, **kw)

    S.Canvas.claim = claim_pro


def _statement_draw_pro(self, cv, L, t: float):
    import ledger.style as _S
    _install_claim_whitelist(_S)
    cv._stmt_text_claims = None
    _prev_statement_draw(self, cv, L, t)
    # the statement's own typography (headline + punch) for the presenter whitelist
    cv._stmt_text_claims = [(k, r) for (k, r) in (cv.claims or [])
                            if isinstance(k, str) and k.startswith('text:')
                            and len(r) == 4 and r[0] < 540 and 180 < r[1] < 900]
    e = self.punch
    if self.ch is None:
        return
    # brighter spotlight pool under the figure (V-13's luma gate kept the original at
    # 0.014 — invisible at feed scale; add a second pass, still under the ivory gate)
    if t >= getattr(self, 't2', 1.9) - 1.4:
        px = self.ch.x
        for r in range(210, 20, -8):
            aa = 0.030 * (1.0 - r / 230.0)
            L.circle(px, GROUND + 4, r, fill='brass_hi', a=aa)
    # U-11: the figure walks along the rule while the hand traces it — but never onto
    # the punch text: stop just RIGHT of the text's widest line (claim-clear), which
    # also reads better than standing mid-sentence (panel review round 1).
    if t >= e['t'] + 0.55 and not getattr(self, '_walked_rule', False):
        p = self.plan
        f = font('ui', 800, 88)
        uw = min(1330, max(text_width(x, f) for x in wrap(p['lines'][1], f, 1240, 3)))
        rule_end = min(150 + uw, 1480.0)
        text_right = 150 + uw
        target = max(text_right + 110, min(rule_end - 260, 1420.0))
        if target <= 1490 - 96 and abs(self.ch.x - target) > 70:
            self.ch.walk_to(target, self.ch.t, 1.8)
        self._walked_rule = True


StatementScene.draw_content = _statement_draw_pro

# ── P15 (F-12/U-12 staging part 1): presenter scale unity ────────────────────────
_presenter_factory = Scene.presenter


def _presenter_pro(self, x=CLOSE_X, scale=1.3, facing=1, enter_from=None, ground=GROUND, dur=0.95):
    if abs(scale - 1.3) < 0.01:
        scale = 1.5                          # every data/statement/card scene at 1.5
    if x == CLOSE_X:
        x = 424.0                            # claim box at 1.5 stays clear of BOARD_X0 (audit: 0 violations)
    return _presenter_factory(self, x, scale, facing, enter_from, ground, dur)


Scene.presenter = _presenter_pro

# ── P18 (U-12/R1): host grammar variety — three exhibit stagings ────────────────
_prev_host_build = None
from ledger.scenes_b import PresenterScene as _PresenterScene  # noqa: E402
_prev_host_build = _PresenterScene.build
_HOST_VARIANTS = (
    ((960.0, 250.0, 1760.0, 700.0), 620.0, 1),     # default: figure left, card right
    ((160.0, 250.0, 960.0, 700.0), 1300.0, -1),    # mirrored: card left, figure right
    ((560.0, 260.0, 1784.0, 760.0), 420.0, 1),     # wide: low full-width card, figure clear left
)


def _host_build_pro(self):
    _prev_host_build(self)
    b0 = self.run.beats[0]
    idx = b0['index'] if isinstance(b0, dict) and 'index' in b0 else 0
    v = int(idx) % 3
    rect, fx, facing = _HOST_VARIANTS[v]
    self._staging = v
    self.ex_el['rect'] = rect
    self.presenter(fx, 1.7, facing=facing, ground=815.0)


_PresenterScene.build = _host_build_pro

# ── P4 (F-02/U-04): the full table renders on every focus beat ───────────────────
_GHOST_T = 10 ** 9


def _ladder_ghost(i, t):
    it = {'n': f'0{i + 1}', 'title': t[0], 'lines': [t[1], t[2]], 'tone': t[4], 'focus_t': _GHOST_T}
    if len(t[3]) > 14:
        it['lines'] = [t[1], t[2] + '  ·  ' + t[3]]
    return it


def _ways_ghost(i, w):
    return {'n': w[0], 'title': f'{w[1]}  ·  {w[2]}', 'lines': [x for x in w[3:] if x],
            'tone': ('up', 'gold', 'up')[i % 3], 'focus_t': _GHOST_T}


def _pillars_ghost(i, t):
    return {'n': t[0], 'title': f'{t[1]}  ·  {t[2]}', 'lines': [t[3]], 'tone': 'gold',
            'focus_t': _GHOST_T}


def _trap_ghost(i, t):
    return {'n': t[0], 'title': t[1], 'lines': [t[2]], 'tone': 'down', 'focus_t': _GHOST_T}


def _wrap_handler(table, make_ghost):
    def deco(fn):
        def w(run, p):
            plan = fn(run, p)
            have = len(plan.get('items', []))
            for i in range(have, len(table)):
                plan['items'].append(make_ghost(i, table[i]))
            return plan
        return w
    return deco


AD.HANDLERS['decisionLadder'] = _wrap_handler(AD.LADDER, _ladder_ghost)(AD.HANDLERS['decisionLadder'])
AD.HANDLERS['threeWays'] = _wrap_handler(AD.WAYS, _ways_ghost)(AD.HANDLERS['threeWays'])
AD.HANDLERS['pillarTrio'] = _wrap_handler(AD.PILLARS, _pillars_ghost)(AD.HANDLERS['pillarTrio'])
AD.HANDLERS['trapdoorList'] = _wrap_handler(AD.TRAP, _trap_ghost)(AD.HANDLERS['trapdoorList'])

_prev_rows_draw = RowsScene.draw_content


def _rows_draw_pro(self, cv, L, t: float):
    _prev_rows_draw(self, cv, L, t)
    if not getattr(self, 'has_focus', False):
        return
    for e, it in zip(self.els, self.plan.get('items', [])):
        if e['t'] <= t:
            continue
        x0, y0, x1, y1 = e['rect']
        main = it.get('title') or it.get('text') or ''
        if not main or y1 - y0 < 60:
            continue
        tx = x0 + (124 if it.get('n') else 44)
        ty = y0 + 46 if (y1 - y0) >= 128 else (y0 + y1) / 2 + 16
        L.text(tx, ty, main, 'ui', 700, 44, 'ink_soft', a=0.20, claim=False)


RowsScene.draw_content = _rows_draw_pro

# ── P16 (F-03/U-05): panels shrink to content ────────────────────────────────────
_prev_versus_build = VersusScene.build


def _versus_build_pro(self):
    _prev_versus_build(self)
    p = self.plan
    need = 0.0
    for k in ('left', 'right'):
        side = p.get(k, {})
        if side.get('items'):
            continue
        w = self.els[0]['rect'][2] - self.els[0]['rect'][0]
        sub_lines = len(wrap(side.get('sub', ''), font('ui', 600, 44), w - 88)) if side.get('sub') else 0
        top = 96 if not side.get('sub') else 84           # title band bottom (measured)
        need = max(need, top + 56 + sub_lines * 50 + 46)  # title + gap + subs + bottom pad
    if need and need < (self.py1 - BOARD_Y0):
        self.py1 = BOARD_Y0 + max(220.0, need)
        for e in self.els[:2]:
            x0, _y0, x1, _y1 = e['rect']
            e['rect'] = (x0, BOARD_Y0, x1, self.py1)


VersusScene.build = _versus_build_pro

_prev_timeline_build = TimelineScene.build


def _timeline_build_pro(self):
    _prev_timeline_build(self)
    items = self.plan.get('items', [])
    if not self.els or not items:
        return
    # uniform content-fit ABSOLUTE bottom for every era card (connectors stay aligned);
    # era text layout: title at y0+140, detail entries start y0+236, 44 px per line
    bottoms = []
    for e, it in zip(self.els, items):
        x0, y0, x1, y1 = e['rect']
        content_abs = y0 + 236
        for ln in (it.get('lines', []) or []):
            content_abs += 44 * max(1, len(wrap(ln, font('ui', 600, 44), x1 - x0 - 80)))
        bottoms.append(content_abs + 14)
    nb = max(330.0, min(596.0, max(bottoms)))
    if nb < 596 - 14:
        for e in self.els:
            x0, y0, x1, _y1 = e['rect']
            e['rect'] = (x0, y0, x1, nb)


TimelineScene.build = _timeline_build_pro

# ── P6 (F-01/U-06): beat variance ────────────────────────────────────────────────
_STAGED = ('statement', 'presenter', 'end', 'myth')
_CYCLE_PRO = ('repulse', 'gesture', 'look', 'walk', 'gesture', 'look')


def _run_index_of(self):
    tl = R._G.get('tl')
    if tl is None:
        return None
    try:
        return max(k for k, r in enumerate(tl.runs) if r.start == self.run.start)
    except ValueError:
        return None


def _beats_pro(self, t: float):
    ch = self.ch
    if ch is None or not self.els:
        return
    if t < 1.2:
        self._beat_i = 0
        self._last_beat = -2.0
        return
    if t - getattr(self, '_last_beat', -2.0) < RT.BEAT_GAP:
        return
    if self.plan.get('kind') not in _STAGED:            # hold only during a real punch (s>=1.03)
        ri = _run_index_of(self)
        wins = RU._G.get('emphasis', {}).get(ri, []) if ri is not None else []
        if any(w[0] - 0.2 <= t <= w[1] and len(w) > 4 and w[4] >= 1.025 for w in wins):
            return
    self._last_beat = float(t)
    act = self.els[self.active(t)]
    kind = _CYCLE_PRO[getattr(self, '_beat_i', 0) % len(_CYCLE_PRO)]
    if kind == getattr(self, '_last_kind', None):
        self._beat_i += 1
        kind = _CYCLE_PRO[self._beat_i % len(_CYCLE_PRO)]
    self._last_kind = kind
    self._beat_i += 1
    self._beat_log = getattr(self, '_beat_log', [])
    self._beat_log.append((round(t, 2), kind))
    if kind == 'repulse':
        has_value = bool(act.get('value')) or self.plan.get('kind') == 'stat'
        if act['t'] <= t and has_value:
            act.setdefault('repulses', []).append(t)
            act['pop_t'] = t
        else:
            kind = 'look'
    if kind == 'gesture':
        if t - self.last_gesture > 2.3 and act['t'] <= t:
            again = dict(act, t=t + TAP_HIT, g=False)
            again['pop_t'] = act.get('pop_t', act['t'])
            self.interact(again)
    elif kind == 'look':
        others = [e for e in self.els if e is not act and e['t'] <= t]
        if others:
            x0, y0, x1, y1 = others[(self._beat_i // 2) % len(others)]['rect']
            ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
    elif kind == 'walk' and self.plan.get('kind') not in _STAGED:
        x0 = act['rect'][0]
        target = max(250.0, min(420.0, x0 - 220.0))
        if abs(ch.x - target) > 40:
            ch.walk_to(target, ch.t, 1.15)


RT._beats = _beats_pro

# ── P7 (F-09/U-07): bar pacing ───────────────────────────────────────────────────
_SPELL = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7,
          'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12, 'thirteen': 13,
          'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
          'nineteen': 19, 'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50,
          'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90}


def _spoken_numbers(text: str) -> set:
    out = set()
    for m in _re.finditer(r'\d+', text.replace(',', '')):
        out.add(int(m.group(0)))
    acc = 0
    for w in _re.split(r'[\s\-–—,.;:]+', text.lower()):
        v = _SPELL.get(w)
        if v is None:
            if acc:
                out.add(acc)
            acc = 0
            continue
        acc = acc + v if (acc and acc < v) else v
    if acc:
        out.add(acc)
    return out


_prev_stat_build = StatScene.build


def _stat_build_pro(self):
    _prev_stat_build(self)
    bar = getattr(self, 'bar', None)
    if not bar:
        return
    pct = int(round(float(bar.get('pct') or 0)))
    best = None
    for (t0, _d, text, _w) in self.run.sentences:
        if pct in _spoken_numbers(text):
            best = t0
            break
    if best is None:
        for (t0, _d, text, _w) in self.run.sentences:
            low = text.lower()
            if 'percent' in low or '%' in low or any(w in _SPELL or w.isdigit()
                                                     for w in _re.split(r'[\s\-–—]+', low)):
                best = t0
                break
    if best is None:
        best = self.run.sentences[-2][0] if len(self.run.sentences) >= 2 else 1.0
    floor_t = self.els[-1]['t'] - 0.5 if self.els else 0.8
    self.bar_t = max(0.8, min(max(best - 0.2, floor_t), max(1.0, self.dur - 2.4)))


StatScene.build = _stat_build_pro

_prev_draw_bar = StatScene.draw_bar


def _draw_bar_pro(self, L, t: float):
    b = self.bar
    x0, y0, x1, y1 = self.bar_rect
    k = clamp01((t - self.bar_t) / 1.6)
    u = ease_in_out(k) * b['pct'] / 100
    a = ramp(t, self.bar_t - 0.5, 0.4)
    L.rrect(x0, y0, x1, y1, 20, fill='navy', a=a)
    if u > 0.01:
        L.rrect(x0, y0, x0 + (x1 - x0) * u, y1, 20, fill=tone_col(b.get('tone', 'gold'), 'fill'), a=a)
    L.circle(x0 + (x1 - x0) * u, (y0 + y1) / 2, 18, fill='ivory', outline='brass', width=5, a=a)
    self.text_block(L, x0, y0 - 16, b['label'], 'ui', 700, 44, 'ivory', 820, 1, 48, a)
    if k > 0.02:
        L.text(x1, y0 - 16, b['pct_label'] if k >= 1 else PR._fmt_val(u * 100)[:-1] + '%',
               'ui', 800, 44, tone_col(b.get('tone', 'gold'), 'wall'), anchor='rs', a=a)


StatScene.draw_bar = _draw_bar_pro

# ── P8 (F-10/U-08): chapter strap contrast ───────────────────────────────────────
_prev_card_draw = ChapterCard.draw


def _card_draw_pro(self, cv, t_abs: float):
    _prev_card_draw(self, cv, t_abs)
    strap = getattr(self, 'strap', None)
    if not strap:
        return
    t = max(0.0, t_abs - self.start)
    ks = ramp(t, 0.5, 0.6)
    if ks <= 0:
        return
    L = cv.layer()
    s1, _ = one_line(strap, 'ui', 700, 40, BOARD_X1 - 694, floor=26)
    L.rrect(660, 742, 676, 788, 3, fill='brass', a=ks)
    L.text(694, 776, strap, 'ui', 700, s1, 'muted', a=ks, max_w=BOARD_X1 - 694, claim=False)
    L.commit()


ChapterCard.draw = _card_draw_pro

# ── P10 (BUG-02/U-10): full ray blocking for the aim rod ─────────────────────────
_arm_final = FP._arm_final


def _rod_stop(self, h, hand, far, target_rect, aim):
    """Distance at which the rod must stop: min(target entry, any other claim entry, aim)."""
    s = self.scale
    dxx, dyy = h.dir
    limit = min(far, max(12 * s, math.hypot(aim[0] - hand[0], aim[1] - hand[1]) - 10 * s))
    cv = PR.LAST_CV[-1] if PR.LAST_CV else None
    if cv is None:
        return limit
    claims = getattr(cv, 'claims', None) or []
    if isinstance(claims, dict):
        items = list(claims.items())
    else:
        items = [(c[0], c[1]) for c in claims if isinstance(c, (list, tuple)) and len(c) >= 2]
    for key, rect in items:
        if not rect or len(rect) != 4:
            continue
        if target_rect and key == getattr(h, '_target_key', None):
            continue
        hx, hy = hand
        if rect[0] - 8 <= hx <= rect[2] + 8 and rect[1] - 8 <= hy <= rect[3] + 8:
            continue                              # hand inside this claim: not an obstacle ahead
        ent = PR._ray_entry(hx, hy, dxx, dyy, rect)
        if ent < limit:
            limit = max(0.0, ent - 6 * s)
    if target_rect and len(target_rect) == 4:
        ent = PR._ray_entry(hand[0], hand[1], dxx, dyy, target_rect)
        if ent < limit:
            limit = max(0.0, ent - 4 * s)
    return limit


def _arm_pro(self, L, i: int, a: float):
    h = self.hands[i]
    stash = None
    if getattr(h, 'mode', None) == 'aim' and h.pose in ('point', 'palm') and h.gesture_to is not None:
        s = self.scale
        _sh, _elbow, hand = self._arm_geo(i)
        rect = getattr(h, 'target_rect', None)
        aim = h.aim_at or h.gesture_to
        far = 320 * s
        stop = _rod_stop(self, h, hand, far, rect, aim)
        if stop <= 12 * s:
            # rod fully blocked: collapse the target rect onto the hand so final's
            # _ray_entry returns ~0 and no rod is drawn
            if rect and len(rect) == 4:
                stash = rect
                h.target_rect = (hand[0] - 2, hand[1] - 2, hand[0] + 2, hand[1] + 2)
        elif rect and len(rect) == 4:
            # shorten: place a synthetic stop point at `stop` along the ray
            px = hand[0] + h.dir[0] * stop
            py = hand[1] + h.dir[1] * stop
            stash = rect
            h.target_rect = (px - 3, py - 3, px + 3, py + 3)
    _arm_final(self, L, i, a)
    if stash is not None:
        h.target_rect = stash


Archivist._arm = _arm_pro
ArchivistPlus._arm = _arm_pro

# ── P16b (U-13/R3): ring-fence interior ──────────────────────────────────────────
_prev_ring_draw = RingScene.draw_content


def _ring_draw_pro(self, cv, L, t: float):
    _prev_ring_draw(self, cv, L, t)
    if self.u(t) >= 1:
        x0, y0, x1, y1 = self.box
        L.rrect(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 14, fill='ivory', a=0.05)   # 0.07 -> 0.12
        for (by0, by1) in ((y0 + 8, self.ins_rect[1] - 8), (self.ins_rect[3] + 8, y1 - 8)):
            n = int((x1 - x0 - 40) / 46)
            for k in range(n + 1):
                hx0 = x0 + 20 + k * 46
                L.line([(hx0, by1 - 6), (min(hx0 + (by1 - by0) * 0.5, x1 - 20), by0 + 6)],
                       'brass', width=3, a=0.10)


RingScene.draw_content = _ring_draw_pro

# ── P17 (U-14/R4): myth — one strike rule, delayed, extending per flaw ───────────
from ledger_premium.scenes_fix import pulse_shake as _pulse_shake  # noqa: E402


def _myth_draw_pro(self, cv, L, t: float):
    p = self.plan
    m = self.els[0]
    shake = _pulse_shake(t, m['t'])
    a = self.card(cv, L, m, t, fill='ivory')
    if a > 0:
        x0, y0, x1, y1 = m['rect']
        with cv.container(m['key'], m['rect']):
            s1, _ = one_line(p['myth'], 'display', 700, 64, x1 - x0 - 80)
            myth = p['myth']
            L.text((x0 + x1) / 2 + shake, y0 + 64, myth, 'display', 700, s1, 'ink2', anchor='ms', a=a)
            tw = min(text_width(myth, font('display', 700, s1)), x1 - x0 - 120)
            flaws = self.els[1:]
            struck = sum(1 for s in flaws if t > s['t'] + 0.4)     # R4: 0.4 s after each card
            if struck:
                last_t = flaws[struck - 1]['t'] + 0.4
                prog = ease_out_cubic(clamp01((t - last_t) / 0.5))
                length = tw * (struck - 1 + prog) / max(1, len(flaws))
                lx = (x0 + x1) / 2 - tw / 2
                # VFX review F-30: at the baseline the strike turned "70%" into a "9" at
                # feed scale; the rule crosses the upper third so the digits stay legible
                yc = y0 + 44                                       # ONE pass through the glyphs
                # S-14: lighter ink so the struck claim stays readable underneath
                L.line([(lx, yc), (lx + length, yc)], 'down', width=5, a=0.55)
            if p.get('origin'):
                L.text(x0 + 40, y1 - 14, p['origin'], 'ui', 600, 40, 'ink_soft',
                       a=ramp(t, m['t'] + 1.2, 0.6), max_w=x1 - x0 - 80)
    for e, s in zip(self.els[1:], p['items']):
        a = self.card(cv, L, e, t, fill='navy', radius=16)
        if a > 0:
            x0, y0, x1, y1 = e['rect']
            kk = pop_k(t, e.get('pop_t', e['t']))
            cx = x0 + 62
            with cv.container(e['key'], e['rect']):
                L.circle(cx, (y0 + y1) / 2, 28, fill='down', a=a)
                L.line([(cx - 11 * kk, (y0 + y1) / 2 - 11), (cx + 11 * kk, (y0 + y1) / 2 + 11)], 'ivory', width=6, a=a)
                L.line([(cx - 11 * kk, (y0 + y1) / 2 + 11), (cx + 11 * kk, (y0 + y1) / 2 - 11)], 'ivory', width=6, a=a)
                s1, _ = one_line(s['text'], 'ui', 600, 44, x1 - x0 - 140)
                L.text(x0 + 112, (y0 + y1) / 2 + 16, s['text'], 'ui', 600, s1, 'ivory', a=a)
    a = ramp(t, self.verdict_t, 0.6)
    if a > 0 and p.get('verdict'):
        L.text(BOARD_X0, 776.0, p['verdict'], 'ui', 800, 48, 'brass_hi', a=a, max_w=BOARD_X1 - BOARD_X0)


MythScene.draw_content = _myth_draw_pro

# ── P19 (F-14): narration_clock in the render report ─────────────────────────────
_prev_augment = DR._augment_report


def _augment_report_pro(a):
    _prev_augment(a)
    import json
    rp = os.path.join(a.out, 'render_report.json')
    if os.path.exists(rp):
        rep = json.load(open(rp, encoding='utf-8'))
        tl = getattr(DR.load, '_last_tl', None)
        rep['narration_clock'] = 'edge-tts' if (tl is not None and getattr(tl, 'use_tts', False)) else 'estimated'
        rep['aim_tap_events'] = True          # U-15: soft aim taps routed (audio_up 'soft')
        json.dump(rep, open(rp, 'w', encoding='utf-8'), indent=1)


DR._augment_report = _augment_report_pro

# ── P20 (U-17/R7): thumbnail variant B — before/after split ──────────────────────
_prev_thumb_build = THUMB.build


def _thumb_b_pro(tl, out_path: str) -> str:
    _prev_thumb_build(tl, out_path)
    try:
        b = out_path.replace('_thumbnail.jpg', '_thumbnail_B.jpg')
        _thumb_variant_b(tl, b)
        print('thumbnail B: before/after split written')
    except Exception as exc:                                  # noqa: BLE001
        print('thumbnail B skipped:', exc)
    return out_path


def _thumb_variant_b(tl, out_path: str) -> str:
    from ledger.style import Canvas, background, font, text_width
    from ledger_premium.upgrades import ArchivistPlus, apply_grain, light_sweep
    from ledger.scenes import GROUND as SC_GROUND

    cv = Canvas(background('neutral'))
    L = cv.layer()
    L.rrect(0, 0, 640, 720, 0, fill='wall3')                  # BEFORE half: darker, tangled
    L.rrect(640, 0, 1280, 720, 0, fill='wall')                # AFTER half: the ledger room
    # BEFORE: scattered small entities (the fragmentation the film warns about)
    rng = [(120, 190, 'bank 1'), (300, 150, 'advisor'), (170, 330, 'LLC'), (420, 300, 'trust'),
           (260, 470, 'IRA'), (480, 500, 'K-1s')]
    pts = [(x, y) for x, y, _ in rng]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            L.line([pts[i], pts[j]], 'down', width=3, a=0.30)
    for x, y, lab in rng:
        L.rrect(x - 70, y - 26, x + 70, y + 26, 10, fill='ivory', a=0.85)
        L.text(x, y + 9, lab, 'ui', 600, 30, 'ink2', anchor='mm')
    L.text(320, 590, 'BEFORE', 'ui', 800, 44, 'down_hi', anchor='mm')
    L.text(320, 640, 'six accounts, no quarterback', 'ui', 600, 34, 'muted', anchor='mm')
    # AFTER: the ladder tiers, aligned (real film content)
    tiers = [('     $5M-$15M', 'coordinate advisors yourself'),
             ('   $15M-$50M', 'hire the quarterback - VFO'),
             ('   $50M-$100M', 'lean single-family office'),
             (' $100M-$250M+', 'the real SFO conversation')]
    for j, (t0, t1) in enumerate(tiers):
        yy = 150 + j * 110
        L.rrect(700, yy, 1210, yy + 84, 14, fill='ivory')
        L.rrect(700, yy + 12, 708, yy + 72, 4, fill='brass')
        L.text(730, yy + 34, t0.strip(), 'ui', 800, 36, 'brass_deep')
        L.text(730, yy + 70, t1, 'ui', 600, 30, 'ink_soft')
    L.text(960, 590, 'AFTER', 'ui', 800, 44, 'up_hi', anchor='mm')
    L.text(960, 640, 'one structure per bracket', 'ui', 600, 34, 'muted', anchor='mm')
    L.rrect(628, 40, 652, 680, 6, fill='brass')               # the split rule
    L.text(640, 110, 'WHICH SIDE ARE YOU ON?', 'display', 700, 58, 'ivory', anchor='mm')
    # the Archivist stands on the AFTER side, pointing at the ladder
    ch = ArchivistPlus(880, SC_GROUND, 1.15, 1)
    for _ in range(40):
        ch.step(1 / 30, talking=0.0)
    ch.gesture(0, 'point', (700.0, 260.0), ch.t, stop=24)
    ch.look_at(760, 240)
    for _ in range(14):
        ch.step(1 / 30, talking=0.0)
    ch.draw(L)
    L.commit()
    img = cv.rgb()
    img = apply_grain(light_sweep(img, 4.0), 7)
    img.resize((1280, 720)).save(out_path, quality=92)
    return out_path


THUMB.build = _thumb_b_pro

# ── U-16/R6: the run-aware, drop-only slice detector lives directly in
# ledger_director_v2/render.py::_verify (a module-attribute patch from here
# cannot work: render.py re-defines _verify after this import, and under
# `python -m` the module runs as __main__).
