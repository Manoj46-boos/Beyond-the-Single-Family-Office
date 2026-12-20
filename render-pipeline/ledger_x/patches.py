"""ledger_x.patches — X1..X10. Import AFTER ledger_pro."""
from __future__ import annotations

import math

from ledger.style import clamp01, ease_in_out, ease_out_back, ease_out_cubic, font, text_width, wrap
from ledger.character import Archivist
from ledger.scenes import Scene, FPS, GROUND, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1, CLOSE_X, tone_col
from ledger.scenes_a import BarsScene, StatScene, RowsScene, TimelineScene, one_line
from ledger.scenes_b import StatementScene, PresenterScene
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU
from ledger import render as R
import ledger_upgrade.production as PR
import ledger_upgrade.retention as RT
import ledger_director_v2.patches as V2P
import ledger_upgrade.thumbnail as THUMB

DATA_KINDS = V2P.DATA_KINDS

# ── X1: bar numbers ride the bar's easing (audit bug: "7.9%" on a full 18% bar) ─
_prev_bars_draw = BarsScene.draw_content


def _bars_draw_x(self, cv, L, t: float):
    p = self.plan
    self.header(cv, L, t, p.get('title'), p.get('kicker'))
    L.rrect(BOARD_X0, self.base_y, BOARD_X1, self.base_y + 4, 2, fill='ink_faint', a=0.6)
    act = self.active(t)
    for i, (e, b) in enumerate(zip(self.els[:len(p['bars'])], p['bars'])):
        x0, y0, x1, y1 = e['rect']
        h = self.bar_h(i, t)
        a = (0.2 + 0.8 * clamp01((t - e['t'] + 0.2) / 0.4)) if t >= e['t'] - 0.2 else 0.0
        dim = 0.75 if (act != i and t > e['t'] + 3) else 1.0
        u = clamp01((t - e.get('pop_t', e['t'])) / 0.9)
        # U-7 (review): script-STATED facts snap to their true value from the first visible
        # frame — a paused/scrubbed frame must never show a false number. Count-ups stay
        # for computed/tier values only. The bar still grows on its own easing.
        _FACT_BAR_KINDS = ('barsCompare', 'directShift', 'personnelBar', 'adoptionJump')
        if getattr(self.run, 'kind', '') in _FACT_BAR_KINDS:
            vlab = float(p['bars'][i]['value'])
        else:
            vlab = max(0.0, p['bars'][i]['value'] * ease_out_back(u, 0.9))   # SAME easing as the bar
        unit = '%' if b.get('fmt') == '{}%' else (b.get('unit') or '')
        lab = PR._fmt_val(vlab)[:-1] + unit if unit else PR._fmt_val(vlab)
        if a > 0 and h > 0:
            top = self.base_y - h
            cv.claim(e['key'], (x0, top, x1, self.base_y))
            L.rrect(x0, top, x1, self.base_y, 12, fill=tone_col(b.get('tone'), 'fill'), a=a)
            with cv.container(e['key'], (x0, top, x1, self.base_y)):
                if h >= 80:
                    vs = 60
                    while vs > 40 and text_width(lab, font('ui', 800, vs)) > x1 - x0 - 20:
                        vs -= 2
                    # U-7/R-B03 (round 2): ivory on the light 'muted' fill was ~1.1:1 —
                    # muted bars take dark ink; saturated fills keep ivory.
                    _lab_col = 'ink2' if b.get('tone') == 'muted' else 'ivory'
                    L.text((x0 + x1) / 2, top + 46, lab, 'ui', 800, vs, _lab_col, anchor='ms', a=a * dim)
            if h < 80:
                L.text((x0 + x1) / 2 + 130, top - 24, lab, 'ui', 800, 44,
                       tone_col(b.get('tone'), 'wall'), anchor='ms', a=a * dim)
            self.ripple(L, e, t)
        la = (0.2 + 0.8 * clamp01((t - e['t'] + 0.2) / 0.4)) if t >= e['t'] - 0.2 else 0.0
        if la > 0:
            ty = 678.0
            for ln in wrap(b['label'], font('ui', 600, 40), 250, 2):
                L.text((x0 + x1) / 2, ty, ln, 'ui', 600, 40, 'ivory' if dim > 0.9 else 'muted',
                       anchor='ms', a=la * dim)
                ty += 40
            if b.get('tag'):
                L.text((x0 + x1) / 2, 768.0, b['tag'], 'ui', 600, 40, 'brass_hi', anchor='ms',
                       a=la * dim, max_w=300)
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
    if p.get('footnote') and not self.stat:
        self.text_block(L, BOARD_X1, 268.0, p['footnote'], 'ui', 600, 40, 'muted', 480, 2, 44,
                        (0.2 + 0.8 * clamp01((t - self.els[0]['t'] + 0.2) / 0.5)) if t >= self.els[0]['t'] else 0.0,
                        anchor='rs')


