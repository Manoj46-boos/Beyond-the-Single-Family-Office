"""ledger_market_p1.patches — the market-standard upgrade layer (loads AFTER ledger_boost).

Five upgrades, each mapped to a Part-2 flaw in the frame audit:

P1-U1  REACH-WALK: an 'aim' gesture the arm cannot reach becomes a walk to the target
       followed by a real touch (rod + dashed sight-line retired at draw time).
P1-U2  RIG REPAIRS: hand discs clamp to the IK wrist (no floating hands), the tie chain
       cannot trail into a horizontal rod, walk stride targets cannot overshoot the stop.
P1-U3  CONTENT MOTION FLOOR: every sentence start fires a visible content event — a
       camera pulse (1.05, 0.9 s, same safe clamp) plus an accent re-pop (contact ripple
       + soft re-count) on the newest element, so a frame never parks for >3 s.
P1-U4  THE PRINCIPAL reads as a client at his desk: desk slab, chair, document stack and
       a brass nameplate added behind the silhouette.
P1-U5  FRAMING TIERS: sentence-keyed camera tiering (1.00 / 1.04 / 1.08 with the shipped
       horizontal clamp) — three framings per scene instead of one.

No duration, narration, language or resolution change. Import this package after
`import ledger_boost` (the ledger_x2.render import order) and every patch applies.
"""
from __future__ import annotations

import math

from ledger.character import Archivist, TAP_HIT
from ledger.scenes import Scene, GROUND, CLOSE_X, STAGE_EDGE
from ledger.style import clamp01
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU

# ─────────────────────────────────────────────────────────────────────────────
# P1-U2 + P1-U5 (draw): clamp the hand to the wrist, retire the sight-line,
# and pin the aim rod. Applied by wrapping the boost implementation.
# ─────────────────────────────────────────────────────────────────────────────
_boost_arm = Archivist._arm            # whatever the chain left installed (boost's)


def _arm_p1(self, L, i: int, a: float):
    h = self.hands[i]
    sh = self.shoulder(i)
    reach = (74 + 70 - 6) * self.scale
    ox, oy = h.sx.x, h.sy.x
    dx, dy = ox - sh[0], oy - sh[1]
    d = math.hypot(dx, dy)
    if d > reach:                      # the drawn hand can never detach from the wrist
        k = reach / d
        h.sx.x, h.sy.x = sh[0] + dx * k, sh[1] + dy * k
    mode = h.mode
    if mode == 'aim':                  # retire the dashed sight-line everywhere
        h.mode = 'touch'
    try:
        _boost_arm(self, L, i, a)
    finally:
        h.sx.x, h.sy.x = ox, oy
        h.mode = mode


Archivist._arm = _arm_p1
ArchivistPlus._arm = _arm_p1

# ─────────────────────────────────────────────────────────────────────────────
# P1-U2 (tie + stride): clamp the tie trail and the walk stride overshoot.
# ─────────────────────────────────────────────────────────────────────────────
_boost_step = Archivist.step


def _step_p1(self, dt: float, talking: float = 0.0):
    _boost_step(self, dt, talking=talking)
    s = self.scale
    # tie: no horizontal rod — every point stays within 22 units of the anchor column
    if len(self.tie.pts) >= 2:
        ax = self.tie.pts[0][0]
        for j in range(1, len(self.tie.pts)):
            px, py = self.tie.pts[j]
            lim = 22 * s
            if abs(px - ax) > lim:
                self.tie.pts[j] = (ax + math.copysign(lim, px - ax), py)
                self.tie.prev[j] = self.tie.pts[j]
    # walk stride: feet never land past the stop position
    if self.move_t0 >= 0:
        stop = self.move_to
        for f in self.feet:
            span = 120 * s
            f['to'] = max(stop - span, min(stop + span, f['to']))


Archivist.step = _step_p1
if ArchivistPlus is not Archivist and hasattr(ArchivistPlus, 'step'):
    ArchivistPlus.step = _step_p1

# ─────────────────────────────────────────────────────────────────────────────
# P1-U1: reach-walk — unreachable 'aim' gestures become walk + touch.
# ─────────────────────────────────────────────────────────────────────────────
_orig_interact = Scene.interact
_orig_reach_point = Archivist.reach_point


