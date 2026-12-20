"""ledger3d.integrate — the SHIPPED render entry (A3/TD-2: one declared chain).

Import order contract (this module IS the entry point):
    1. ledger_grading        — the full shipped chain
    2. ledger_x2.render      — x2.scenes/scenes2 + apex (same as grading.main())
    3. ledger3d.fixes2       — final-word behavioural fixes (B1/B2/contrast)
    4. this module           — 3D stage + 3D Archivist + 3D camera, 2D cams neutralised

Rendering reuses render_up.main() end-to-end (segments, narration + sf2 beds,
loudnorm, captions, thumbnail, ship gates, render_report.json) with the frame
functions replaced: the board plane stays 1:1 with the existing layout (claim
checker valid), the room/figure/camera are true 3D.

    python -m ledger3d.integrate --out out --name the-private-ledger-3d [--from S --to S --workers N]
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

# ── 1+2: the shipped chain, in main()'s own order ────────────────────────────
import ledger_grading  # noqa: E401,F401
import ledger_x2.render  # noqa: E401,F401

# ── 3: behavioural fixes (last word) ─────────────────────────────────────────
from . import fixes2  # noqa: E401,F401

from PIL import Image, ImageDraw  # noqa: E402

import ledger.render as R  # noqa: E402
import ledger.scenes as SC  # noqa: E402
import ledger.scenes_b as SB  # noqa: E402
import ledger.style as ST  # noqa: E402
import ledger_premium.render_up as RU  # noqa: E402

from .camera3d import BOARD_Z, Cam3D, punch_window, ease_out_cubic  # noqa: E402
from .figure3d import Archivist3D, draw_touch_dust  # noqa: E402
from .stage3d import room_frame  # noqa: E402

print('ledger3d.integrate applied (3D room + 3D Archivist + drift/dolly camera)')

# ── 2D camera writes neutralised across every layer ──────────────────────────
ST.Canvas.cam_scale = property(lambda self: 1.0, lambda self, v: None)
ST.Canvas.cam_dx = property(lambda self: 0.0, lambda self, v: None)
ST.Canvas.cam_dy = property(lambda self: 0.0, lambda self, v: None)

# ── every puppet becomes the 3D Archivist; 2D figure draws become claims ─────
_orig_presenter = SC.Scene.presenter


def _presenter3d(self, x=440.0, scale=1.3, facing=1, enter_from=None, ground=SC.GROUND, dur=0.95):
    _orig_presenter(self, x, scale, facing, enter_from, ground, dur)
    self.ch.__class__ = Archivist3D
    self.ch.z = 90.0
    self.ch.target_z = BOARD_Z
    # panel: idle stance was a frozen scissored walk pose - feet under hips
    kk = self.ch.scale
    for i, sgn in ((0, 1), (1, -1)):
        ft = self.ch.feet[i]
        ft['from'] = ft['to'] = ft['plant'] = self.ch.x + sgn * 15 * kk
    # panel finding: idle stance was a frozen scissored walk pose — feet under hips
    kk = self.ch.scale
    for i, sgn in ((0, 1), (1, -1)):
        ft = self.ch.feet[i]
        ft['from'] = ft['to'] = ft['plant'] = self.ch.x + sgn * 15 * kk


SC.Scene.presenter = _presenter3d
SB.Archivist = Archivist3D

import ledger.character as CH  # noqa: E402


def _draw_stub(self, L, a: float = 1.0, claim_key: str | None = None):
    if a <= 0.01:
        return
    if claim_key:
        k = self.scale
        walking = abs(self.speed) > 6 or self.move_t0 >= 0
        L.canvas.claim(claim_key, (self.x - 84 * k, self.ground - 404 * k,
                                   self.x + 84 * k, self.ground + 4 * k),
                       allow_caption=False, allow_edge=walking)


CH.Archivist.draw = _draw_stub
try:
    from ledger_premium.upgrades import ArchivistPlus as _AP
    _AP.draw = _draw_stub
except Exception:  # noqa: BLE001
    pass

# F-01 belt-and-braces (review): whatever the 20-layer chain did at build time, any live
# character that still lacks a 3D draw is converted to the 3D Archivist at frame time.
def _as_3d(ch):
    if ch is not None and not hasattr(ch, 'draw3d'):
        ch.__class__ = Archivist3D
        ch.z = 90.0
        ch.target_z = BOARD_Z
        k = ch.scale
        for i, sgn in ((0, 1), (1, -1)):
            ft = ch.feet[i]
            ft['plant'] = ft['from'] = ft['to'] = ch.x + sgn * 15 * k
    return ch

# ledger_pulse: the retention/moment layer (visible event <= 3 s, micro-punches,
# accent flashes, unified grade, hook impact FX, presence sampler). Applied LAST.
import ledger_pulse as PULSE  # noqa: E402

_G: dict = {}

# ── 3D camera v2: settle-in, dolly punch per reveal, continuous drift (B2) ───
def _camera_for(tl, t: float) -> Cam3D:
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
    key = ('cam', i)
    if key not in _G:
        sc = R.scene_at(tl, t)
        base_z = Cam3D.board_distance(42.0)
        els = [e for e in getattr(sc, 'els', []) if e.get('pose') is not None][:12]
        wins = [(e['t'], min(3.6, max(2.2, sc.dur / max(1, len(els) or 1)))) for e in els]
        _G[key] = (base_z, wins)
    base_z, wins = _G[key]
    run = tl.runs[i]
    t_rel = t - run.start
    u = ease_out_cubic(min(1.0, t_rel / 1.2))
    eye_z = base_z * (1.06 - 0.06 * u)
    for (t0, dur) in wins:
        eye_z = punch_window(t_rel, t0, dur, eye_z, 0.05)
    # B-02 (review): pulse moments — a 4.5% micro-dolly on every scheduled moment so the
    # frame changes composition, not just drift, between reveals.
    sc_i = R._G.get('scenes', {}).get(i)
    for (t0, dur) in PULSE.punch_windows(i, sc_i, t_rel, wins):
        eye_z = punch_window(t_rel, t0, dur, eye_z, 0.045)
    shake = PULSE.shake_amp(i, t_rel)
    # continuous drift: the frame never freezes (B2; rubric #10 change every 3-5 s)
    dx = 14.0 * math.sin(t_rel * 0.37) + 16.0 * (t_rel / max(run.dur, 1e-3))
    dy = 8.0 * math.sin(t_rel * 0.29 + 1.7)
    if shake:
        dx += shake[0]
        dy += shake[1]
    cx_eye = 960.0 - dx * 0.6
    cy_eye = 526.0 + dy * 0.5
    return Cam3D((cx_eye, cy_eye, eye_z), (cx_eye, cy_eye, BOARD_Z), 42.0)


# ── the frame: 3D room -> shipped scene draw -> 3D figure + FX -> chrome ─────
def frame_up_3d(tl, t: float, chrome: bool = True) -> Image.Image:
    cam = _camera_for(tl, t)
    ch_i = next((c['index'] for c in tl.chapters if c['start'] <= t < c.get('end', 1e18)), 0)
    accent = ('brass', 'up', 'down', 'up', 'brass', 'down', 'brass', 'down', 'brass')[ch_i % 9]
    bg = room_frame(cam, accent, t)
    cv = ST.Canvas(bg)
    card = R.card_at(tl, t)
    sc = None
    if card is not None:
        card.draw(cv, t)
    else:
        sc = R.scene_at(tl, t)
        sc.draw(cv, t)
    img = cv.rgb()
    d = ImageDraw.Draw(img)
    ch = getattr(card, 'ch', None) if card is not None else getattr(sc, 'ch', None)
    ch = _as_3d(ch)                             # F-01: no survivor of the patch chain stays 2D
    if ch is not None and hasattr(ch, 'draw3d'):
        ch.t3d = t                              # tie/sway clock
        ch.draw3d(d, cam)
        if sc is not None:
            draw_touch_dust(d, cam, ch, t)      # FX: contact motes (rubric #8)
    if sc is not None:
        PULSE.hook_fx(d, cam, tl, t)            # U-12: opening slam impact (ring + motes)
    if chrome:
        if card is None and sc is not None and getattr(sc, 'plan', {}).get('kind') not in ('statement', 'end'):
            chp = next((c for c in tl.chapters if c['start'] <= t < c['end']), tl.chapters[-1])
            d.text((1848, 60), f"CHAPTER {chp['index'] + 1} / 9  \u00b7  {chp['title']}".upper(),
                   font=ST.font('ui', 700, 40), fill=ST.PAL['ink_faint'], anchor='rs')
        run_i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
        t0_wipe = getattr(card, 'start', None) or tl.runs[run_i].start
        img = RU.entry_wipe(img, t - t0_wipe)
        img = RU.light_sweep(img, t)
        RU._caption(img, t)
    return img


def frame_final_3d(tl, t: float, chrome: bool = True) -> Image.Image:
    return RU._grain(PULSE.grade(frame_up_3d(tl, t, chrome)), t)


RU.frame_up = frame_up_3d
RU.frame_final = frame_final_3d


def main(argv=None):
    """Reuse the shipped main() for everything except frames (audio, mux, gates)."""
    a = argv if argv is not None else sys.argv[1:]
    # keep the segment renderer from re-importing this module's chain (already applied)
    return RU.main(a)


if __name__ == '__main__':
    main()
