"""ledger_edge — the visual-review upgrade layer (Part 3 of the review).

Import AFTER the full shipped chain (ledger_grading), same pattern as the other
layers. It applies seven fixes:

  E1  excerpt mux: the shipped final mux applies `-ss <t_from>` to BOTH inputs,
      but the video file is already excerpt-length while audio.wav is
      full-film-length — every --from > 0 render produced an AUDIO-ONLY MP4.
      `fix_mux` (called by render_edge.main) re-muxes correctly and the ship
      gate verifies the video stream.
  E2  grammar-C host desk card: dynamic text layout (the sub line follows the
      measured headline instead of the fixed y0+182 slot that printed headline
      and sub on top of each other), the brass underline never crosses copy,
      and the card's right edge stops 24 px short of the figure so the body
      never covers the card.
  E3  flat-run camera pass: the 13 focus runs (decisionLadder x4, threeWays x3,
      trapdoorList x3, pillarTrio x3 — ~188 s of film) register exactly ONE
      element at t=0, so the frame is static for up to 21 s. This layer
      synthesizes camera windows that alternate data-zone / presenter-zone
      punches every ~5.5 s, so the frame keeps changing.
  E4  idle hands clasp in front of the body instead of parking as detached
      white discs on the torso edge.
  E5  suit contrast: the navy suit measured 1.46:1 against the navy wall —
      raised to ~2.6:1 by lifting navy/navy2/navy3 (character separates).
  E6  audible music: bed gain -25 dBFS -> -19 dBFS with shallower duck, and
      the 12.3 s loop alternates between the two recorded variants of each
      mood every 24 s with a 1 s crossfade (kills the loop fatigue).
  E7  ship gates: verify_video_stream() refuses to upload an audio-only file.

Render with:  python -m ledger_edge.render_edge [--from S] [--to S] --out DIR --name FILE
"""
from __future__ import annotations

import os
import subprocess
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger_grading                       # noqa: F401  full chain + R1-R11 + G1-G9
import ledger_vfx.render as VR              # noqa: F401  pulls ledger_final/pro/boost/apex
from ledger import render as R
from ledger.scenes import pop_k
from ledger.style import PAL, clamp01, ease_out_cubic, fit_size, font, ramp, text_width, wrap
from ledger.scenes_b import PresenterScene
from ledger_premium.upgrades import ArchivistPlus
from ledger_premium import render_up as RU, audio_up as AU

print('ledger_edge applied (E1-E7)')

# ── E5: suit contrast (character separates from the navy room) ──────────────────
PAL['navy'] = (76, 102, 140)
PAL['navy2'] = (88, 114, 152)
PAL['navy3'] = (58, 76, 106)


# ── E2: grammar-C desk card — measured layout, no figure overlap ────────────────
_prev_host_draw_edge = PresenterScene.draw_content


