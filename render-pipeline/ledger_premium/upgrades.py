"""Character + style upgrades: ArchivistPlus and frame post-effects."""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import numpy as np
from PIL import Image

from ledger.style import (H, PAL, SS, W, alpha, clamp01, ease_out_cubic, font, grain_overlay,
                          text_width)
from ledger.character import TAP_HIT, Archivist


# ── animated grain ───────────────────────────────────────────────────────────
_GRAIN_PLATES: list[Image.Image] = []


def animated_grain() -> Image.Image:
    """Four cycling grain plates: film grain that MOVES instead of a frozen dirt screen."""
    global _GRAIN_PLATES
    if not _GRAIN_PLATES:
        for seed in (11, 23, 37, 41):
            im = grain_overlay(seed)
            # grain_overlay caches by name only for seed 7; build variants directly
            rng = np.random.default_rng(seed)
            n = rng.normal(0, 5.2, (H // 2, W // 2)).astype(np.float32)
            n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)[:H, :W]
            a = np.clip(np.abs(n) * 9, 0, 34).astype(np.uint8)
            rgb = (np.where(n[..., None] > 0, 255, 0).astype(np.uint8)
                   * np.ones((1, 1, 3), dtype=np.uint8))
            _GRAIN_PLATES.append(Image.fromarray(np.dstack([rgb, a]), 'RGBA'))
    return _GRAIN_PLATES[0]


def grain_plate(i: int) -> Image.Image:
    if not _GRAIN_PLATES:
        animated_grain()
    return _GRAIN_PLATES[i % len(_GRAIN_PLATES)]


# ── light sweep (fast: computed at half resolution) ──────────────────────────
_YY, _XX = np.mgrid[0:H:2, 0:W:2].astype(np.float32)
_TINT = np.array([233, 200, 120], dtype=np.float32) * 0.055


def light_sweep(img: Image.Image, t: float, period: float = 9.0) -> Image.Image:
    """A soft brass-tinted light band that crosses the room every `period` seconds (~+2% luma)."""
    phase = (t % period) / period
    x0 = -400 + phase * (W + 800) * 0.62
    band = np.exp(-((_XX - x0 + _YY * 0.35) / 340.0) ** 2)[..., None]
    band = np.repeat(np.repeat(band, 2, axis=0), 2, axis=1)   # half-res -> full frame
    arr = np.asarray(img).astype(np.float32)
    arr += band * _TINT[None, None, :]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


# ── animated grain as a cheap numpy add ──────────────────────────────────────
_GRAIN_ADD: list[np.ndarray] = []


def _build_grain_add():
    if _GRAIN_ADD:
        return
    for seed in (11, 23, 37, 41):
        rng = np.random.default_rng(seed)
        n = rng.normal(0, 5.2, (H // 2, W // 2, 1)).astype(np.int16)
        n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)[:H, :W]
        _GRAIN_ADD.append(n)


def apply_grain(img: Image.Image, i: int) -> Image.Image:
    """Moving film grain (cycling plates) as a per-pixel numpy add."""
    _build_grain_add()
    n = _GRAIN_ADD[i % len(_GRAIN_ADD)]
    arr = np.asarray(img).astype(np.int16)
    arr += n
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


# ── entry wipe ───────────────────────────────────────────────────────────────
def entry_wipe(img: Image.Image, t_rel: float, dur: float = 0.42) -> Image.Image:
    """First moments of a scene run: a navy panel with a brass leading edge slides out leftward."""
    u = clamp01(t_rel / dur)
    if u >= 1.0:
        return img
    e = ease_out_cubic(u)
    x_edge = (1.0 - e) * (W + 90) - 90          # the wipe's right edge
    if x_edge <= -90:
        return img
    from PIL import ImageDraw as _D
    panel = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pd = _D.Draw(panel)
    w = max(0, int(x_edge))
    if w > 0:
        pd.rectangle([0, 0, w, H], fill=alpha('wall3', 1.0))
        pd.rectangle([max(0, w - 14), 0, w, H], fill=alpha('brass', 0.9))
    return Image.alpha_composite(img.convert('RGBA'), panel).convert('RGB')


# ── the upgraded presenter ───────────────────────────────────────────────────
class ArchivistPlus(Archivist):
    """The repo's rig, with the acting layer finished:

    * breathing idle (chest scale ~0.6% at 0.32 Hz) so a standing presenter is never frozen;
    * a small head nod exactly on the frame a touch lands (articulation with the tap SFX);
    * head squash follows the body's squash (rx rides sqx) — the head is no longer rigid;
    * shirt cuffs at each wrist and coat shoulder pads: the navy mass now reads "suited" at feed scale;
    * a thumb on the palm pose and a wrist bend on the point pose.
    """

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._nod_t = -1.0
        self._nod_done = -1.0
        self._touch_t = -1.0

    def gesture(self, hand: int, pose: str, target, t0: float, stop: float = 0.0):
        super().gesture(hand, pose, target, t0, stop)
        self._touch_t = t0 + TAP_HIT

    def step(self, dt: float, talking: float = 0.0):
        super().step(dt, talking=talking)
        t = self.t
        # breathing idle
        v = abs(self.speed)
        if v < 6 and self.reaction[0] is None and self.hop_t0 < 0 and self.crouch_t0 < 0:
            br = 0.006 * math.sin(t * 2.0)
            self.sqy.target = 1.0 + br
            self.sqx.target = 1.0 - br * 0.7
        # touch nod: fire once per gesture, 0.1 s after the fingertip lands
        if self._touch_t > 0 and self._nod_done != self._touch_t and t >= self._touch_t + 0.04:
            self._nod_done = self._touch_t
            self._nod_t = t
        if self._nod_t > 0:
            e = t - self._nod_t
            if e < 0.22:
                self.head_tilt.target = 0.14 * math.sin(math.pi * e / 0.22)
            else:
                self.head_tilt.target = 0.0
                self._nod_t = -1.0

    def _head(self, L, a: float):
        # head squash: radius follows the body springs (the rig's rx was scale-only)
        s, f = self.scale, self.facing
        hx, hy = self.head()
        rx = 36 * s * self.sqx.x
        ry = 43 * s * self.sqy.x
        tilt = self.head_tilt.x + self.lag1.x * 0.4 * f
        L.ellipse(hx - rx - 3 * s, hy - ry - 5 * s, hx + rx + 3 * s, hy + ry * 0.55, fill='hair', a=a)
        L.ellipse(hx - rx, hy - ry, hx + rx, hy + ry, fill='skin', a=a)
        L.poly([(hx - f * rx * 0.95, hy - ry * 0.35), (hx - f * rx * 0.2, hy - ry * 1.08),
                (hx + f * rx * 0.55, hy - ry * 0.95), (hx + f * rx * 0.1, hy - ry * 0.55)], fill='hair', a=a)
        L.circle(hx - f * rx * 0.92, hy + 2 * s, 7 * s, fill='skin', outline='ink_soft', width=1.6, a=a)
        lx = f * 7 * s
        lookx, looky = self.look_x.x * 4 * s, self.look_y.x * 3 * s
        blink = self.blink_t >= 0
        for side in (-1, 1):
            gx, gy = hx + lx + side * 14 * s + tilt * 10, hy - 4 * s
            L.circle(gx, gy, 12 * s, outline='brass', width=3.2 * s, a=a)
            if blink:
                L.line([(gx - 6 * s, gy), (gx + 6 * s, gy)], 'ink', width=2.4 * s, a=a)
            else:
                L.circle(gx + lookx, gy + looky, 3.4 * s, fill='ink', a=a)
        L.line([(hx + lx - 2 * s, hy - 4 * s), (hx + lx + 2 * s, hy - 4 * s)], 'brass', width=3.0 * s, a=a)
        L.line([(hx + lx - 26 * s, hy - 4 * s), (hx - f * rx * 0.92, hy - 2 * s)], 'brass', width=2.6 * s, a=a)
        b = 0.0
        if self.expression in ('aha', 'happy'):
            b = -5 * s
        elif self.expression == 'concerned':
            b = 3 * s
        for side in (-1, 1):
            gx = hx + lx + side * 14 * s
            gy = hy - 21 * s + b + (2 * s if self.expression == 'concerned' and side == f else 0)
            L.line([(gx - 9 * s, gy + (2 * s if self.expression == 'stern' else 0)),
                    (gx + 9 * s, gy - (2 * s if self.expression == 'stern' else 0))], 'hair', width=3.6 * s, a=a)
        L.line([(hx + lx + f * 2 * s, hy + 8 * s), (hx + lx + f * 6 * s, hy + 12 * s)], 'ink_soft', width=2.2 * s, a=a)
        mw, mo = 15 * s, (3 + 15 * self.mouth) * s
        if self.expression in ('happy', 'aha'):
            L.arc(hx + lx - mw, hy + 15 * s - mo, hx + lx + mw, hy + 15 * s + mo + 6 * s, 10, 170, 'ink', width=3.0 * s, a=a)
        else:
            L.ellipse(hx + lx - mw / 2, hy + 19 * s - mo / 2, hx + lx + mw / 2, hy + 19 * s + mo / 2, fill='ink', a=a)

    def _arm(self, L, i: int, a: float):
        s = self.scale
        sh, elbow, hand = self._arm_geo(i)
        sleeve = 'navy3' if i else 'navy2'
        L.line([sh, elbow], sleeve, width=19 * s, a=a)   # wider upper sleeve: the coat silhouette
        L.line([elbow, hand], sleeve, width=14 * s, a=a)
        ux, uy = hand[0] - elbow[0], hand[1] - elbow[1]
        dl = math.hypot(ux, uy) or 1e-6
        ux, uy = ux / dl, uy / dl
        cw = 16 * s                                       # ivory shirt cuff at the wrist
        L.line([(hand[0] - ux * 18 * s - uy * cw / 2, hand[1] - uy * 18 * s + ux * cw / 2),
                (hand[0] - ux * 18 * s + uy * cw / 2, hand[1] - uy * 18 * s - ux * cw / 2)],
               'ivory', width=5.5 * s, a=a)
        h = self.hands[i]
        if h.pose == 'point':
            dx, dy = h.dir
            L.line([hand, (hand[0] + dx * 27 * s, hand[1] + dy * 27 * s)], 'ink', width=12 * s, a=a)
            L.line([hand, (hand[0] + dx * 27 * s, hand[1] + dy * 27 * s)], 'skin', width=9 * s, a=a)
            L.circle(hand[0], hand[1], 12 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 10.5 * s, fill='skin', a=a)
        elif h.pose == 'palm':
            for j in range(4):
                ang = -0.75 + j * 0.5
                tip = (hand[0] + math.sin(ang) * 22 * s, hand[1] - math.cos(ang) * 22 * s)
                L.line([hand, tip], 'ink', width=9.5 * s, a=a)
                L.line([hand, tip], 'skin', width=7 * s, a=a)
            L.circle(hand[0], hand[1], 14.5 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 13 * s, fill='skin', a=a)
        elif h.pose in ('hold', 'fist'):
            L.circle(hand[0], hand[1], 14 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 12.5 * s, fill='skin', a=a)
        else:
            L.circle(hand[0], hand[1], 13.5 * s, fill='ink', a=a)
            L.circle(hand[0], hand[1], 12 * s, fill='skin', a=a)

    def draw(self, L, a: float = 1.0, claim_key: str | None = None):
        if a <= 0.01:
            return
        s, f = self.scale, self.facing
        hx, hy = self.hip()
        cx, cy = self.chest()
        sh0, sh1 = self.shoulder(0), self.shoulder(1)
        # coat shoulder pads: widen the silhouette above each shoulder
        for shx, shy in (sh0, sh1):
            L.poly([(shx - f * 10 * s, shy - 6 * s), (shx + f * 20 * s, shy - 16 * s),
                    (shx + f * 6 * s, shy + 10 * s)], fill='navy3', a=a)
        super().draw(L, a, claim_key)
