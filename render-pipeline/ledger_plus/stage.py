"""ledger_plus.stage — lighting, the single-camera fix, and the CTR thumbnail.

  SL-1  the pendant lamp comes INTO FRAME (the shipped lamp lives at y=-150,
        entirely off-screen: no visible light source in any frame), with a
        brighter shade, glow, cone and floor pool.
  SL-2  key-light strength: the cool board fill rises 0.16 -> 0.20 so the
        figure separates from the wall.
  SC-1  ONE CAMERA: the flat content board is perspective-composited with the
        same Cam3D as the room and the figure (PIL PERSPECTIVE warp of the
        scene canvas onto the projected z=0 plane). Every dolly/punch now moves
        the whole frame coherently — the shipped build moves only room+figure
        and leaves the data static behind them.
  TH-1  a designed 1280x720 thumbnail: character + hero number + 3-word kicker
        (the shipped thumbnail has no character, no hero number and ~9 words).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

import ledger3d.stage3d as S3
import ledger3d.integrate as IN
import ledger.render as R
import ledger.style as ST
import ledger_premium.render_up as RU
import ledger_pulse as PULSE
from ledger.style import clamp01
from ledger3d.camera3d import BOARD_Z, Cam3D, ease_out_cubic
from ledger3d.figure3d import Archivist3D, draw_touch_dust
from ledger3d.stage3d import PAL, alpha, lambert, mix, room_frame

print('ledger_plus.stage applied (lamp in frame, stronger fill, single camera, thumbnail)')

# ── SL-1/SL-2: lighting ──────────────────────────────────────────────────────
S3.LAMP_POS = (470.0, 40.0, 110.0)          # was y=-150: fully above the frame

_lambert_orig = S3.lambert


def _lambert_plus(world_p, normal, base, key=None, k_key=0.38, k_fill=0.20):
    return _lambert_orig(world_p, normal, base,
                         key=key if key is not None else S3.LAMP_POS,
                         k_key=k_key, k_fill=k_fill)


S3.lambert = _lambert_plus

_lamp_orig = S3._lamp_and_cone


def _lamp_and_cone_plus(img, d, cam, accent, t=0.0):
    lx, ly, lz = S3.LAMP_POS
    # cord runs off the top of frame (the lamp hangs INTO the shot)
    _seg = S3._seg
    _seg(d, cam, (lx, ly, lz), (lx, ly - 320, lz), mix(PAL['ink'], PAL['wall'], 0.4), 3.0, 0.9)
    # shade: bigger, brighter
    r0, r1 = 58.0, 78.0
    for rr, col, aa in ((r1, PAL['brass_deep'], 0.95), (r0, PAL['brass'], 1.0)):
        pts = []
        for i in range(20):
            a = i / 19 * 2 * math.pi
            pts.append(cam.project((lx + math.cos(a) * rr, ly + math.sin(a) * rr * 0.42, lz))[:2])
        d.polygon(pts, fill=alpha(col, aa))
    # inner bulb: a warm disc that reads as ON
    bx, by, bs, _ = cam.project((lx, ly + 26, lz))
    br = 20 * bs
    d.ellipse([bx - br, by - br * 0.8, bx + br, by + br * 0.8], fill=alpha(PAL['brass_hi'], 1.0))
    # bulb glow (alpha composited)
    glow = Image.new('RGBA', (ST.W, ST.H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gr = 64 * bs
    gd.ellipse([bx - gr, by - gr * 0.7, bx + gr, by + gr * 0.7], fill=alpha(PAL['brass_hi'], 0.42))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img, 'RGBA')
    # light cone: lamp -> floor pool, slightly stronger than shipped (0.08 -> 0.12)
    pool_cx = lx + 40 + math.sin(t * 0.7) * 12.0
    pool_cy, pool_z = 812.0, 150.0
    cone = Image.new('RGBA', (ST.W, ST.H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cone)
    for i in range(9):
        u0, u1 = i / 9, (i + 1) / 9
        y0 = ly + (812 - ly) * u0
        y1 = ly + (812 - ly) * u1
        w0, w1 = 120 + 380 * u0, 120 + 380 * u1
        z0 = lz + (pool_z - lz) * u0
        z1 = lz + (pool_z - lz) * u1
        _poly = S3._poly
        _poly(cd, cam, [(pool_cx - w0, y0, z0), (pool_cx + w0, y0, z0),
                        (pool_cx + w1, y1, z1), (pool_cx - w1, y1, z1)],
              fill=alpha(PAL['brass_hi'], 0.12 * (1.0 - u0 * 0.5)))
    img = Image.alpha_composite(img, cone)
    d = ImageDraw.Draw(img, 'RGBA')
    pr = []
    for i in range(26):
        a = i / 25 * 2 * math.pi
        pr.append(cam.project((pool_cx + math.cos(a) * 420, pool_cy + math.sin(a) * 64, pool_z))[:2])
    d.polygon(pr, fill=alpha(PAL['brass_hi'], 0.14))
    return d


S3._lamp_and_cone = _lamp_and_cone_plus


# room_frame calls S3._wall/_floor/_pillar/_lamp_and_cone/_board_easel through the
# module namespace, so the patched _lamp_and_cone is picked up automatically.


# ── SC-1: one camera — content joins the perspective ─────────────────────────
def _find_coeffs(pa, pb):
    """Coefficients for PIL PERSPECTIVE: maps pa (output quad) -> pb (source quad)."""
    matrix = []
    for p1, p2 in zip(pa, pb):
        matrix.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        matrix.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    A = np.array(matrix, dtype=np.float64)
    Bv = np.array([c for p2 in pb for c in p2], dtype=np.float64)
    res = np.linalg.solve(A.T @ A, A.T @ Bv)
    return res.reshape(8)


def _warp_content(content_rgba, cam):
    quad = [cam.project(p)[:2] for p in ((0, 0, BOARD_Z), (ST.W, 0, BOARD_Z),
                                         (ST.W, ST.H, BOARD_Z), (0, ST.H, BOARD_Z))]
    rect = [(0, 0), (ST.W, 0), (ST.W, ST.H), (0, ST.H)]
    coeffs = _find_coeffs(rect, quad)
    return content_rgba.transform((ST.W, ST.H), Image.PERSPECTIVE, coeffs,
                                  resample=Image.BICUBIC)


def _camera_plus(tl, t):
    cam = IN._camera_for(tl, t)
    # deepen punches to a readable 10 % (the 5 % shipped punch was invisible on
    # the static board; with the board now warping it reads as a real dolly)
    base = Cam3D.board_distance(42.0)
    if cam.eye[2] < base * 0.985:
        depth = min(0.10, (base - cam.eye[2]) / base * 1.9)
        eye = (cam.eye[0], cam.eye[1], base * (1.0 - depth))
        cam = Cam3D(eye, (eye[0], eye[1], BOARD_Z), cam.fov)
    return cam


def frame_up_plus(tl, t: float, chrome: bool = True) -> Image.Image:
    cam = _camera_plus(tl, t)
    ch_i = next((c['index'] for c in tl.chapters if c['start'] <= t < c.get('end', 1e18)), 0)
    accent = ('brass', 'up', 'down', 'up', 'brass', 'down', 'brass', 'down', 'brass')[ch_i % 9]
    bg = room_frame(cam, accent, t)
    _easel_plus(ImageDraw.Draw(bg), cam)          # F-08: visible easel frame
    # the scene draws itself onto a TRANSPARENT canvas at 1:1, then joins the camera
    cv = ST.Canvas(Image.new('RGBA', (ST.W, ST.H), (0, 0, 0, 0)))
    card = R.card_at(tl, t)
    sc = None
    if card is not None:
        card.draw(cv, t)
    else:
        sc = R.scene_at(tl, t)
        sc.draw(cv, t)
    img = Image.alpha_composite(bg.convert('RGBA'), _warp_content(cv.frame, cam))
    d = ImageDraw.Draw(img)
    ch = getattr(card, 'ch', None) if card is not None else getattr(sc, 'ch', None)
    if ch is not None and not hasattr(ch, 'draw3d'):
        ch.__class__ = Archivist3D
        ch.z = 90.0
        ch.target_z = BOARD_Z
    if ch is not None and hasattr(ch, 'draw3d'):
        ch.t3d = t
        ch.draw3d(d, cam)
        if sc is not None:
            draw_touch_dust(d, cam, ch, t)
    if sc is not None:
        _contact_shadows(d, cam, sc, t)
    if sc is not None:
        PULSE.hook_fx(d, cam, tl, t)
    if chrome:
        if card is None and sc is not None and getattr(sc, 'plan', {}).get('kind') not in ('statement', 'end'):
            chp = next((c for c in tl.chapters if c['start'] <= t < c['end']), tl.chapters[-1])
            d.text((1848, 60), f"CHAPTER {chp['index'] + 1} / 9  ·  {chp['title']}".upper(),
                   font=ST.font('ui', 700, 40), fill=ST.PAL['ink_faint'], anchor='rs')
        run_i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
        t0_wipe = getattr(card, 'start', None) or tl.runs[run_i].start
        if card is None and sc is not None and sc.run.kind == 'end':
            _end_card_pulse(d, cam, sc, t - sc.run.start)
        out = img.convert('RGB')
        out = RU.entry_wipe(out, t - t0_wipe)
        out = RU.light_sweep(out, t)
        RU._caption(out, t)
        return out
    return img.convert('RGB')


def frame_final_plus(tl, t: float, chrome: bool = True) -> Image.Image:
    return RU._grain(PULSE.grade(frame_up_plus(tl, t, chrome)), t)


RU.frame_up = frame_up_plus
RU.frame_final = frame_final_plus

# the kit's thumbnail replaces the shipped one in the render pipeline output
import ledger_upgrade.thumbnail as _THU  # noqa: E402
_THU.build = lambda tl, path: build_thumbnail(path)


# ── TH-1: the thumbnail ──────────────────────────────────────────────────────
def build_thumbnail(path: str) -> str:
    W2, H2 = 1280, 720
    cam = Cam3D.board_shot(fov=42.0, dx=-60.0)
    bg = Image.new('RGB', (W2, H2), (16, 22, 35))
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    g = np.clip((yy / H2) * 0.5, 0, 1)[..., None]
    arr = np.array([29, 42, 61])[None, None, :] * (1 - g) + np.array([16, 22, 35])[None, None, :] * g
    dist = np.sqrt(((xx - 900) / 900) ** 2 + ((yy - 260) / 640) ** 2)
    pool = np.clip(1 - dist, 0, 1) ** 2
    arr = arr + pool[..., None] * np.array([90, 74, 34])[None, None, :]
    bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(bg)
    # floor rule
    d.line([(0, 640), (W2, 640)], fill=(201, 162, 39), width=2)
    # the character, large, right side, facing the number
    ch = Archivist3D(940, 640, 1.5, -1)
    ch.look_at(430, 300)
    ch.expression = 'aha'
    ch.mouth = 0.0
    ch.gesture(0, 'point', (500, 420), 0.0, stop=27)   # the hand points at the $20B
    for _ in range(14):                                 # settle the gesture (TAP_HIT 0.42 s)
        ch.step(1 / 30, talking=0.0)
    ch.t3d = 0.0
    ch.draw3d(d, cam)
    f = ST.font
    # kicker: three words
    d.text((70, 90), 'THE $20B MISTAKE', font=f('ui', 800, 64), fill=(233, 200, 120))
    d.line([(74, 178), (560, 178)], fill=(201, 162, 39), width=6)
    # the two numbers: small vs huge
    d.text((74, 250), '$2.0B', font=f('display', 700, 96), fill=(150, 160, 178))
    d.text((74, 366), '$20B', font=f('display', 700, 210), fill=(208, 112, 67))
    d.text((78, 596), 'gone in 48 hours', font=f('ui', 600, 44), fill=(246, 241, 227))
    bg.save(path, quality=92)
    return path


# ═══════════════════════ Phase 2 (review round 2) ════════════════════════════
import ledger.scenes as SC  # noqa: E402
import ledger_x2.core as X2C  # noqa: E402

print('ledger_plus.stage phase 2 applied (camera breathing, visible easel, principal '
      'redesign, impact ring, contact shadows, end-card pulse)')


# ── BUG-02: the frame never freezes — dolly breathing + lateral sway ─────────
_camera_plus_prev = _camera_plus


def _camera_plus2(tl, t: float):
    cam = _camera_plus_prev(tl, t)
    base = Cam3D.board_distance(42.0)
    ez = cam.eye[2]
    ez *= 1.0 + 0.012 * math.sin(2 * math.pi * 0.11 * t)      # breathing dolly
    ex = cam.eye[0] + 10.0 * math.sin(2 * math.pi * 0.07 * t)  # slow sway
    ey = cam.eye[1] + 5.0 * math.sin(2 * math.pi * 0.05 * t)
    return Cam3D((ex, ey, ez), (ex, ey, BOARD_Z), cam.fov)


_camera_plus = _camera_plus2  # frame_up_plus reads the module global


# ── F-08: the easel becomes visible (shipped frame band was darker than wall) ─
def _easel_plus(d, cam):
    corners = ((534, 210), (1810, 210), (1810, 806), (534, 806))
    pts = [cam.project((x, y, BOARD_Z))[:2] for x, y in corners]
    deep, brass, hi = PAL['brass_deep'], PAL['brass'], PAL['brass_hi']
    for ax, bx in [(0, 1), (1, 2), (2, 3), (3, 0)]:
        d.line([pts[ax], pts[bx]], fill=alpha(deep, 0.95), width=9)
    inner = [(x + (6 if x < 960 else -6), y + (6 if y < 500 else -6)) for x, y in pts]
    for ax, bx in [(0, 1), (1, 2), (2, 3), (3, 0)]:
        d.line([inner[ax], inner[bx]], fill=alpha(brass, 0.9), width=3)
    d.line([pts[0], pts[1]], fill=alpha(hi, 0.8), width=3)      # top key-light edge


# ── F-09: the Principal reads as a person seated behind the desk card ────────
X2C.draw_principal = lambda *a, **k: None        # suppress the shipped on-top blob


def _principal_room(L, px, ground, s, facing, t):
    br = math.sin(t * 1.7) * 1.6 * s
    chair_y0, chair_y1 = ground - 335 * s, ground - 40 * s
    L.rrect(px - 44 * s, chair_y0, px + 44 * s, chair_y1, 26 * s, fill='ink', a=0.9)      # chair back
    top = ground - 330 * s + br
    hy = ground - 168 * s + br * 0.3
    L.line([(px, top + 8 * s), (px, hy)], 'oxblood', width=34 * s, a=0.98)                # jacket
    L.line([(px - 24 * s, top + 30 * s), (px + 24 * s, top + 30 * s)], 'oxblood2', width=12 * s, a=0.98)
    L.circle(px + facing * 1.5 * s, top - 22 * s, 24 * s, fill='ivory3', a=0.98)          # head
    L.arc(px - 24 * s, top - 46 * s, px + 24 * s, top - 6 * s, 170, 372, 'hair', width=int(9 * s), a=0.9)
    L.line([(px - 60 * s, ground - 112 * s), (px + 66 * s, ground - 112 * s)], 'brass_deep', width=5 * s, a=0.9)
    L.rrect(px - 54 * s, ground - 108 * s, px + 60 * s, ground - 94 * s, 6, fill='ivory2', a=0.95)  # desk top
    L.rrect(px - 26 * s, ground - 106 * s, px + 6 * s, ground - 96 * s, 3, fill='ivory', a=0.95)    # paper


_prev_scene_draw_plus = SC.Scene.draw


def _scene_draw_principal_first(self, cv, t_abs: float):
    bid = self.run.beats[0]['id']
    if bid in X2C.PRINCIPAL_BEATS:
        px, psc, pf = X2C.PRINCIPAL_BEATS[bid]
        t = max(0.0, t_abs - self.run.start)
        if t >= 1.2:
            L = cv.layer()
            _principal_room(L, px, SC.GROUND, psc, pf, t)
            L.commit()                       # drawn BEFORE the cards: they occlude him
    return _prev_scene_draw_plus(self, cv, t_abs)


SC.Scene.draw = _scene_draw_principal_first


# ── F-19: the opening impact ring reads as an impact, not a PPT ellipse ──────
def _hook_fx_plus(d, cam, tl, t: float):
    i = PULSE._hook_run_index(tl)
    if i is None:
        return
    run = tl.runs[i]
    t_rel = t - run.start
    if not (1.02 <= t_rel <= 1.95):
        return
    sc = R._G.get('scenes', {}).get(i)
    if sc is None or not getattr(sc, 'els', None):
        return
    e = sc.els[0]
    x0, y0, x1, y1 = e['rect']
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - 22.0
    u = clamp01((t_rel - 1.02) / 0.7)
    if not 0.0 < u < 1.0:
        return
    span = max(x1 - x0, (y1 - y0) / 0.55) * (0.52 + 0.09 * ease_out_cubic(u))
    p = cam.project((cx, cy, BOARD_Z))
    s = p[2]
    fade = int(255 * (1 - u))
    w = max(2, int(5.5 * s))
    segs = 12
    arc_box = [p[0] - span, p[1] - span * 0.5, p[0] + span, p[1] + span * 0.5]
    for k in range(segs):
        a0 = k * (360.0 / segs)
        d.arc(arc_box, a0, a0 + 360.0 / segs * 0.62, fill=(233, 200, 120, fade), width=w)
        rad = math.radians(a0)
        r0, r1 = span * 1.05, span * 1.17 + 12 * (1 - u)
        d.line([(p[0] + math.cos(rad) * r0, p[1] + math.sin(rad) * r0 * 0.5),
                (p[0] + math.cos(rad) * r1, p[1] + math.sin(rad) * r1 * 0.5)],
               fill=(233, 200, 120, int(fade * 0.8)), width=max(2, int(3 * s)))
    if u < 0.6:
        r2 = span * 0.8
        d.ellipse([p[0] - r2, p[1] - r2 * 0.5, p[0] + r2, p[1] + r2 * 0.5],
                  outline=(201, 162, 39, int(140 * max(0.0, 1 - u * 1.6))), width=max(2, int(3 * s)))


PULSE.hook_fx = _hook_fx_plus


# ── F-20: soft contact shadows where the hand lands on the data ──────────────
def _contact_shadows(d, cam, sc, t_abs: float):
    for (et, kind) in getattr(sc, 'events', []):
        if kind != 'tap' or not (0.0 <= t_abs - et <= 0.9):
            continue
        land_t = et - 0.0
        best, bd = None, 1e9
        for e in sc.els:
            if e.get('pose') is None:
                continue
            d0 = abs((e['t'] + 0.42) - et)
            if d0 < bd:
                best, bd = e, d0
        if best is None or bd > 0.3:
            continue
        x0, y0, x1, y1 = best['rect']
        u = (t_abs - et) / 0.9
        px, py, ps, _ = cam.project((x0 + 0.28 * (x1 - x0), (y0 + y1) / 2, BOARD_Z))
        rx, ry = 64 * ps, 12 * ps
        d.ellipse([px - rx, py - ry, px + rx, py + ry], fill=(10, 14, 22, int(66 * (1 - u))))


# ── F-21: the end card keeps working (subscribe pulse loop) ──────────────────
def _end_card_pulse(d, cam, sc, t_rel: float):
    if t_rel <= 1.2:
        return
    for e in getattr(sc, 'els', []):
        if e['key'] == 'subscribe' and e['t'] <= t_rel:
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 0.9 * (t_rel - 1.2))
            grow = 6 + 12 * ease_out_cubic(pulse)
            x0, y0, x1, y1 = e['rect']
            pa = cam.project((x0 - grow, y0 - grow, BOARD_Z))
            pb = cam.project((x1 + grow, y1 + grow, BOARD_Z))
            d.rectangle([pa[0], pa[1], pb[0], pb[1]],
                        outline=(233, 200, 120, int(80 + 120 * pulse)), width=3)