def _reach_point_p1(self, hand, target, stop: float = 0.0):
    mode, pt = _orig_reach_point(self, hand, target, stop)
    self._last_mode = mode
    return mode, pt


Archivist.reach_point = _reach_point_p1

_orig_place = Scene._place


def _place_p1(self, hand, target, stop: float):
    """Aim arms draw BENT: shorten the aim length 16% and lift the wrist, so the
    two-bone IK produces a natural elbow instead of a full-extension rod."""
    mode, pt = _orig_place(self, hand, target, stop)
    if mode == 'aim' and self.ch is not None:
        ch = self.ch
        sh = ch.shoulder(hand)
        dx, dy = pt[0] - sh[0], pt[1] - sh[1]
        d = math.hypot(dx, dy) or 1e-6
        ux, uy = dx / d, dy / d
        ln = d * 0.84
        lift = 12.0 * ch.scale
        pt = (sh[0] + ux * ln - uy * lift, sh[1] + uy * ln + ux * lift)
    return mode, pt


Scene._place = _place_p1


def _interact_p1(self, e: dict, pose=None, target=None, stop=None, hand=None):
    ch = self.ch
    if ch is None or e['g'] or e.get('pose') is None:
        return _orig_interact(self, e, pose, target, stop, hand)
    # preview the mode the base interact would choose
    _x0, _y0, x1, _y1 = e['rect']
    tgt = target if target is not None else e.get('target') or (e['rect'][0] + 4, min(max(ch.shoulder(hand or 0)[1], e['rect'][1]), e['rect'][3]))
    _mode, _pt = ch.reach_point(hand if hand is not None else 0, tgt, (stop or 0) or 26 * ch.scale)
    far_aim = (_mode == 'aim' and tgt[0] > 660 and self.plan.get('kind') not in ('statement', 'presenter')
               and not e.get('walked'))
    if far_aim:
        e['walked'] = True
        e['g'] = True
        # S3: never park the hand on a claimed text rect — slide the target out to its left
        try:
            import ledger_upgrade.production as _PRD
            cvp = _PRD.LAST_CV[-1] if _PRD.LAST_CV else None
            if cvp is not None:
                for k, r in cvp.claims:
                    if str(k).startswith('text') and r[0] - 6 <= tgt[0] <= r[2] + 6 and r[1] - 6 <= tgt[1] <= r[3] + 6:
                        tgt = (r[0] - 30 * ch.scale, tgt[1])
                        break
        except Exception:
            pass
        # U1: walk as close as the stage line allows, so the remaining aim arm is short and bent
        reach_px = 144 * ch.scale
        stop_px = (stop if stop is not None else (26 * ch.scale))
        stop_x = min(STAGE_EDGE - 150 * ch.scale,
                     max(CLOSE_X, tgt[0] - max(60.0, reach_px - stop_px - 24.0)))
        walk_dur = max(0.7, min(1.4, abs(stop_x - ch.x) / 260.0))
        ch.face(1 if tgt[0] >= ch.x else -1)
        ch.walk_to(stop_x, ch.t, walk_dur)
        h = hand if hand is not None else 0
        p = pose or e['pose']
        ch.gesture(h, p, tgt, ch.t + walk_dur, stop=(stop if stop is not None else (26 * ch.scale)))
        m, pt = self._place(h, tgt, (stop if stop is not None else (26 * ch.scale)))
        ch.hands[h].mode = m
        ch.hands[h].gesture_to = pt
        self.last_gesture = ch.t
        e['mode'] = m
        e['tip'] = (float(tgt[0]), float(tgt[1]))
        self.events.append((self.run.start + ch.t + walk_dur + TAP_HIT, 'tap' if m == 'touch' else 'aim'))
        ch.look_at(*tgt)
        if e.get('react'):
            ch.react(e['react'], ch.t + walk_dur + TAP_HIT)
        return None
    return _orig_interact(self, e, pose, target, stop, hand)


Scene.interact = _interact_p1

