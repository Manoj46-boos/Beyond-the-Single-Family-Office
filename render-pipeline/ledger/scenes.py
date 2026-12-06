"""Scene framework for "The Private Ledger" films.

Every scene uses the same three regions, so nothing can ever sit under the captions or be
covered by the presenter:
  STAGE    x  96..548  — the presenter stands here (feet on y 812)
  BOARD    x 560..1784, y 236..780 — the data; title above it (baseline y 178)
  CAPTIONS y 840..1012 — reserved; the source line sits just above at y 826

The presenter is part of the explanation, not decoration.  Every element has a reveal time;
TAP_HIT seconds before it the hand starts moving and lands on the element on that exact frame
when the arm is long enough, otherwise it points at it from the edge of the stage.  Scenes log
their contact events so the soundtrack can add a tap on the same frame.

Logic (who gestures at what, when) runs once per simulated frame in `tick()`; drawing runs once
per rendered frame in `draw()`.  A smoke test can therefore ask for any moment of a scene
without changing what the presenter does.
"""
from __future__ import annotations

import math
import re

from .character import TAP_HIT, Archivist
from .style import (LABEL_FLOOR, SOURCE_Y, background, clamp01, ease_in_out, ease_out_back, ease_out_cubic, fit_size,
                    font, grain_overlay, lerp, pulse, ramp, text_width, wrap)

FPS = 30
GROUND = 812.0
HOME_X, CLOSE_X = 300.0, 440.0
BOARD_X0, BOARD_Y0, BOARD_X1, BOARD_Y1 = 560.0, 236.0, 1784.0, 780.0
TITLE_Y, KICK_Y = 178.0, 114.0
STAGE_EDGE = 548.0          # an aiming fingertip never crosses this line into the board
REACH_NOTE: list[str] = []

# how far (in character units) a hand stops before the edge it touches, per pose
_STOP = {'point': 27, 'palm': 20, 'hold': 15, 'fist': 14}


def tone_col(tone, on='card'):
    m = {'card': {'up': 'up_deep', 'down': 'down_deep', 'gold': 'brass_deep', 'muted': 'ink_soft', None: 'ink_soft'},
         'wall': {'up': 'up_hi', 'down': 'down_hi', 'gold': 'brass_hi', 'muted': 'muted', None: 'muted'},
         'fill': {'up': 'up', 'down': 'down', 'gold': 'brass', 'muted': 'ink_faint', None: 'ink_faint'}}
    return m[on].get(tone, m[on][None])


def pop_k(t: float, t0: float, dur: float = 0.45) -> float:
    """Scale factor of a card as it lands: 0.94 -> 1.0 with a tiny overshoot (never past its own rect)."""
    return 0.94 + 0.06 * ease_out_back(clamp01((t - t0) / dur), 0.7)


def fmt_num(v: float) -> str:
    return f'{v:,.0f}' if abs(v) >= 1000 else (f'{v:.1f}'.rstrip('0').rstrip('.') if abs(v - round(v)) > 1e-6 else f'{v:.0f}')


