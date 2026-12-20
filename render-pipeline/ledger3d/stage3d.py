"""ledger3d.stage3d — the PRIVATE LEDGER night-bank room as real 3D geometry.

Everything here is painted with the perspective camera onto one RGBA layer that
replaces the old flat `background()`.  The data board stays on the z = 0 plane
(1:1 with the old layout, so scene code and the claim checker are untouched);
the room — wall, wainscot, ruled-ledger texture, wax-red margin, floor rules,
pendant lamp with its light cone, side pillar and the board's brass easel —
lives behind and around it at true depths, so every camera move now produces
parallax instead of a scale-only zoom.

Shading: one key light (brass pendant, up-left of the presenter) + a cool fill
from the board side.  `lambert()` returns a colour mixed toward the shade ramp;
`rim()` is the edge highlight that separates navy ink from the navy wall.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .camera3d import BOARD_Z, H, STAGE_Z, W, WALL_Z, Cam3D, _dot, _norm, _sub

# palette (same family as ledger.style.PAL; kept local so this package is standalone)
PAL = {
    'wall': (20, 28, 43), 'wall2': (29, 42, 61), 'wall3': (16, 22, 35),
    'ivory': (246, 241, 227), 'ivory2': (238, 231, 214), 'ivory3': (228, 219, 198),
    'brass': (201, 162, 39), 'brass_hi': (233, 200, 120), 'brass_deep': (143, 110, 18),
    'ink': (27, 36, 51), 'ink2': (38, 48, 63), 'ink_soft': (90, 102, 120), 'ink_faint': (140, 152, 172),
    'navy': (52, 68, 96), 'navy2': (62, 79, 108), 'navy3': (40, 52, 75), 'rim': (196, 206, 224),
    'wax': (124, 52, 44), 'floor': (24, 32, 48), 'paper_shadow': (10, 14, 22),
    'oxblood': (122, 59, 46), 'oxblood2': (92, 43, 33), 'hair': (178, 172, 160), 'skin': (246, 241, 227),
}


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def alpha(c, a):
    """RGBA from a colour (3- or 4-tuple or name) and an alpha multiplier 0..1."""
    if len(c) == 4:
        return (*c[:3], int(round(c[3] * max(0.0, min(1.0, a)))))
    return (*c, int(round(max(0.0, min(1.0, a)) * 255)))


# ── the key light ────────────────────────────────────────────────────────────
LAMP_POS = (470.0, -150.0, 110.0)              # brass pendant, in frame (panel finding)
BOARD_LIGHT = (1200.0, 300.0, -260.0)          # cool fill behind the board


def lambert(world_p, normal, base, key=LAMP_POS, k_key=0.38, k_fill=0.16):
    """Two-light lambert: brass key from the pendant, cool fill from the board.
    `normal` points TOWARD the viewer (+z) for faces we see."""
    n = _norm(normal)
    kv = _norm(_sub(key, world_p))
    fv = _norm(_sub(BOARD_LIGHT, world_p))
    dk = max(0.0, _dot(n, kv)) ** 0.8
    df = max(0.0, _dot(n, fv))
    lit = k_key * dk + k_fill * df
    warm = mix(base, (255, 226, 168), lit * 0.55)
    return mix(warm, (8, 12, 20), 0.22 * (1.0 - lit) * 0.9)


def rim_col(base):
    return mix(base, PAL['rim'], 0.55)


# ── room painting ────────────────────────────────────────────────────────────
def room_frame(cam: Cam3D, accent: str = 'brass', t: float = 0.0) -> Image.Image:
    """The full 3D background (wall + floor + lamp + easel) for one frame."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img, 'RGBA')
    _wall(d, cam)
    _floor(d, cam)
    _pillar(d, cam)
    d = _lamp_and_cone(img, d, cam, accent, t)
    _board_easel(d, cam)
    # gentle vignette (much softer than the 2D background - the 3D room already
    # has depth shading, and a hard elliptical falloff reads as a dark wedge)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.85)) ** 2 + ((yy - H / 2) / (H * 0.90)) ** 2)
    vig = np.clip(1 - 0.30 * np.clip(r - 0.62, 0, 1) ** 1.7, 0.72, 1)
    arr = np.asarray(img.convert('RGB')).astype(np.float32) * vig[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


def _poly(d, cam, pts, fill=None, outline=None, width=2, a=1.0):
    pr = [cam.project(p)[:2] for p in pts]
    d.polygon(pr, fill=alpha(fill, a) if fill else None,
              outline=alpha(outline, a) if outline else None)


def _seg(d, cam, p0, p1, color, width=3.0, a=1.0):
    s0, s1 = cam.project(p0), cam.project(p1)
    w = max(1, int(round(width * (s0[2] + s1[2]) / 2)))
    d.line([s0[0], s0[1], s1[0], s1[1]], fill=alpha(color, a), width=w)


def _wall(d, cam):
    """Back wall with panel seams, ruled-ledger texture and the wax margin."""
    z = WALL_Z
    x0, x1, y0, y1 = -500.0, 2420.0, -260.0, 812.0
    base = lambert((960, 300, z), (0, 0, 1), PAL['wall2'], k_key=0.10, k_fill=0.20)
    _poly(d, cam, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], fill=base)
    # panel seams every 420 units (parallax anchors)
    for x in range(-500, 2421, 420):
        _seg(d, cam, (x, y0, z), (x, y1, z), mix(base, PAL['wall3'], 0.5), 3.0, 0.75)
    # ruled-ledger texture: faint horizontal rules
    for y in range(236, 800, 62):
        _seg(d, cam, (x0, y + 0.0, z), (x1, y + 0.0, z), mix(base, PAL['wall3'], 0.65), 2.0, 0.55)
    # the wax-red margin line, left of the board
    _seg(d, cam, (500, 240, z), (500, 800, z), PAL['wax'], 3.0, 0.8)
    # wainscot rail and skirting
    _seg(d, cam, (x0, 640, z), (x1, 640, z), mix(base, PAL['brass_deep'], 0.30), 4.0, 0.55)
    _seg(d, cam, (x0, 800, z), (x1, 800, z), mix(base, PAL['wall3'], 0.8), 6.0, 0.9)