def _host_draw_edge(self, cv, L, t: float):
    if getattr(self, '_grammar', 'A') != 'C':
        return _prev_host_draw_edge(self, cv, L, t)
    e = self.ex_el
    x0, y0, x1, y1 = e['rect']
    fig_l = (self.ch.x - 132 * self.ch.scale) if self.ch is not None else x1
    x1c = min(x1, fig_l - 24.0)                    # E2: the card stops short of the body
    a = ramp(t, e['t'] - 0.2, 0.45)
    if a <= 0:
        return
    # E2 fit pass: one measured layout — shrink the type to the card width, then
    # grow the card upward to exactly the content height (the board above is empty).
    iw = x1c - x0 - 88
    sub = self.plan.get('sub') or ''
    bsize = 48
    blines = wrap(self.plan['big'], font('display', 700, bsize), iw, 2)
    while any(text_width(x, font('display', 700, bsize)) > iw for x in blines) and bsize > 30:
        bsize -= 2
        blines = wrap(self.plan['big'], font('display', 700, bsize), iw, 2)
    blines = blines[:2]
    ssize = 38
    slines = wrap(sub, font('ui', 600, ssize), iw, 2) if sub else []
    while len(slines) > 2 and ssize > 30:
        ssize -= 2
        slines = wrap(sub, font('ui', 600, ssize), iw, 2) if sub else []
    big_h = len(blines) * (bsize + 8)
    sub_h = len(slines) * int(ssize * 1.3)
    need = 46 + 106 + big_h + 14 + sub_h + 12 + 6 + 40 + 20
    if (y1 - y0) < need:                                        # E2: grow the card upward
        y0 = max(300.0, y1 - need)
        e['rect'] = (x0, y0, x1, y1)
    k = pop_k(t, e.get('pop_t', e['t']))
    cx, cy = (x0 + x1c) / 2, (y0 + y1) / 2
    w, h = (x1c - x0) * k, (y1 - y0) * k
    r = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    L.rrect(r[0] + 6, r[1] + 12, r[2] + 6, r[3] + 12, 18, fill='paper_shadow', a=0.22 * a)
    L.rrect(*r, 18, fill='ivory', a=a)
    L.rrect(r[0], r[1], r[2], r[1] + 8, 18, fill='brass', a=a)          # desk top edge
    cv.claim(e['key'], (x0, y0, x1c, y1))
    with cv.container(e['key'], (x0, y0, x1c, y1)):
        L.text(x0 + 44, y0 + 46, self.plan['kicker'].upper(), 'ui', 800, 40, 'brass_deep', a=a, max_w=iw)
        big_top = y0 + 106
        for j, ln in enumerate(blines):
            L.text(x0 + 44, big_top + j * (bsize + 8), ln, 'display', 700, bsize, 'ink2', a=a)
        ty = big_top + len(blines) * (bsize + 8) + 14                   # E2: measured, was fixed y0+182
        sub_bottom = ty
        if sub:
            self.text_block(L, x0 + 44, ty, sub, 'ui', 600, ssize, 'ink_soft', iw, 2, int(ssize * 1.3), a)
            sub_bottom = ty + len(slines) * int(ssize * 1.3)
        uy = min(y1 - 52, sub_bottom + 12)                              # E2: underline never crosses copy
        L.rrect(x0 + 44, uy, x0 + 44 + iw * ease_out_cubic(clamp01((t - e['t']) / 1.2)), uy + 6, 3,
                fill='brass', a=a)
        L.text(x1c - 44, y1 - 24, 'THE PRIVATE LEDGER', 'ui', 700, 30, 'brass_deep',
               anchor='rs', a=a, max_w=min(340, iw))
    if self.ch is not None and t >= e['t'] + 0.35:
        self.follow('desk', 0, 'palm', (x1c - 10, y0 + 6), t)


PresenterScene.draw_content = _host_draw_edge


# ── E3: flat-run camera pass (no static stretches longer than ~6 s) ─────────────
_prev_emph_edge = RU._build_emphasis


def _build_emphasis_edge(tl):
    out = _prev_emph_edge(tl)
    for i, run in enumerate(tl.runs):
        wins = list(out.get(i, []))
        covered = max((t1 for (_t0, t1, _cx, _cy, _s) in wins), default=0.0)
        if run.dur < 9.0 or covered >= run.dur * 0.55:
            continue
        sc = R._G['scenes'].get(i)
        els = getattr(sc, 'els', [])
        if els:
            x0, y0, x1, y1 = els[0]['rect']
            data_zone = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, 1.07)
        else:
            data_zone = (1200.0, 460.0, 1.06)
        chx = sc.ch.x if sc.ch is not None else 300.0
        host_zone = (max(240.0, chx - 200.0), 500.0, 1.05)
        t0 = max(4.0, covered + 0.4)
        k = 0
        while t0 < run.dur - 1.4:
            t1 = min(t0 + 5.5, run.dur - 0.8)
            z = data_zone if k % 2 == 0 else host_zone
            wins.append((t0, t1, z[0], z[1], z[2]))
            t0 = t1 + 0.9
            k += 1
        out[i] = wins
    return out


RU._build_emphasis = _build_emphasis_edge


# ── E4: idle hands clasp instead of parking as detached discs ───────────────────
_prev_plus_edge = ArchivistPlus.step


def _plus_step_edge(self, dt: float, talking: float = 0.0):
    _prev_plus_edge(self, dt, talking=talking)
    if abs(self.speed) < 6 and self.hop_t0 < 0 and self.crouch_t0 < 0:
        if all(h.gesture_to is None for h in self.hands):
            cx = self.x + 24 * self.facing * self.scale
            cy = self.ground - 150 * self.scale
            for hnd in self.hands:
                hnd.sx.target = cx
                hnd.sy.target = cy
                hnd.sx.x += (cx - hnd.sx.x) * 0.2
                hnd.sy.x += (cy - hnd.sy.x) * 0.2


ArchivistPlus.step = _plus_step_edge


# ── E6: audible, non-looping music ───────────────────────────────────────────────
AU.BED_GAIN = 0.12
AU.DUCK = 0.80
_BLK = 24.0
_XF = 1.0