BarsScene.draw_content = _bars_draw_x

# ── X2: stated-fact card numbers snap — no "0%" placeholder frame ───────────────
_prev_stat_draw_pro = StatScene.draw_content
_prev_count_text_pro = Scene.count_text


def _count_text_x(self, s: str, u: float) -> str:
    if (getattr(self, '_snap_counts', False) or getattr(self, '_snap_cards', False)) and 0.0 <= u < 1.0:
        return s
    return _prev_count_text_pro(self, s, u)


Scene.count_text = _count_text_x


def _stat_draw_x(self, cv, L, t: float):
    # stat CARDS always state script facts: snap them (the hero branch snaps via pro)
    self._snap_cards = bool(self.cards)
    _prev_stat_draw_pro(self, cv, L, t)
    self._snap_cards = False


StatScene.draw_content = _stat_draw_x

# ── X3: UP NEXT chip lives in the stage column, wraps, never hits kickers ───────
_prev_scene_draw = Scene.draw


def _scene_draw_x(self, cv, t_abs: float):
    _prev_scene_draw(self, cv, t_abs)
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
    u = clamp01((t_abs - mid) / 0.4) * clamp01((mid + 3.2 - t_abs) / 0.4)
    L = cv.layer()
    label = 'UP NEXT  ·  ' + nxt['title'].upper()
    words = label.split()
    fsize, lines = 40, None
    for s in (40, 36, 32):
        f = font('ui', 800, s)
        if text_width(label, f) <= 424:
            fsize, lines = s, [label]
            break
        ls = wrap(label, f, 424, 2)
        if len(ls) == 2 and max(text_width(x, f) for x in ls) <= 424:
            fsize, lines = s, ls
            break
    if lines is None:
        lines = wrap(label, font('ui', 800, 32), 424, 2)
        fsize = 32
    hh = 46 if len(lines) == 1 else 46 + 34
    L.rrect(96, 46, 560, 46 + hh, 10, fill='navy', outline='brass', width=3, a=0.9 * u)
    yy = 46 + hh / 2 + (0 if len(lines) == 1 else -17)
    for ln in lines[:2]:
        L.text(118, yy + fsize * 0.34, ln, 'ui', 800, fsize, 'brass_hi', a=u, claim=False)
        yy += 34
    L.commit()


Scene.draw = _scene_draw_x

# ── X4: reveal-gap clamp on the sentence-anchored reveal scheduler ──────────────
_MAX_GAP = 3.4
_prev_times = Scene.times


def _times_x(self, n: int, lead: float = 1.3, tail: float = 1.8, min_gap: float = 1.7):
    out = list(_prev_times(self, n, lead, tail, min_gap))
    for i in range(1, len(out)):
        if out[i] - out[i - 1] > _MAX_GAP:
            out[i] = min(out[i], out[i - 1] + _MAX_GAP)
    return out


Scene.times = _times_x

# ── X5: first element of a data board lands <= 1.4 s ────────────────────────────
_prev_scene_init = Scene.__init__


def _scene_init_x(self, run, plan, label):
    _prev_scene_init(self, run, plan, label)
    if plan.get('kind') in DATA_KINDS and self.els and self.els[0]['t'] > 1.4:
        self.els[0]['t'] = 1.4


Scene.__init__ = _scene_init_x