def _floor(d, cam):
    """Desk floor: perspective ledger rules running into depth + front edge."""
    y = 812.0
    x0, x1 = -500.0, 2420.0
    base = mix(PAL['floor'], PAL['wall2'], 0.35)
    # the near edge must stay IN FRONT of the camera (a vertex behind the eye
    # projects to a huge degenerate polygon that smears across the frame)
    zn, zf = WALL_Z + 2.0, min(1500.0, cam.eye[2] - 150.0)
    _poly(d, cam, [(x0, y, zn), (x1, y, zn), (x1, y, zf), (x0, y, zf)], fill=base)
    # rules perpendicular to the wall (they converge with perspective)
    for x in range(-500, 2421, 240):
        _seg(d, cam, (x, y, zn), (x, y, zf), mix(base, PAL['wall3'], 0.5), 2.5, 0.8)
    # long ledger lines at fixed depths (they recede and compress — free parallax)
    for z in (-420, -240, -60, STAGE_Z + 220, min(STAGE_Z + 480, cam.eye[2] - 160.0)):
        _seg(d, cam, (x0, y, z), (x1, y, z), mix(base, PAL['wall3'], 0.7), 3.0, 0.9)
    # brass foot rail under the presenter's mark
    _seg(d, cam, (120, y, STAGE_Z), (560, y, STAGE_Z), mix(PAL['brass_deep'], base, 0.25), 5.0, 0.8)


def _pillar(d, cam):
    """Left pillar: a box at true depth — the strongest parallax anchor."""
    x0, x1 = -80.0, 70.0
    z0, z1 = -80.0, -420.0
    top, bot = -260.0, 812.0
    face = lambert(((x0 + x1) / 2, 300, z0), (0, 0, 1), PAL['wall2'], k_key=0.18)
    side = lambert((x1, 300, (z0 + z1) / 2), (1, 0, 0), PAL['wall'], k_key=0.30)
    _poly(d, cam, [(x0, top, z0), (x1, top, z0), (x1, bot, z0), (x0, bot, z0)], fill=face)
    _poly(d, cam, [(x1, top, z0), (x1, top, z1), (x1, bot, z1), (x1, bot, z0)], fill=mix(side, PAL['wall3'], 0.3))
    _seg(d, cam, (x1, top, z0), (x1, bot, z0), rim_col(PAL['wall']), 3.0, 0.6)


