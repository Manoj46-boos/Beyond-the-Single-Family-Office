"""Style system for "The Private Ledger" films (Pillow + numpy only).

Everything a scene draws goes through one Canvas:
  * vector shapes are drawn on a 2x supersampled layer and reduced (anti-aliased edges),
  * text is drawn at 1x on top of that layer (no blurry type),
  * every element CLAIMS its rectangle, so the layout resolver can prove that nothing
    overlaps anything else, nothing enters the caption band and nothing leaves the safe area.

Type scale at 1080p (px): statement 118, headline 84, number 200, value 96, title 64,
label 48, caption 48, source 40.  Nothing a viewer must read is drawn below 40 px.
"""
from __future__ import annotations

import json
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
SS = 2                      # supersampling for vector shapes
SAFE = (72, 48, 1848, 1032)  # nothing may leave this box (x0, y0, x1, y1)
CAPTION_BAND = (840, 1012)   # reserved for captions only: no scene element may enter
SOURCE_Y = 826               # baseline of the source line (sits just above the caption band)
MARGIN = 96

PAL = {
    'wall': (20, 28, 43), 'wall2': (29, 42, 61), 'wall3': (16, 22, 35),
    'ivory': (246, 241, 227), 'ivory2': (238, 231, 214), 'ivory3': (228, 219, 198),
    'brass': (201, 162, 39), 'brass_hi': (233, 200, 120), 'brass_deep': (143, 110, 18),
    'ink': (27, 36, 51), 'ink2': (38, 48, 63), 'ink_soft': (90, 102, 120), 'ink_faint': (112, 122, 140),
    'navy': (52, 68, 96), 'navy2': (62, 79, 108), 'navy3': (40, 52, 75), 'rim': (196, 206, 224),
    'up': (63, 175, 142), 'up_hi': (82, 201, 164), 'up_deep': (36, 122, 96),
    'down': (208, 112, 67), 'down_hi': (229, 138, 94), 'down_deep': (160, 78, 40),
    'muted': (199, 206, 219), 'paper_shadow': (10, 14, 22), 'oxblood': (122, 59, 46), 'oxblood2': (92, 43, 33),
    'hair': (178, 172, 160), 'skin': (246, 241, 227),
}
TONE = {'up': ('up', 'up_hi'), 'down': ('down', 'down_hi'), 'gold': ('brass', 'brass_hi'), 'neutral': ('muted', 'ivory')}

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
FONT_FILES = {
    ('display', 400): 'Playfair-400.ttf', ('display', 600): 'Playfair-600.ttf', ('display', 700): 'Playfair-700.ttf',
    ('ui', 400): 'Manrope-400.ttf', ('ui', 500): 'Manrope-500.ttf', ('ui', 600): 'Manrope-600.ttf',
    ('ui', 700): 'Manrope-700.ttf', ('ui', 800): 'Manrope-800.ttf',
}
LABEL_FLOOR = 40


def hx(color: str | tuple) -> tuple:
    """'#RRGGBB' or (r, g, b) or a palette name -> (r, g, b)."""
    if isinstance(color, str):
        if color in PAL:
            return PAL[color]
        c = color.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(color)


def mix(a, b, t: float) -> tuple:
    a, b = hx(a), hx(b)
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def alpha(color, a: float) -> tuple:
    """RGBA from a palette colour and an alpha 0..1."""
    return (*hx(color), int(round(max(0.0, min(1.0, a)) * 255)))


@lru_cache(maxsize=512)
def font(family: str, weight: int, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONT_DIR, FONT_FILES[(family, weight)]), int(size))


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 3 * x * x - 2 * x * x * x


def ease_out_back(x: float, s: float = 1.4) -> float:
    x = max(0.0, min(1.0, x))
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ramp(t: float, start: float, dur: float = 0.5) -> float:
    """0 before start, 1 after start+dur, eased in between."""
    return ease_out_cubic(clamp01((t - start) / max(1e-6, dur)))


def pulse(t: float, start: float, dur: float = 0.5) -> float:
    """0 -> 1 -> 0 around an event."""
    u = (t - start) / dur
    if u <= 0 or u >= 1:
        return 0.0
    return math.sin(math.pi * u)


def text_width(text: str, f: ImageFont.FreeTypeFont) -> float:
    return f.getlength(text)