# ── X6: ghosts only 1.2 s before their element (no wireframe boards) ────────────
_prev_ghosts = V2P._ghosts_v2


def _ghosts_x(self, cv, L, t: float):
    if self.plan.get('kind') == 'network':
        for e in self.els[1:]:
            if e['t'] <= t or e['t'] - t > 1.2:
                continue
            x0, y0, x1, y1 = e['rect']
            a = 0.34 + 0.05 * math.sin(t * 2.0 + x0)
            for j in range(14):
                a0 = j * (360 / 14)
                L.arc(x0, y0, x1, y1, a0, a0 + 8, 'brass', width=3, a=a)
        return
    if self.plan.get('kind') not in V2P.DP._GHOST_KINDS:
        return
    card_only = self.plan.get('kind') in V2P.DP._GHOST_CARD_KINDS
    for e in self.els:
        if e['t'] <= t or e['t'] - t > 1.2:
            continue
        if card_only and not e['key'].startswith('card'):
            continue
        x0, y0, x1, y1 = e['rect']
        if x1 - x0 < 60 or y1 - y0 < 40:
            continue
        a = 0.34 + 0.05 * math.sin(t * 2.0 + x0)
        seg = 16.0
        x = x0 + 10
        while x < x1 - 10:
            L.line([(x, y0 + 4), (min(x + seg, x1 - 10), y0 + 4)], 'brass', width=3, a=a)
            L.line([(x, y1 - 4), (min(x + seg, x1 - 10), y1 - 4)], 'brass', width=3, a=a)
            x += seg + 12
        y = y0 + 10
        while y < y1 - 10:
            L.line([(x0 + 4, y), (x0 + 4, min(y + seg, y1 - 10))], 'brass', width=3, a=a)
            L.line([(x1 - 4, y), (x1 - 4, min(y + seg, y1 - 10))], 'brass', width=3, a=a)
            y += seg + 12


V2P._ghosts_v2 = _ghosts_x

# ── X7: walk-stop settle — weight lands with the step ───────────────────────────
_prev_plus_step = ArchivistPlus.step


def _plus_step_x(self, dt: float, talking: float = 0.0):
    was_walking = self.move_t0 >= 0 or abs(self.speed) > 6
    _prev_plus_step(self, dt, talking=talking)
    if was_walking and self.move_t0 < 0 and abs(self.speed) <= 6 and getattr(self, '_settled', 0) < self.t - 0.4:
        self._settled = self.t
        self.sqy.target = 0.955          # weight drop, springs give the overshoot
        self.sqx.target = 1.02
        self.bob.target = 4.0 * self.scale


ArchivistPlus.step = _plus_step_x

# ── X8: the oxblood ledger folder in the back hand during strong reactions ──────
_prev_draw = Archivist.draw


def _draw_x(self, L, a: float = 1.0, claim_key: str | None = None):
    kind, t0 = self.reaction
    show = kind in ('slam', 'recoil') and self.t - t0 < 1.4
    if show and a > 0.01:
        s, f = self.scale, self.facing
        h1 = self.hands[1]
        bx, by = h1.sx.x, h1.sy.x
        L.rrect(bx - 26 * s, by - 34 * s, bx + 26 * s, by + 34 * s, 5, fill='oxblood2', a=a)
        L.rrect(bx - 22 * s, by - 30 * s, bx + 22 * s, by + 30 * s, 4, fill='oxblood', a=a)
        L.line([(bx - 14 * s, by + 18 * s), (bx + 14 * s, by + 18 * s)], 'brass_hi', width=2.6 * s, a=a)
        L.circle(bx + 10 * s, by + 10 * s, 4 * s, fill='brass_hi', a=a)
    _prev_draw(self, L, a, claim_key)


Archivist.draw = _draw_x
ArchivistPlus.draw = _draw_x

# ── X9: camera punch 1.03 -> 1.06 (same safe-area clamps as _cam_v7) ────────────
_prev_cam = RU._cam_for