# ─────────────────────────────────────────────────────────────────────────────
# B1 + B2: the host build — grammar B's scale-1.9 figure puts its fixed claim box
# (ground - 404*k) at y=47 -> safe-area violation; and long exhibit subs overflow
# the card bottom by 65 px. Clamp the scale to 1.7 and enlarge the card rect.
# ─────────────────────────────────────────────────────────────────────────────
from ledger.scenes_b import PresenterScene as _PS

_prev_host_build_chain = _PS.build


def _host_build_p1(self):
    _prev_host_build_chain(self)
    try:
        if self.ch is not None and self.ch.scale > 1.72:
            self.presenter(self.ch.x, 1.7, facing=self.ch.facing, ground=815.0)
        if getattr(self, '_grammar', 'A') == 'C' and self.ch is not None and \
                abs(getattr(self.ch, 'move_to', 1560.0) - 1560.0) < 1.0:
            # B2: the desk-card's left claim is cut at fig_l - 8; 32 px more clearance
            # keeps the 44 px sub text inside its container (17 px overflow -> none)
            self.presenter(1592.0, 1.7, facing=-1, ground=815.0, enter_from=2120.0)
        e = getattr(self, 'ex_el', None)
        if e is not None:
            x0, y0, x1, y1 = e['rect']
            e['rect'] = (x0, max(236.0, y0 - 14.0), x1, min(776.0, y1 + 66.0))
    except Exception:
        pass


_PS.build = _host_build_p1

# ─────────────────────────────────────────────────────────────────────────────
# P1-U3: content motion floor — cadence camera pulse + accent re-pop.
# ─────────────────────────────────────────────────────────────────────────────
def _cam_for_p1(tl, t_abs: float):
    """Wrap the shipped camera: add a 1.05 pulse on a fixed 3.2 s cadence inside each
    run (the 'nothing parks' floor), plus a slow framing tier that steps per sentence
    (1.00 / 1.04 / 1.08 base). Never stacks on top of an active emphasis window."""
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    run = tl.runs[i]
    t = t_abs - run.start
    idx = 0
    for k, (s0, _d, _tx, _w) in enumerate(run.sentences):
        if s0 <= t:
            idx = k
    excluded = run.kind in ('bigText', 'host', 'mythStrike', 'commentPrompt', 'endScreen')
    tier = (1.0, 1.04, 1.08)[idx % 3] if not excluded else 1.0
    s, dx, dy = RU._cam_for_chain(tl, t_abs)
    # cadence pulse: every 3.2 s, a 0.9 s breath (skip the first beat — the entry wipe owns it)
    k = int(t / 3.2)
    u = (t - k * 3.2) / 0.9
    pulse = 0.05 * math.sin(math.pi * clamp01(u)) if (k >= 1 and 0 <= u < 1) else 0.0
    if pulse > 0 and s <= 1.001:
        return (1.0 + pulse, dx, dy)
    if pulse > 0:
        return (min(1.10, s + pulse * 0.6), dx, dy)
    # framing tier: multiplicative whenever no emphasis window owns the frame (U5/S13)
    if tier > 1.0 and s <= 1.06:
        wins = RU._G.get('emphasis', {}).get(i, [])
        if not any(t0 <= t <= t1 for (t0, t1, *_r) in wins):
            return (s * tier, dx, dy)
    return (s, dx, dy)


RU._cam_for_chain = RU._cam_for
RU._cam_for = _cam_for_p1


def _accent_pops(self: Scene, t: float, L):
    """Fixed 3.2 s cadence: re-pop the newest touched element (fresh contact ripple +
    a nod) whenever the scene has been quiet — the frame always answers the clock."""
    els = self.els
    if not els or self.ch is None:
        return
    last = getattr(self, '_p1_last', -9.0)
    if t < 1.0 or t - last < 3.2:
        return
    act = max((e for e in els if e['t'] <= t), key=lambda e: e['t'], default=None)
    if act is None or act.get('mode') != 'touch':
        return
    self._p1_last = t
    self.ripple(L, act, t)                                  # fresh ripple on the touch point
    self.ch.react('nod', self.ch.t)


# wrap the CURRENT Scene.draw (the chain's), keeping the chain's behaviour first
_draw_chain = Scene.draw