def wrap(text: str, f: ImageFont.FreeTypeFont, max_w: float, max_lines: int | None = None) -> list[str]:
    """Greedy word wrap by measured width."""
    words, lines, cur = text.split(), [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if cur and text_width(trial, f) > max_w:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    if cur:
        lines.append(cur)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while text_width(last + '…', f) > max_w and last:
            last = last[:-1]
        lines[-1] = last.rstrip(' ,;:-') + '…'
    return lines


def fit_size(text: str, family: str, weight: int, size: int, max_w: float, floor: int = LABEL_FLOOR) -> tuple[int, list[str]]:
    """Shrink the size until one line fits; if the floor is reached, wrap instead."""
    s = size
    while s > floor and text_width(text, font(family, weight, s)) > max_w:
        s -= 2
    if text_width(text, font(family, weight, s)) <= max_w:
        return s, [text]
    s = size
    while s > floor and len(wrap(text, font(family, weight, s), max_w)) > 2:
        s -= 2
    return s, wrap(text, font(family, weight, s), max_w, 2)


class Violation(Exception):
    pass


class Layer:
    """One supersampled vector layer plus the text ops that belong on top of it."""

    def __init__(self, canvas: 'Canvas'):
        self.canvas = canvas
        self.img = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.text_ops: list[tuple] = []
        self.bb: list[float] | None = None      # 1x bounding box of everything drawn (commit crops to it)

    def _bb(self, x0: float, y0: float, x1: float, y1: float, pad: float = 0.0):
        b = self.canvas.cam_scale
        if self.bb is None:
            self.bb = [x0 - pad, y0 - pad, x1 + pad, y1 + pad]
        else:
            self.bb = [min(self.bb[0], x0 - pad), min(self.bb[1], y0 - pad), max(self.bb[2], x1 + pad), max(self.bb[3], y1 + pad)]
        self.bb[0] -= pad * b; self.bb[1] -= pad * b

    # -- transforms -------------------------------------------------------
    def P(self, x: float, y: float) -> tuple[float, float]:
        sx, sy = self.canvas.cam(x, y)
        return sx * SS, sy * SS

    # -- vector primitives (1x coordinates in) ----------------------------
    def line(self, pts, color, width: float = 4.0, a: float = 1.0):
        cam_s = self.canvas.cam_scale
        p = [self.P(x, y) for x, y in pts]
        self._bb(min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts), width / 2 + 4)
        self.d.line(p, fill=alpha(color, a), width=max(1, int(round(width * cam_s * SS))), joint='curve')
        r = width * cam_s * SS / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=alpha(color, a))

    def circle(self, x: float, y: float, r: float, fill=None, outline=None, width: float = 3.0, a: float = 1.0):
        self._bb(x - r, y - r, x + r, y + r, width + 2)
        cx, cy = self.P(x, y)
        rr = r * self.canvas.cam_scale * SS
        self.d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                       fill=alpha(fill, a) if fill else None,
                       outline=alpha(outline, a) if outline else None,
                       width=max(1, int(round(width * self.canvas.cam_scale * SS))) if outline else 0)

    def ellipse(self, x0: float, y0: float, x1: float, y1: float, fill=None, outline=None, width: float = 3.0, a: float = 1.0):
        self._bb(x0, y0, x1, y1, width + 2)
        p0, p1 = self.P(x0, y0), self.P(x1, y1)
        k = self.canvas.cam_scale * SS
        self.d.ellipse([p0[0], p0[1], p1[0], p1[1]],
                       fill=alpha(fill, a) if fill else None,
                       outline=alpha(outline, a) if outline else None,
                       width=max(1, int(round(width * k))) if outline else 0)

    def rect(self, x0: float, y0: float, x1: float, y1: float, fill=None, outline=None, width: float = 3.0, a: float = 1.0):
        self.rrect(x0, y0, x1, y1, 0, fill, outline, width, a)

    def rrect(self, x0: float, y0: float, x1: float, y1: float, r: float, fill=None, outline=None, width: float = 3.0, a: float = 1.0):
        self._bb(x0, y0, x1, y1, width + 2)
        p0, p1 = self.P(x0, y0), self.P(x1, y1)
        k = self.canvas.cam_scale * SS
        rr = max(0.0, min(r * k, (p1[0] - p0[0]) / 2, (p1[1] - p0[1]) / 2))
        self.d.rounded_rectangle([p0[0], p0[1], p1[0], p1[1]], radius=rr,
                                 fill=alpha(fill, a) if fill else None,
                                 outline=alpha(outline, a) if outline else None,
                                 width=max(1, int(round(width * k))) if outline else 0)

    def poly(self, pts, fill=None, outline=None, width: float = 3.0, a: float = 1.0):
        self._bb(min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts), width + 2)
        p = [self.P(x, y) for x, y in pts]
        self.d.polygon(p, fill=alpha(fill, a) if fill else None, outline=alpha(outline, a) if outline else None)
        if outline:
            self.d.line(p + [p[0]], fill=alpha(outline, a), width=max(1, int(round(width * self.canvas.cam_scale * SS))), joint='curve')

    def arc(self, x0: float, y0: float, x1: float, y1: float, start: float, end: float, color, width: float = 3.0, a: float = 1.0):
        self._bb(x0, y0, x1, y1, width + 2)
        p0, p1 = self.P(x0, y0), self.P(x1, y1)
        self.d.arc([p0[0], p0[1], p1[0], p1[1]], start, end, fill=alpha(color, a), width=max(1, int(round(width * self.canvas.cam_scale * SS))))

    # -- text (queued, drawn at 1x when the layer is committed) -----------
    def text(self, x: float, y: float, s: str, family: str, weight: int, size: int, color, anchor: str = 'ls',
             a: float = 1.0, max_w: float | None = None, claim: bool = True, key: str | None = None, shadow: bool = False):
        f = font(family, weight, size)
        if max_w is not None:
            while text_width(s, f) > max_w and size > LABEL_FLOOR:
                size -= 2
                f = font(family, weight, size)
        sx, sy = self.canvas.cam(x, y)
        self.text_ops.append((sx, sy, s, f, color, anchor, a, shadow))
        if claim:
            self.claim_text(x, y, s, f, anchor, key)
        return size

    def claim_text(self, x: float, y: float, s: str, f, anchor: str, key: str | None = None):
        l, t, r, b = f.getbbox(s, anchor=anchor)
        self.canvas.claim(key or f'text:{s[:18]}', (x + l, y + t, x + r, y + b))

    def commit(self):
        """Reduce the vector layer and composite it with its text onto the frame."""
        if self.bb is None:
            small = self.img.reduce(SS)
            self.canvas.frame.alpha_composite(small)
        else:
            x0 = max(0, int(self.bb[0]) - 2); y0 = max(0, int(self.bb[1]) - 2)
            x1 = min(W, int(self.bb[2]) + 3); y1 = min(H, int(self.bb[3]) + 3)
            if x1 <= x0 or y1 <= y0:
                return
            crop = self.img.crop((x0 * SS, y0 * SS, x1 * SS, y1 * SS)).reduce(SS)
            self.canvas.frame.alpha_composite(crop, dest=(x0, y0))
        if self.text_ops:
            d = ImageDraw.Draw(self.canvas.frame)
            for (x, y, s, f, color, anchor, a, shadow) in self.text_ops:
                if shadow:
                    d.text((x - 1, y + 3), s, font=f, fill=alpha('paper_shadow', 0.28 * a), anchor=anchor)
                d.text((x, y), s, font=f, fill=alpha(color, a) if not (isinstance(color, tuple) and len(color) == 4) else color, anchor=anchor)
            self.text_ops = []