class _Beds2(AU.Beds):
    """Alternates the two recorded variants of each mood every 24 s (1 s crossfade)."""

    def _variant(self, ch_id: str):
        import numpy as np
        mood, var = AU.MOODS.get(ch_id, ('dawn', 0))
        other = 1 if var != 1 else 0
        path = os.path.join(self.dir, f'sf2-{mood}-{other}.wav')
        if not os.path.exists(path):
            return self._loop(ch_id)
        if path not in self.cache:
            self.cache[path] = AU._load_bed(path)
        return self.cache[path]

    def segment(self, ch_id: str, start: int, n: int, fade_in: bool = False, fade_out: bool = False):
        import numpy as np
        if n <= 0:
            return np.zeros(0, dtype=np.float32)
        srcA = self._loop(ch_id)
        if srcA is None:
            return np.zeros(n, dtype=np.float32)
        srcB = self._variant(ch_id)
        if srcB is None or len(srcB) != len(srcA):
            srcB = srcA
        out = np.zeros(n, dtype=np.float32)
        blk = int(_BLK * AU.SR)
        xf = int(_XF * AU.SR)
        s0, s1 = start, start + n
        b0, b1 = s0 // blk, (s1 - 1) // blk
        for b in range(b0, b1 + 1):
            a0, a1 = max(s0, b * blk), min(s1, (b + 1) * blk)
            if a1 <= a0:
                continue
            src = srcA if b % 2 == 0 else srcB
            src2 = srcB if b % 2 == 0 else srcA
            idx = np.arange(a0, a1, dtype=np.int64) % len(src)
            seg = src[idx].copy()
            g = np.ones(a1 - a0, dtype=np.float32)
            off = a0 - b * blk
            if 0 < off < xf:                                    # fade in at the block seam
                g[:xf - off] *= np.linspace(0.0, 1.0, xf - off, dtype=np.float32)
            seam_end = b * blk + blk - xf
            if a1 > seam_end:                                   # fade out toward the next block
                tail = a1 - max(a0, seam_end)
                if tail > 0:
                    g[-tail:] *= np.linspace(1.0, 0.0, tail, dtype=np.float32)
            out[a0 - s0:a1 - s0] += seg * g
            idx2 = np.arange(a0, a1, dtype=np.int64) % len(src2)
            out[a0 - s0:a1 - s0] += src2[idx2] * (1.0 - g)
        f = min(12000, n // 3)
        if f > 0 and fade_in:
            out[:f] *= np.linspace(0, 1, f, dtype=np.float32)
        if f > 0 and fade_out:
            out[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
        return out


AU.Beds = _Beds2


# ── E1 + E7: excerpt mux repair and the video-stream ship gate ──────────────────
def probe_streams(path: str) -> list:
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type',
                          '-of', 'csv=p=0', path], capture_output=True, text=True)
    return [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]


def fix_mux(out_dir: str, name: str, t_from: float, dur: float) -> bool:
    """Re-mux when the shipped command dropped the video stream (excerpt renders)."""
    final = os.path.join(out_dir, f'{name}.mp4')
    silent = os.path.join(out_dir, 'video_silent.mp4')
    wav = os.path.join(out_dir, 'audio.wav')
    if not (os.path.exists(final) and os.path.exists(silent) and os.path.exists(wav)):
        return False
    if 'video' in probe_streams(final):
        return True
    tmp = final + '.fix.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-ss', f'{t_from:.3f}', '-i', wav,
           '-t', f'{dur:.3f}', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
           '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
           '-ar', '48000', '-movflags', '+faststart', tmp]
    subprocess.run(cmd, check=True)
    os.replace(tmp, final)
    print('E1 mux repaired: video stream restored')
    return 'video' in probe_streams(final)


def verify_video_stream(path: str) -> bool:
    """E7 ship gate: the deliverable MUST contain a video stream."""
    ok = 'video' in probe_streams(path)
    if not ok:
        print('E7 SHIP GATE FAILED: %s has no video stream - do NOT upload' % path)
    return ok


def main(argv=None) -> int:
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='frm', type=float, default=0.0)
    ap.add_argument('--to', dest='to', type=float, default=None)
    ap.add_argument('--out', default='out')
    ap.add_argument('--name', default='the-private-ledger-edge')
    ap.add_argument('--workers', type=int, default=2)
    a, _rest = ap.parse_known_args(argv)
    os.environ['LEDGER_OUT'] = a.out
    os.environ['LEDGER_NAME'] = a.name
    code = VR.main(argv)
    rep_path = os.path.join(a.out, 'render_report.json')
    t_from, dur = a.frm, (a.to - a.frm if a.to else None)
    if os.path.exists(rep_path):
        rep = json.load(open(rep_path))
        t_from = float(rep.get('t_from', a.frm))
        dur = float(rep.get('duration_s', dur or 0.0))
    fix_mux(a.out, a.name, t_from, dur or 0.0)
    final = os.path.join(a.out, f'{a.name}.mp4')
    if os.path.exists(final):
        verify_video_stream(final)
    return code