def _draw_p1(self, cv, t_abs: float):
    _draw_chain(self, cv, t_abs)
    try:
        if self.ch is None:
            return
        t = max(0.0, t_abs - self.run.start)
        L = cv.layer()
        _accent_pops(self, t, L)
        L.commit()
    except Exception:
        pass


Scene.draw = _draw_p1

# ─────────────────────────────────────────────────────────────────────────────
# P1-U4: the Principal becomes a client at his desk.
# ─────────────────────────────────────────────────────────────────────────────
from ledger_x2 import core as X2C                            # noqa: E402

# ─────────────────────────────────────────────────────────────────────────────
# P1-U6: the cold-open event — the Archegos tower collapse drawer (open-0).
# Must be imported before the timeline is loaded (it swaps the scene plan).
# ─────────────────────────────────────────────────────────────────────────────
from . import collapse as _collapse                          # noqa: E402
_collapse.install_plan_swap()


def _principal_p1(L, x: float, ground: float, scale: float, facing: int, t: float):
    """Client silhouette + desk slab, chair back, document stack, brass nameplate."""
    br = math.sin(t * 1.7) * 1.6 * scale
    s = scale
    hx = x - facing * 26 * s          # sit slightly back from the desk edge
    hy = ground - 150 * s + br * 0.3  # seated hip height
    top = hy - 150 * s + br
    dx = x + facing * 40 * s          # desk edge toward the Archivist
    # chair back
    L.rrect(hx - facing * 30 * s - 16 * s, top + 20 * s, hx - facing * 30 * s + 16 * s, ground - 30 * s, 10 * s,
            fill='navy3', a=0.9)
    # desk slab + legs
    L.rrect(dx - 130 * s if facing > 0 else dx, ground - 118 * s, dx + 210 * s, ground - 100 * s, 8 * s,
            fill='ivory3', a=0.9)
    L.line([(dx + 20 * s, ground - 100 * s), (dx + 20 * s, ground)], 'ink_soft', width=7 * s, a=0.8)
    L.line([(dx + 150 * s, ground - 100 * s), (dx + 150 * s, ground)], 'ink_soft', width=7 * s, a=0.8)
    # document stack + pen on the desk
    L.rrect(dx + 30 * s, ground - 132 * s, dx + 96 * s, ground - 124 * s, 3 * s, fill='ivory', a=0.9)
    L.rrect(dx + 34 * s, ground - 128 * s, dx + 92 * s, ground - 120 * s, 3 * s, fill='ivory2', a=0.9)
    L.line([(dx + 110 * s, ground - 126 * s), (dx + 130 * s, ground - 122 * s)], 'brass', width=3 * s, a=0.9)
    # the client: head, torso, folded arms, legs under the desk
    L.circle(hx + facing * 1.5 * s, top - 24 * s, 26 * s, fill='ink_soft', a=0.95)
    L.line([(hx, top), (hx, hy + 6 * s)], 'ink_soft', width=26 * s, a=0.95)
    L.line([(hx - 26 * s, hy + 18 * s), (hx + 26 * s, hy + 18 * s)], 'ink_soft', width=12 * s, a=0.95)
    L.line([(hx - 14 * s, hy + 6 * s), (hx - 10 * s, ground - 112 * s)], 'ink_soft', width=12 * s, a=0.95)
    L.line([(hx + 14 * s, hy + 6 * s), (hx + 22 * s, ground - 112 * s)], 'ink_soft', width=12 * s, a=0.95)
    # brass nameplate facing the viewer
    L.rrect(dx + 30 * s, ground - 150 * s, dx + 118 * s, ground - 132 * s, 4 * s, fill='brass_deep', a=0.9)
    L.text(dx + 74 * s, ground - 136 * s, 'THE PRINCIPAL', 'ui', 700, max(18, int(14 * s)), 'ivory',
           anchor='mm', a=0.9, claim=False)


X2C.draw_principal = _principal_p1

print('ledger_market_p1 applied (U1 reach-walk, U2 rig clamps, U3 motion floor, '
      'U4 principal desk, U5 framing tiers)')