def _lamp_and_cone(img, d, cam, accent, t=0.0):
    """Brass pendant + a low-alpha light cone down to the presenter's pool.
    Returns a draw handle rebound to the composited image (glow needs alpha)."""
    lx, ly, lz = LAMP_POS
    # cord
    _seg(d, cam, (lx, ly, lz), (lx, ly - 320, lz), mix(PAL['ink'], PAL['wall'], 0.4), 3.0, 0.9)
    # shade: two projected circles (near rim brighter)
    r0, r1 = 46.0, 62.0
    for rr, col, aa in ((r1, PAL['brass_deep'], 0.9), (r0, PAL['brass'], 1.0)):
        pts = []
        for i in range(20):
            a = i / 19 * 2 * math.pi
            pts.append(cam.project((lx + math.cos(a) * rr, ly + math.sin(a) * rr * 0.42, lz))[:2])
        d.polygon(pts, fill=alpha(col, aa))
    # bulb glow (alpha-composited)
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gx, gy, gs, _ = cam.project((lx, ly + 10, lz))
    gr = 26 * gs
    gd.ellipse([gx - gr, gy - gr * 0.7, gx + gr, gy + gr * 0.7], fill=alpha(PAL['brass_hi'], 0.5))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img, 'RGBA')
    # light cone: stacked quads lamp -> floor pool, blended on an RGBA overlay
    # (direct alpha inks are unreliable on an RGB canvas, so composite the layer)
    pool_cx = lx + 40 + math.sin(t * 0.7) * 12.0   # sway: the pool breathes (B2)
    pool_cy, pool_z = 812.0, STAGE_Z + 60.0
    cone = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cone)
    for i in range(9):
        u0, u1 = i / 9, (i + 1) / 9
        y0 = ly + (812 - ly) * u0
        y1 = ly + (812 - ly) * u1
        w0, w1 = 110 + 360 * u0, 110 + 360 * u1
        z0 = lz + (pool_z - lz) * u0
        z1 = lz + (pool_z - lz) * u1
        _poly(cd, cam, [(pool_cx - w0, y0, z0), (pool_cx + w0, y0, z0),
                        (pool_cx + w1, y1, z1), (pool_cx - w1, y1, z1)],
              fill=alpha(PAL['brass_hi'], 0.08 * (1.0 - u0 * 0.55)))
    img = Image.alpha_composite(img, cone)
    d = ImageDraw.Draw(img, 'RGBA')
    # pool on the floor
    pr = []
    for i in range(26):
        a = i / 25 * 2 * math.pi
        pr.append(cam.project((pool_cx + math.cos(a) * 420, pool_cy + math.sin(a) * 64, pool_z))[:2])
    d.polygon(pr, fill=alpha(PAL['brass_hi'], 0.10))
    return d


def _board_easel(d, cam):
    """Brass frame + easel legs so the data board reads as a physical object."""
    fx0, fy0, fx1, fy1 = 534.0, 210.0, 1810.0, 806.0
    z = BOARD_Z - 6.0
    depth = 26.0
    face = mix(lambert((960, 500, z), (0, 0, 1), PAL['brass_deep'], k_key=0.30, k_fill=0.12), PAL['brass'], 0.55)
    # frame face (the glass sits inside it)
    for (a0, b0, a1, b1) in ((fx0, fy0, fx1, fy0 + 26), (fx0, fy1 - 26, fx1, fy1),
                             (fx0, fy0, fx0 + 26, fy1), (fx1 - 26, fy0, fx1, fy1)):
        _poly(d, cam, [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)], fill=face)
        _seg(d, cam, (a0, b0, z), (a1, b1, z), rim_col(PAL['brass_deep']), 1.5, 0.35)
    # inner hairline
    for (a0, b0, a1, b1) in ((fx0 + 26, fy0 + 26, fx1 - 26, fy0 + 26),
                             (fx0 + 26, fy1 - 26, fx1 - 26, fy1 - 26),
                             (fx0 + 26, fy0 + 26, fx0 + 26, fy1 - 26),
                             (fx1 - 26, fy0 + 26, fx1 - 26, fy1 - 26)):
        _seg(d, cam, (a0, b0, z), (a1, b1, z), mix(PAL['brass'], PAL['ink'], 0.4), 2.0, 0.7)
    # easel legs: from the board's bottom back toward the wall, landing on the floor
    for lx in (620.0, 1724.0):
        _seg(d, cam, (lx, 800.0, z), (lx + 30, 812.0, z - 210), mix(PAL['ink'], PAL['wall'], 0.35), 8.0, 0.95)
        _seg(d, cam, (lx + 30, 812.0, z - 210), (lx + 30, 800.0, z - 214), PAL['paper_shadow'], 9.0, 0.5)
    # centre strut
    _seg(d, cam, (1172.0, 804.0, z), (1172.0, 812.0, z - 150), mix(PAL['ink'], PAL['wall'], 0.35), 7.0, 0.9)
