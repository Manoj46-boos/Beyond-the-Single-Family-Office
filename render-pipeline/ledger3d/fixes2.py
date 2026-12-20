"""ledger3d.fixes2 — final-word behavioural fixes, applied AFTER the full chain.

Owns (rubric IDs in brackets):
  * B1/R-31 presenter-off-text clamp: during data scenes the figure's body box
    must never intersect a revealed element; on overlap the figure re-stages to
    the nearest clear stage position. [Layout, Animator]
  * B2/R-32 sentence-synced pop: at every narration cue start the active element
    re-pops (pop_t) and logs a 'cue-pop' event - a visible, voice-synced change
    on every beat, ending the dead-frame problem together with the 3D camera
    drift and lamp sway. [Editor, Motion Designer]
  * CA-3 contrast: ink_faint lifted at the palette level.
Everything here is deterministic and claim-safe: the clamp only moves the
presenter inside the stage column, and element rects are untouched.
"""
from __future__ import annotations

import os
import sys
from bisect import bisect_right

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger.render as R  # noqa: E402
import ledger.scenes as SC  # noqa: E402
import ledger.style as ST  # noqa: E402

print('ledger3d.fixes2 applied (presenter-off-text clamp, sentence-synced pops, ink lift)')

# ── CA-3: kicker/source/chrome ink readable at feed scale ────────────────────
ST.PAL['ink_faint'] = (150, 160, 178)

# scenes where the figure is DESIGNED to stand beside/under text (whitelist)
_STAGE_KINDS_EXEMPT = {'statement', 'host', 'presenter', 'end', 'stampCard',
                       'bigText', 'mythStrike', 'commentPrompt'}

_orig_tick = SC.Scene.tick


def _tick(self, t: float):
    _orig_tick(self, t)
    ch = self.ch
    if ch is None or not self.els:
        return
    run = self.run
    t_abs = run.start + t

    # ── B2: narration-synced pop ─────────────────────────────────────────────
    cues = R._G.get('cue_starts') or []
    if cues:
        k = bisect_right(cues, t_abs) - 1
        if k >= 0 and getattr(self, '_pop_cue', -1) != k and 0.0 <= t_abs - cues[k] < 0.12:
            self._pop_cue = k
            act = self.els[max(0, self.active(t))]
            if act['t'] <= t:
                act['pop_t'] = t                      # re-runs the landing ease + ripple
                self.events.append((t_abs, 'cue-pop'))

    # ── B1: the presenter never covers data ──────────────────────────────────
    # F-01 fix (review round 2): the exemption must key off the SCENE kind, not the
    # beat type — companyReframe/vfoAssembly beats have type 'host'-adjacent ids but
    # plan kind 'statement' (staged at the rule by design); the old type check let the
    # 2D clamp yank the staged 3D figure to x=130, half off-frame.
    if self.plan.get('kind') in _STAGE_KINDS_EXEMPT or run.kind in _STAGE_KINDS_EXEMPT:
        return
    k = ch.scale
    px0, px1 = ch.x - 84 * k, ch.x + 84 * k
    hit = None
    for e in self.els:
        if e['t'] <= t + 0.4:
            x0, y0, x1, y1 = e['rect']
            if (y1 - y0) > 40 and px1 > x0 - 8 and px0 < x1 + 8:
                hit = e
                break
    if hit is not None:
        target = hit['rect'][0] - 110 * k
        ch.x = max(130.0, min(target, SC.BOARD_X0 - 120 * k))
        ch.move_to = ch.move_from = ch.x
        ch.feet[0]['plant'] = ch.feet[0]['from'] = ch.feet[0]['to'] = ch.x + 34 * k
        ch.feet[1]['plant'] = ch.feet[1]['from'] = ch.feet[1]['to'] = ch.x - 34 * k
        self.events.append((t_abs, 'presenter-restage'))


SC.Scene.tick = _tick


# ── B1 (panel): the 2D brass pointer rod slices hero numerals — the 3D rod
#    replaces it, so every 2D rod helper is retired here.
def _kill_rod():
    import ledger_upgrade.retention as RT
    killed = []
    for n in dir(RT):
        if 'rod' in n.lower():
            try:
                setattr(RT, n, lambda *a, **k: None)
                killed.append(n)
            except Exception:  # noqa: BLE001
                pass
    if killed:
        print('fixes2: retired 2D rod helpers:', killed)


_kill_rod()

# smaller reveal ring so it never grazes row text (panel: ring clips margins)
_orig_ripple2 = SC.Scene.ripple


def _ripple_small(self, L, e, t, color='brass_hi'):
    if e.get('mode') != 'touch' or 'tip' not in e:
        return
    u = (t - e.get('pop_t', e['t'])) / 0.5
    if 0 <= u <= 1:
        L.circle(e['tip'][0], e['tip'][1], 6 + 22 * 1.0 * (1 - (1 - u) ** 3),
                 outline=color, width=4, a=(1 - u) * 0.9)


SC.Scene.ripple = _ripple_small
