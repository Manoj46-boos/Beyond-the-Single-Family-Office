"""ledger3d.demo — end-to-end proof for the 3D upgrade layer.

Renders three 10-second scenes (hero stat / decision ladder / cost bars) with:
  * the 3D room (wall, floor rules, pendant + light cone, easel board),
  * the rigged 3D Archivist who walks in and physically touches every element
    (touch hands land ON the data plane; aim hands carry a 3D brass rod),
  * keyframed camera moves (settle-in, dolly punch per reveal, slow drift),
  * captions in the reserved band, animated grain, entry wipe, light sweep.

    python demo.py --out DIR          # renders demo_hook / demo_ladder / demo_bars
    python demo.py --out DIR --only hook --frames 90

Everything is deterministic per frame; needs: pillow, numpy, ffmpeg and the
repo's `ledger` package on LEDGER_PKG (fonts come from the repo too).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from PIL import Image, ImageDraw  # noqa: E402

from ledger.style import Canvas, PAL, W, H, font, text_width, wrap, grain_overlay  # noqa: E402
from ledger.scenes import FPS, GROUND, Scene, make_scene  # noqa: E402

from .camera3d import BOARD_Z, Cam3D, punch_window
from .camera3d import ease_out_cubic  # noqa: E402
from .figure3d import Archivist3D  # noqa: E402
from .stage3d import room_frame  # noqa: E402


# ── patches: the scene framework keeps its scheduling; drawing goes 3D ───────
def _presenter3d(self, x=440.0, scale=1.3, facing=1, enter_from=None, ground=GROUND, dur=0.95):
    self.ch = Archivist3D(x, ground, scale, facing, z=90.0, target_z=BOARD_Z)
    if enter_from is not None:
        self.ch.x = enter_from
        self.ch.move_from, self.ch.move_to, self.ch.move_t0, self.ch.move_dur = enter_from, x, 0.05, dur
        self.ch.feet[0]['plant'] = self.ch.feet[0]['from'] = self.ch.feet[0]['to'] = enter_from + 34 * scale
        self.ch.feet[1]['plant'] = self.ch.feet[1]['from'] = self.ch.feet[1]['to'] = enter_from - 34 * scale


Scene.presenter = _presenter3d

_ACCENT = ('brass', 'up', 'down')


def _camera_for(sc: Scene, t: float, accent_i: int):
    """Settle-in, then a dolly punch on every element reveal, plus a slow drift.
    The board plane stays 1:1 (z_eye = board_distance); the punch is a true
    camera move (parallax), kept inside the repo's 1.05-1.09 zoom discipline."""
    base_z = Cam3D.board_distance(42.0)              # 1:1 on the board plane
    settle = 1.06                                    # start 6% wide, settle by 1.2 s
    u = ease_out_cubic(min(1.0, t / 1.2))
    eye_z = base_z * (settle - (settle - 1.0) * u)
    for e in sc.els:
        eye_z = punch_window(t, e['t'], min(3.6, max(2.2, sc.dur / max(1, len(sc.els)))),
                             eye_z, 0.06)
    drift = 26.0 * (t / max(sc.dur, 1e-3))
    dx = (960 - (sc.els[0]['rect'][0] + sc.els[0]['rect'][2]) / 2) * 0.10 + drift if sc.els else drift
    fov = 42.0
    eye = (W / 2 - dx, H / 2 - 18.0, eye_z)
    return Cam3D(eye, (W / 2 - dx, H / 2 - 18.0, BOARD_Z), fov)


def _draw_presenter_claim(cv: Canvas, ch):
    """The presenter keeps claiming its body box (the layout checker relies on it)."""
    if ch is None:
        return
    k = ch.scale
    cv.claim('presenter', (ch.x - 84 * k, ch.ground - 404 * k, ch.x + 84 * k, ch.ground + 4 * k),
             allow_caption=False, allow_edge=abs(ch.speed) > 6 or ch.move_t0 >= 0)


def frame3d(sc: Scene, t: float, accent_i: int = 0) -> Image.Image:
    """One full frame: 3D room -> board content (claims on) -> 3D presenter -> post."""
    cam = _camera_for(sc, t, accent_i)
    bg = room_frame(cam, _ACCENT[accent_i % 3], t)
    cv = Canvas(bg)                                  # cam identity: board plane is 1:1
    sc._t3d = t
    sc.advance(t)
    L = cv.layer()
    _draw_presenter_claim(cv, sc.ch)
    sc.draw_content(cv, L, t)
    sc.source(L, t)
    L.commit()
    img = cv.rgb()
    d = ImageDraw.Draw(img)
    if sc.ch is not None:                            # the 3D presenter over the committed board
        sc.ch.draw3d(d, cam)
    # entry wipe (first 0.42 s of the run)
    u = t / 0.42
    if u < 1.0:
        e = 1 - (1 - min(1.0, max(0.0, u))) ** 3
        x_edge = (1.0 - e) * (W + 90) - 90
        if x_edge > -90:
            w = max(0, int(x_edge))
            panel = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            pd = ImageDraw.Draw(panel)
            if w > 0:
                pd.rectangle([0, 0, w, H], fill=(*PAL['wall3'], 255))
                pd.rectangle([max(0, w - 14), 0, w, H], fill=(*PAL['brass'], 230))
            img = Image.alpha_composite(img.convert('RGBA'), panel).convert('RGB')
    # light sweep every 9 s (+2% luma band)
    arr = __import__('numpy').asarray(img).astype('float32')
    xx = __import__('numpy').mgrid[0:H, 0:W][1].astype('float32')
    phase = (t % 9.0) / 9.0
    x0 = -400 + phase * (W + 800) * 0.62
    band = __import__('numpy').exp(-(((xx - x0) / 340.0) ** 2))[..., None]
    arr += band * (__import__('numpy').array([233, 200, 120], dtype='float32') * 0.055)
    img = Image.fromarray(arr.clip(0, 255).astype('uint8'), 'RGB')
    # caption pill (reserved band, word-highlight not needed for the demo)
    cap = getattr(sc, 'caption_text', None)
    if cap and t > 0.6:
        f = font('ui', 600, 48)
        lines = wrap(cap, f, 1560, 2)
        d = ImageDraw.Draw(img)
        y0 = 946 - (len(lines) - 1) * 28
        tw = max(text_width(ln, f) for ln in lines)
        d.rounded_rectangle([W / 2 - tw / 2 - 42, y0 - 58, W / 2 + tw / 2 + 42, y0 + len(lines) * 58 - 34],
                            radius=26, fill=(16, 24, 38, 235))
        for i, ln in enumerate(lines):
            d.text((W / 2, y0 + i * 58), ln, font=f, fill=(*PAL['ivory'], 255), anchor='mm')
    return img