def _cam_x(tl, t_abs: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    t = t_abs - tl.runs[i].start
    best = None
    for (t0, t1, cx, cy, s) in RU._G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.4)
            v = clamp01((t1 - t) / 0.55)
            k = ease_in_out(min(u, v))
            best = (min(1.06, s), cx, cy)
            break
    if best is None:
        s = 1.0 + 0.006 * math.sin(t_abs * 2 * math.pi / 21.0)
        return (s, 0.0, max(0.001, 456.0 * s - 466.0))
    s, cx, _cy = best
    dx_hi = 888.0 - 824.0 * s
    dx_lo = -884.0 + 829.0 * s
    dx = 960.0 - cx * s
    dx = max(min(dx_lo, dx_hi), min(dx, dx_hi))
    dy = max(0.001, 456.0 * s - 466.0)
    s2 = s * (1.0 + 0.006 * math.sin(2.0 * math.pi * t_abs / 47.0))
    dx += 3.0 * math.sin(2.0 * math.pi * t_abs / 31.0 + 1.3)
    return (s2, dx, dy)


RU._cam_for = _cam_x

# ── X10: thumbnail B — title clear of the split rule, figure clear of the tiers ─
_prev_thumb_build = THUMB.build


def _thumb_b_x(tl, out_path: str) -> str:
    _prev_thumb_build(tl, out_path)
    try:
        b = out_path.replace('_thumbnail.jpg', '_thumbnail_B.jpg')
        _variant_b_x(tl, b)
        print('thumbnail B: fixed before/after split written')
    except Exception as exc:                                  # noqa: BLE001
        print('thumbnail B skipped:', exc)
    return out_path


def _variant_b_x(tl, out_path: str) -> str:
    from ledger.style import Canvas, background, text_width as _tw
    from ledger_premium.upgrades import ArchivistPlus, apply_grain, light_sweep
    from ledger.scenes import GROUND as SC_GROUND

    cv = Canvas(background('neutral'))
    L = cv.layer()
    L.rrect(0, 0, 640, 720, 0, fill='wall3')
    L.rrect(640, 0, 1280, 720, 0, fill='wall')
    rng = [(120, 210, 'bank 1'), (300, 170, 'advisor'), (170, 350, 'LLC'), (420, 320, 'trust'),
           (260, 490, 'IRA'), (480, 520, 'K-1s')]
    pts = [(x, y) for x, y, _ in rng]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            L.line([pts[i], pts[j]], 'down', width=3, a=0.30)
    for x, y, lab in rng:
        L.rrect(x - 70, y - 26, x + 70, y + 26, 10, fill='ivory', a=0.85)
        L.text(x, y + 9, lab, 'ui', 600, 30, 'ink2', anchor='mm')
    L.text(320, 600, 'BEFORE', 'ui', 800, 44, 'down_hi', anchor='mm')
    L.text(320, 648, 'six accounts, no quarterback', 'ui', 600, 34, 'muted', anchor='mm')
    tiers = [('$5M-$15M', 'coordinate advisors yourself'),
             ('$15M-$50M', 'hire the quarterback - VFO'),
             ('$50M-$100M', 'lean single-family office'),
             ('$100M-$250M+', 'the real SFO conversation')]
    for j, (t0, t1) in enumerate(tiers):
        yy = 150 + j * 108
        L.rrect(770, yy, 1220, yy + 82, 14, fill='ivory')
        L.rrect(770, yy + 12, 778, yy + 70, 4, fill='brass')
        L.text(800, yy + 32, t0, 'ui', 800, 34, 'brass_deep')
        L.text(800, yy + 66, t1, 'ui', 600, 28, 'ink_soft')
    L.text(990, 600, 'AFTER', 'ui', 800, 44, 'up_hi', anchor='mm')
    L.text(990, 648, 'one structure per bracket', 'ui', 600, 34, 'muted', anchor='mm')
    L.rrect(628, 120, 652, 700, 6, fill='brass')            # rule starts BELOW the title
    L.text(640, 62, 'WHICH SIDE ARE YOU ON?', 'display', 700, 52, 'ivory', anchor='mm')
    ch = ArchivistPlus(600, SC_GROUND, 1.15, 1)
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


THUMB.build = _thumb_b_x