class _Group:
    """`with canvas.group('card', rect): ...`"""

    def __init__(self, canvas: 'Canvas'):
        self.canvas = canvas

    def __enter__(self):
        return self.canvas

    def __exit__(self, *exc):
        self.canvas.stack.pop()
        return False


class Canvas:
    """One frame: cached background + ordered layers + the occupancy log."""

    def __init__(self, background: Image.Image, cam=(1.0, 0.0, 0.0)):
        self.frame = background.copy().convert('RGBA')
        self.cam_scale, self.cam_dx, self.cam_dy = cam
        self.claims: list[tuple[str, tuple]] = []
        self.stack: list[tuple[str, tuple]] = []       # open containers (plate > card > text)
        self.strict = False
        self.violations: list[str] = []

    def group(self, key: str, rect: tuple, allow_caption: bool = False, allow_edge: bool = False):
        """Open a container (plate, card, row): it claims its rect once; its children are checked
        against each other and against the container's bounds, not against the container itself."""
        self.claim(key, rect, allow_caption, allow_edge)
        self.stack.append((key, rect))
        return _Group(self)

    def container(self, key: str, rect: tuple):
        """Open a container that is already on the claim log (a card the scene has just drawn):
        its children are bounded by it and checked against each other, not against the card itself."""
        self.stack.append((key, rect))
        return _Group(self)

    def cam(self, x: float, y: float) -> tuple[float, float]:
        return 960 + (x - 960) * self.cam_scale + self.cam_dx, 540 + (y - 540) * self.cam_scale + self.cam_dy

    def layer(self) -> Layer:
        return Layer(self)

    def claim(self, key: str, rect: tuple, allow_caption: bool = False, allow_edge: bool = False):
        x0, y0, x1, y1 = rect
        sx0, sy0 = self.cam(x0, y0)
        sx1, sy1 = self.cam(x1, y1)
        if not allow_edge and (sx0 < SAFE[0] - 2 or sy0 < SAFE[1] - 2 or sx1 > SAFE[2] + 2 or sy1 > SAFE[3] + 2):
            self._violate(f'{key}: leaves the safe area ({sx0:.0f},{sy0:.0f},{sx1:.0f},{sy1:.0f})')
        if not allow_caption and sy1 > CAPTION_BAND[0] and sy0 < CAPTION_BAND[1]:
            self._violate(f'{key}: enters the caption band (y {sy0:.0f}-{sy1:.0f})')
        ancestors = {k for k, _ in self.stack}
        if self.stack:
            ck, (cx0, cy0, cx1, cy1) = self.stack[-1]
            if x0 < cx0 - 2 or y0 < cy0 - 2 or x1 > cx1 + 2 or y1 > cy1 + 2:
                self._violate(f'{key}: leaves its container {ck} by '
                              f'{max(cx0 - x0, x1 - cx1):.0f}/{max(cy0 - y0, y1 - cy1):.0f} px')
        for k, (ox0, oy0, ox1, oy1) in self.claims:
            if k in ancestors:
                continue
            sox0, soy0 = self.cam(ox0, oy0)
            sox1, soy1 = self.cam(ox1, oy1)
            w = min(sx1, sox1) - max(sx0, sox0)
            h = min(sy1, soy1) - max(sy0, soy0)
            if w > 4 and h > 4:
                self._violate(f'{key}: overlaps {k} by {w:.0f}x{h:.0f} px')
        self.claims.append((key, rect))

    def _violate(self, msg: str):
        if self.strict:
            raise Violation(msg)
        self.violations.append(msg)

    def rgb(self) -> Image.Image:
        return self.frame.convert('RGB')