# ── demo scenes (the same plan dicts the film's adapter produces) ────────────
class FakeRun:
    def __init__(self, dur):
        self.start, self.end = 0.0, dur
        self.kind = 'demo'
        self.dur = dur
        self.chapter = {'index': 0, 'title': 'DEMO'}
        self.sentences = [(0.0, 3.0, 'demo sentence one', [(0.0, 0.5, 'demo')]),
                          (3.4, 3.0, 'demo sentence two', [(3.4, 0.5, 'demo')])]
        self.beats = [{'id': 'demo-0'}]


def _scene(plan, dur, caption):
    sc = make_scene(FakeRun(dur), plan, 'DEMO')
    sc.caption_text = caption
    return sc


HOOK = {'kind': 'stat', 'hero': {'value': '$20,000,000,000', 'tone': 'down'},
        'label': 'gone in 48 hours · March 2021', 'source': 'U.S. DOJ · Archegos'}
LADDER = {'kind': 'rows', 'title': 'The four-tier decision ladder', 'kicker': 'BY ASSET LEVEL',
          'items': [
              {'n': '01', 'title': '$5M–$15M', 'lines': ['the coordinated advisor network'], 'value': '0.5–0.8%', 'tone': 'up'},
              {'n': '02', 'title': '$15M–$50M', 'lines': ['the professionally coordinated VFO'], 'value': '0.6–1.25%', 'tone': 'up'},
              {'n': '03', 'title': '$50M–$100M', 'lines': ['the lean single-family office'], 'value': '0.75–1.5%', 'tone': 'gold'},
              {'n': '04', 'title': '$100M–$250M+', 'lines': ['the real SFO conversation'], 'value': 'control', 'tone': 'gold'}]}
BARS = {'kind': 'bars', 'title': 'What the layering costs', 'kicker': 'ALL-IN COST BY AUM',
        'bars': [
            {'label': '$5M', 'value': 6, 'fmt': '{}%', 'tone': 'down'},
            {'label': '$25M', 'value': 4, 'fmt': '{}%', 'tone': 'down'},
            {'label': '$100M', 'value': 2, 'fmt': '{}%', 'tone': 'gold'}],
        'stat': {'big': '3×', 'label': 'the small account pays three times the rate'}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='out3d')
    ap.add_argument('--only', default='hook,ladder,bars')
    ap.add_argument('--frames', type=int, default=300, help='frames per scene (300 = 10 s)')
    ap.add_argument('--no-video', action='store_true')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    plans = {'hook': (HOOK, 'A firm called Archegos Capital lost twenty billion dollars.'),
             'ladder': (LADDER, 'Four tiers, from five million to two hundred and fifty.'),
             'bars': (BARS, 'The small account pays three times the rate.')}
    report = {}
    for name in a.only.split(','):
        if name not in plans:
            continue
        plan, cap = plans[name]
        sc = _scene(plan, a.frames / FPS, cap)
        t0 = time.time()
        rc = None
        # stream frames straight into ffmpeg - never hold more than one in memory
        if not a.no_video:
            seg = os.path.join(a.out, f'{name}_seg.mp4')
            ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo',
                                   '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                   '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                                   '-pix_fmt', 'yuv420p', seg], stdin=subprocess.PIPE)
        for i in range(a.frames):
            im = frame3d(sc, i / FPS)
            if i in (0, a.frames // 2, a.frames - 1):
                im.save(os.path.join(a.out, f'{name}_f{i}.png'))
            if not a.no_video:
                ff.stdin.write(im.tobytes())
            del im
        if not a.no_video:
            ff.stdin.close()
            rc = ff.wait()
        ms = 1000 * (time.time() - t0) / max(1, a.frames)
        report[name] = {'ms_per_frame_1core': round(ms, 1), 'frames': a.frames,
                        'ffmpeg_rc': rc if not a.no_video else None}
        print(name, report[name])
    with open(os.path.join(a.out, 'benchmark.json'), 'w') as fh:
        json.dump(report, fh, indent=1)
    print('done ->', a.out)


if __name__ == '__main__':
    main()
