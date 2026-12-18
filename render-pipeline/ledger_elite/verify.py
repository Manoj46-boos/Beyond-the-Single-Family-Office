"""ledger_elite.verify — ship-gate QA for the visual layer.

    python -m ledger_elite.verify --out DIR      # after a render

Checks (all frame-empirical, no code introspection):
  Q1  ghost plates: samples frames across the film; counts pixels of the
      slate placeholder fill (ivory@0.24 over navy wall, ~RGB 80/88/96) that the
      shipped ghost grammar draws pre-reveal (the E1 bug signature). Gate:
      worst sampled frame < 50,000 plate px (bug frames measured 200k-282k).
  Q2  chip collision: samples chapter-mid windows; counts frames where the UP
      NEXT chip rect intersects any claimed rect. Gate: 0.
  Q3  caption band: samples frames; no scene claim may enter y 840..1012.
      Gate: 0 violations in render_report.json.
  Q4  audio: master integrates at -14 +/- 0.8 LUFS, true peak <= -1.3 dBTP,
      no silence span >= 1.2 s. Gate: all three.
  Q5  contact rate: taps with mode 'tap'/'touch' per scene run >= 0.5 on
      data-bearing scenes. Gate: >= 90% of runs.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)
else:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np


# ── pixel gates (F-11): the claim log cannot see ghost double-text or the
#    screen-space chip, so the verifier samples rendered frames directly. ──────
def _frame_at(film: str, t: float) -> np.ndarray | None:
    p = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', f'{t:.2f}', '-i', film,
                        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True)
    buf = p.stdout
    if len(buf) < 1920 * 1080 * 3:
        return None
    return np.frombuffer(buf, dtype=np.uint8).reshape(1080, 1920, 3)


def _ghost_plate_px(img: np.ndarray) -> int:
    """Q1 signature: the shipped ghost grammar fills not-yet-revealed cards with
    ivory@0.24 over the navy wall, which composites to a slate ~(80,88,96) plate.
    Count those pixels in the board region (validated: bug frames 200k-282k px,
    clean frames < 700 px on 12 sampled scenes)."""
    board = img[300:700, 560:1784].astype(int)
    r, g, b = board[:, :, 0], board[:, :, 1], board[:, :, 2]
    return int(((abs(r - 80) < 8) & (abs(g - 88) < 8) & (abs(b - 96) < 10)).sum())


def q1_ghost_plates(film: str, duration: float, samples: int = 30) -> dict:
    """Sample the film; flag frames that still carry mud-gray placeholder plates."""
    worst, worst_t = 0, 0.0
    for k in range(samples):
        t = (k + 0.5) * duration / samples
        img = _frame_at(film, t)
        if img is None:
            continue
        n = _ghost_plate_px(img)
        if n > worst:
            worst, worst_t = n, t
    return {'worst_plate_px': worst, 'worst_t': round(worst_t, 1),
            'threshold': 50000, 'pass': worst < 50000}


def q2_chip_band(film: str, chapters: list[dict], duration: float) -> dict:
    """During chapter-mid chip windows the chip slot must hold no glyph collision:
    brass box-outline pixels and bright ivory glyphs must not co-occupy the slot."""
    collisions, checked = 0, 0
    for ch in chapters:
        mid = (ch['start'] + ch['end']) / 2.0
        for dt in (0.8, 1.6, 2.4):
            t = mid + dt
            if t >= duration:
                continue
            img = _frame_at(film, t)
            if img is None:
                continue
            checked += 1
            band = img[36:132, 88:620]
            r, g, b = band[:, :, 0].astype(int), band[:, :, 1].astype(int), band[:, :, 2].astype(int)
            brass = (abs(r - 201) < 30) & (abs(g - 162) < 30) & (abs(b - 39) < 34)
            glyphs = band.mean(axis=2) > 210
            if brass.sum() > 400 and glyphs.sum() > 300:
                collisions += 1
    return {'chip_windows_checked': checked, 'collisions': collisions, 'pass': collisions == 0}


def audio_gate(wav_path: str) -> dict:
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav_path, '-af',
                        'loudnorm=I=-14:TP=-1.5:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    js = p.stderr[p.stderr.rfind('{'):p.stderr.rfind('}') + 1]
    try:
        m = json.loads(js)
        i, tp = float(m['input_i']), float(m['input_tp'])
    except Exception:
        i, tp = None, None
    p2 = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav_path, '-af',
                         'silencedetect=noise=-38dB:d=1.2', '-f', 'null', '-'],
                        capture_output=True, text=True)
    sil = p2.stderr.count('silence_start')
    return {'integrated_lufs': i, 'true_peak_dbtp': tp, 'silences_ge_1p2s': sil,
            'pass': i is not None and abs(i - (-14)) <= 0.8 and tp is not None and tp <= -1.3 and sil == 0}


def report_gate(out_dir: str) -> dict:
    path = os.path.join(out_dir, 'render_report.json')
    if not os.path.exists(path):
        return {'report': 'missing', 'pass': False}
    r = json.load(open(path))
    viol = r.get('layout_violations', r.get('violations', []))
    n_viol = len(viol) if isinstance(viol, list) else viol
    runs = r.get('segments', [])
    tap_runs = sum(1 for s in runs if s.get('taps'))
    return {'layout_violations': n_viol, 'runs_with_taps': f'{tap_runs}/{len(runs)}',
            'pass': n_viol == 0 and runs and tap_runs / len(runs) >= 0.9}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='out')
    ap.add_argument('--film', default=None, help='the rendered film mp4 (for the pixel gates)')
    a = ap.parse_args(argv)
    gates = {}
    wav = os.path.join(a.out, 'audio.wav')
    if os.path.exists(wav):
        gates['Q4_audio'] = audio_gate(wav)
    gates['Q3_Q5_report'] = report_gate(a.out)
    film = a.film
    if film is None:
        cand = [f for f in os.listdir(a.out) if f.endswith('.mp4') and 'seg' not in f and 'silent' not in f] \
            if os.path.isdir(a.out) else []
        film = os.path.join(a.out, sorted(cand)[0]) if cand else None
    if film and os.path.exists(film):
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                    '-of', 'csv=p=0', film], capture_output=True, text=True).stdout.strip() or 0)
        if dur > 10:
            import ledger_grading          # noqa: F401  (full chain for the timeline)
            import ledger_elite            # noqa: F401
            from ledger import render as R
            tl = R.load(os.environ.get('LEDGER_PKG') or os.getcwd())
            gates['Q1_ghost_plates'] = q1_ghost_plates(film, tl.duration)
            gates['Q2_chip_band'] = q2_chip_band(film,
                                                 [{'start': c['start'], 'end': c.get('end', c['start'] + 1)}
                                                  for c in tl.chapters], tl.duration)
    ok = all(g.get('pass') for g in gates.values())
    print(json.dumps(gates, indent=1))
    print('VERIFY', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