# ── backgrounds ─────────────────────────────────────────────────────────────
_bg_cache: dict = {}


def background(tone: str = 'neutral', spotlight: tuple | None = None, accent: str = 'brass') -> Image.Image:
    """Static navy wall with a soft lamp pool and a vignette (cached per tone/spotlight/accent).
    A-08: the lamp pool takes the chapter accent so every chapter has its own light."""
    key = (tone, spotlight, accent)
    if key in _bg_cache:
        return _bg_cache[key]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array(PAL['wall2'], dtype=np.float32)
    dark = np.array(PAL['wall3'], dtype=np.float32)
    g = np.clip((yy / H) * 0.55, 0, 1)[..., None]
    img = base * (1 - g) + dark * g
    sx, sy = spotlight if spotlight else (W * 0.5, H * 0.36)
    dist = np.sqrt(((xx - sx) / (W * 0.62)) ** 2 + ((yy - sy) / (H * 0.70)) ** 2)
    pool = np.clip(1 - dist, 0, 1) ** 2
    tint = np.array(PAL['wall'], dtype=np.float32) * 0.35 + np.array(PAL.get(accent, PAL['brass']), dtype=np.float32) * 0.10
    img = img + pool[..., None] * tint[None, None, :]
    r = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.74)) ** 2)
    vig = np.clip(1 - 0.55 * np.clip(r - 0.55, 0, 1) ** 1.6, 0.35, 1)
    img = img * vig[..., None]
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    _bg_cache[key] = out
    return out


def grain_overlay(seed: int = 7) -> Image.Image:
    """Fine static grain (alpha overlay), cached."""
    if 'grain' in _bg_cache:
        return _bg_cache['grain']
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 7.4, (H // 2, W // 2)).astype(np.float32)   # H3: visible texture at feed size
    n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)[:H, :W]
    a = np.clip(np.abs(n) * 9, 0, 46).astype(np.uint8)
    rgb = np.where(n[..., None] > 0, 255, 0).astype(np.uint8) * np.ones((1, 1, 3), dtype=np.uint8)
    out = Image.fromarray(np.dstack([rgb, a]), 'RGBA')
    _bg_cache['grain'] = out
    return out


def save_violations(path: str, all_violations: list[str]):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(all_violations, f, indent=1, ensure_ascii=False)


def fmt_money(v: float) -> str:
    if v >= 1e9:
        return f'${v / 1e9:.1f}B'
    if v >= 1e6:
        return f'${v / 1e6:.1f}M'
    return f'${v:,.0f}'