class Scene:
    lane = 'side'

    def __init__(self, run, plan: dict, chapter_label: str):
        self.run, self.plan, self.label = run, plan, chapter_label
        self.dur = run.dur
        self.t = -1.0
        self.els: list[dict] = []
        self.followers: list[tuple] = []
        self.events: list[tuple[float, str]] = []
        self.ch: Archivist | None = None
        self.last_gesture = -9.0
        self._sent_done: set[int] = set()
        self.sents = [s[0] for s in run.sentences]
        self.bg = background('neutral')
        self.grain = grain_overlay()
        self.build()
        for el in self.els:
            el.setdefault('g', False)
            el.setdefault('pose', 'point')
            el.setdefault('hand', 0)
            el.setdefault('stop', 0.0)

    # ── schedule ───────────────────────────────────────────────────────────
    def times(self, n: int, lead: float = 1.3, tail: float = 1.8, min_gap: float = 1.7) -> list[float]:
        """Reveal times for n items.  With enough narration they sit on sentence starts, otherwise
        they are spread evenly; the last item always lands `tail` seconds before the scene ends."""
        ss = self.sents
        avail = self.dur - lead - tail
        if n <= 1:
            return [lead]
        even = [lead + i * avail / (n - 1) for i in range(n)]
        if len(ss) >= n + 1:
            out = []
            for i in range(n):
                cand = ss[i + 1] if i + 1 < len(ss) else even[i]
                out.append(max(out[-1] + min_gap if out else lead, min(cand, even[i] + 2.5)))
            if all(b - a >= min_gap * 0.8 for a, b in zip(out, out[1:])) and out[-1] < self.dur - tail * 0.6:
                return out
        return even

    def el(self, key: str, rect: tuple, t: float, **kw) -> dict:
        d = dict(key=key, rect=tuple(float(v) for v in rect), t=float(t), **kw)
        self.els.append(d)
        return d

    # ── presenter ──────────────────────────────────────────────────────────
    def presenter(self, x: float = CLOSE_X, scale: float = 1.3, facing: int = 1, enter_from: float | None = None,
                  ground: float = GROUND, dur: float = 0.95):
        self.ch = Archivist(x, ground, scale, facing)
        if enter_from is not None:
            self.ch.x = enter_from
            self.ch.move_from, self.ch.move_to, self.ch.move_t0, self.ch.move_dur = enter_from, x, 0.05, dur
            self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = enter_from + 34 * scale
            self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = enter_from - 34 * scale

    def go(self, x: float, dur: float = 0.7):
        if self.ch is not None:
            self.ch.walk_to(x, self.ch.t, dur)

    def _place(self, hand: int, target, stop: float):
        """(mode, hand position) for a target; an aiming fingertip stays on the stage side of the board."""
        ch = self.ch
        mode, pt = ch.reach_point(hand, target, stop)
        if mode == 'aim':
            sh = ch.shoulder(hand)
            dx, dy = target[0] - sh[0], target[1] - sh[1]
            d = math.hypot(dx, dy) or 1e-6
            ux, uy = dx / d, dy / d
            length = math.hypot(pt[0] - sh[0], pt[1] - sh[1])
            if ux > 0.05:                              # fingertip (27 units long) must stay left of the stage edge
                length = min(length, max(0.0, (STAGE_EDGE - 27 * ch.scale * ux - sh[0]) / ux))
            pt = (sh[0] + ux * length, sh[1] + uy * length)
        return mode, pt

    def interact(self, e: dict, pose: str | None = None, target=None, stop: float | None = None, hand: int | None = None):
        """Issue the gesture for element `e` once, TAP_HIT seconds before its reveal."""
        if self.ch is None or e['g'] or e.get('pose') is None:
            return
        e['g'] = True
        ch = self.ch
        pose = pose or e['pose']
        hand = e['hand'] if hand is None else hand
        x0, y0, x1, y1 = e['rect']
        if target is None:
            target = e.get('target') or (x0 + 4, min(max(ch.shoulder(hand)[1], y0), y1))
        stop = (e['stop'] if stop is None else stop) or (_STOP[pose] + 6) * ch.scale
        mode, pt = self._place(hand, target, stop)
        ch.gesture(hand, pose, target, ch.t, stop=stop)
        ch.hands[hand].mode = mode
        ch.hands[hand].gesture_to = pt
        self.last_gesture = ch.t
        e['mode'] = mode
        e['tip'] = (float(target[0]), float(target[1]))
        self.events.append((self.run.start + e['t'], 'tap' if mode == 'touch' else 'aim'))
        ch.look_at(*target)
        if e.get('react'):
            ch.react(e['react'], ch.t + TAP_HIT)

    def follow(self, key: str, hand: int, pose: str, target, t: float):
        """Keep a hand on a moving point (pen tip, bar end, pan rim): starts the gesture once, then
        re-aims the target every frame so the hand rides the data."""
        ch = self.ch
        if ch is None:
            return
        h = ch.hands[hand]
        stop = (_STOP[pose] + 2) * ch.scale
        mode, pt = self._place(hand, target, stop)
        if getattr(self, '_follow_key', None) != key or h.gesture_to is None:
            ch.gesture(hand, pose, target, ch.t, stop=stop)
            self._follow_key = key
            self.events.append((self.run.start + t, 'tap' if mode == 'touch' else 'aim'))
            ch.look_at(*target)
        else:
            h.gesture_to = pt
            h.aim_at = (float(target[0]), float(target[1]))
        h.mode = mode
        h.gesture_t0 = min(h.gesture_t0, ch.t - TAP_HIT - 0.01)      # no re-wind-up on every frame
        self.last_gesture = ch.t

    def idle_gesture(self, t: float, els: list[dict] | None = None, pose: str = 'palm'):
        """On a sentence that reveals nothing new: turn to the newest element and present it again,
        so the frame keeps changing between reveals."""
        els = els if els is not None else self.els
        if not els or self.ch is None:
            return
        for j, s in enumerate(self.sents):
            if s < 0.5 or t < s + 0.25 or j in self._sent_done:
                continue
            self._sent_done.add(j)
            if any(abs(e['t'] - s) < 1.6 for e in els):
                continue
            act = max((e for e in els if e['t'] <= t), key=lambda e: e['t'], default=None)
            if act is None:
                continue
            x0, y0, x1, y1 = act['rect']
            self.ch.look_at((x0 + x1) / 2, (y0 + y1) / 2)
            if t - self.last_gesture > 2.4:
                again = dict(act, t=t + TAP_HIT, g=False, pose=pose)
                self.interact(again)

    def tick(self, t: float):
        """One simulated frame of staging (called for every frame, rendered or not)."""
        self.t = t
        for e in self.els:
            if e.get('walk') is not None and not e.get('walked') and t >= e['t'] - TAP_HIT - 0.75:
                e['walked'] = True
                self.go(e['walk'])
            if not e['g'] and t >= e['t'] - TAP_HIT:
                self.interact(e)
        for key, hand, pose, fn in self.followers:
            pt = fn(t)
            if pt is not None:
                self.follow(key, hand, pose, pt, t)
        self.idle_gesture(t)

    def step_presenter(self, t: float):
        ch = self.ch
        talking = 0.0
        for (t0, dur, _text, _words) in self.run.sentences:
            if t0 <= t <= t0 + dur:
                talking = 0.2 + 0.7 * abs(math.sin(t * 10.3))
                break
        ch.step(1 / FPS, talking=talking)
        if t - self.last_gesture > 2.8:
            for h in (0, 1):
                if ch.hands[h].gesture_to is not None:
                    ch.release(h)

    # ── shared drawing ─────────────────────────────────────────────────────
    def header(self, cv, L, t: float, title: str | None, kicker: str | None, y: float = TITLE_Y, size: int = 64,
               x: float = BOARD_X0, max_w: float | None = None, lines_max: int = 1):
        max_w = max_w or (BOARD_X1 - x)
        k = ramp(t, 0.0, 0.6)
        if kicker:
            f = font('ui', 700, 40)
            ks = kicker.upper()
            while text_width(ks, f) > max_w - 360 and f.size > LABEL_FLOOR:
                f = font('ui', 700, f.size - 2)
            L.text(x, KICK_Y + (1 - k) * 14, ks, 'ui', 700, f.size, 'brass_hi', a=k, max_w=max_w - 360, key='kicker')
        if title:
            size, lines = fit_size(title, 'display', 700, size, max_w, floor=48)
            lines = lines[:lines_max]
            for i, ln in enumerate(lines):
                L.text(x, y + i * (size + 16) + (1 - k) * 18, ln, 'display', 700, size, 'ivory', a=k, key=f'title{i}')

    def source(self, L, t: float):
        s = self.plan.get('source')
        if not s:
            return
        k = ramp(t, 0.4, 0.8)
        L.text(BOARD_X0, SOURCE_Y, 'SOURCE  ' + s, 'ui', 600, 40, 'ink_faint', a=k, max_w=BOARD_X1 - BOARD_X0, claim=False)

    def card(self, cv, L, e: dict, t: float, fill='ivory', radius=18, outline=None, accent=None, a_mul: float = 1.0) -> float:
        """Card rectangle (claimed once) + the contact ripple; returns the visibility alpha."""
        a = ramp(t, e['t'] - 0.2, 0.45) * a_mul
        x0, y0, x1, y1 = e['rect']
        if a > 0:
            k = pop_k(t, e['t'])
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            w, h = (x1 - x0) * k, (y1 - y0) * k
            r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            L.rrect(r[0] + 6, r[1] + 12, r[2] + 6, r[3] + 12, radius, fill='paper_shadow', a=0.22 * a)
            L.rrect(*r, radius, fill=fill, outline=outline, width=3, a=a)
            if accent:
                L.rrect(r[0], r[1] + 12, r[0] + 8, r[3] - 12, 4, fill=accent, a=a)
        if cv is not None:
            cv.claim(e['key'], e['rect'])
        self.ripple(L, e, t)
        return a

    def ripple(self, L, e: dict, t: float, color='brass_hi'):
        """A ring that expands from the point the fingertip touched (contact only)."""
        if e.get('mode') != 'touch' or 'tip' not in e:
            return
        u = (t - e['t']) / 0.5
        if 0 <= u <= 1:
            L.circle(e['tip'][0], e['tip'][1], 10 + 46 * ease_out_cubic(u), outline=color, width=5, a=1 - u)

    def text_block(self, L, x: float, y: float, text: str, family: str, weight: int, size: int, color, max_w: float,
                   max_lines: int = 1, step: float | None = None, a: float = 1.0, anchor: str = 'ls'):
        """Wrapped text from baseline y downwards; returns the baseline after the last line."""
        f = font(family, weight, size)
        while text_width(text, f) > max_w * max_lines and size > LABEL_FLOOR:
            size -= 2
            f = font(family, weight, size)
        lines = wrap(text, f, max_w, max_lines)
        step = step or size * 1.2
        for i, ln in enumerate(lines):
            L.text(x, y + i * step, ln, family, weight, size, color, a=a, anchor=anchor)
        return y + len(lines) * step

    def count_text(self, s: str, u: float) -> str:
        """Count a number inside a string up to u (0..1): '$0.9M' -> '$0.3M' while counting."""
        m = re.match(r'^([^0-9]*)([0-9][0-9,]*)(\.[0-9]+)?(.*)$', s)
        if not m or u >= 1:
            return s
        pre, whole, frac, suf = m.group(1), m.group(2), m.group(3) or '', m.group(4)
        v = float(whole.replace(',', '')) + (float(frac) if frac else 0.0)
        v = v * ease_out_cubic(u)
        if frac:
            body = f'{v:,.{len(frac) - 1}f}'
        else:
            body = f'{v:,.0f}'
        return pre + body + suf

    def active(self, t: float) -> int:
        act = 0
        for i, e in enumerate(self.els):
            if e['t'] <= t:
                act = i
        return act

    # ── frame ──────────────────────────────────────────────────────────────
    def advance(self, t: float):
        """Simulate every frame up to (but excluding) t."""
        if self.ch is None:
            self.tick(t)
            return
        n = int(round(t * FPS))
        done = int(round(getattr(self, '_sim_to', 0.0) * FPS))
        for i in range(done, n):
            ti = i / FPS
            self.tick(ti)
            self.step_presenter(ti)
        self._sim_to = max(getattr(self, '_sim_to', 0.0), n / FPS)
        self.tick(t)

    def draw(self, cv, t_abs: float):
        t = max(0.0, t_abs - self.run.start)
        self.advance(t)
        u = clamp01(t / max(1e-3, self.dur))
        cv.cam_scale = 1.0 + 0.03 * ease_in_out(u)
        cv.cam_dx, cv.cam_dy = 0.0, 0.0
        L = cv.layer()
        if self.ch is not None:                       # a short floor line grounds the presenter
            k = self.ch.scale
            L.line([(self.ch.x - 150 * k, GROUND + 2), (self.ch.x + 130 * k, GROUND + 2)], 'rim', width=3, a=0.22)
        self.draw_content(cv, L, t)
        if self.ch is not None:
            self.ch.draw(L, claim_key='presenter')
        self.source(L, t)
        L.commit()
        cv.frame.alpha_composite(self.grain)


def make_scene(run, plan: dict, chapter_label: str) -> Scene:
    cls = KINDS.get(plan['kind']) or KINDS['rows']
    return cls(run, plan, chapter_label)


from .scenes_a import KINDS  # noqa: E402
from .scenes_b import *  # noqa: E402,F401,F403  (registers the remaining kinds)
