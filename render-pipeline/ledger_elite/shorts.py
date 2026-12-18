"""ledger_elite.shorts — U8b: 3-6 Shorts cut from the finished film.

Cuts vertical (1080x1920) Shorts from the statement-card runs of the rendered
film — the frames the review identified as self-contained single-idea moments —
with a blurred-pad letterbox that keeps the full 16:9 composition (including
the burned-in karaoke captions) readable on a phone. Free tools only: ffmpeg
is already in the pipeline.

    python -m ledger_elite.shorts --film out/film.mp4 --out out/shorts [--max 6]

Deterministic: the window list comes from the film's own timeline (statement
runs), so the same film always yields the same Shorts.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)
else:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def statement_windows() -> list[tuple[float, float, str]]:
    """(start, end, label) for every statement run + one chapter card wipe."""
    import ledger_grading          # noqa: F401  (full chain)
    import ledger_elite            # noqa: F401
    from ledger import render as R
    tl = R.load(os.environ.get('LEDGER_PKG') or os.getcwd())
    out = []
    for run in tl.runs:
        if run.kind in ('bigText', 'stampCard', 'valueGap', 'complexityReframe'):
            label = run.beats[0]['id'].replace('_', '')
            out.append((max(0.0, run.start - 0.6), min(tl.duration, run.end + 0.9), f'statement_{label}'))
    for ch in tl.chapters:
        if ch.get('card'):
            out.append((ch['card']['t'] - 0.4, ch['card']['t'] + ch['card']['dur'] + 1.6,
                        f'sealwipe_ch{ch["index"] + 1}'))
    return out


def cut(film: str, windows: list[tuple[float, float, str]], out_dir: str, max_n: int = 6) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    made = []
    vf = ("split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920,boxblur=28:2[bg];[b]scale=1080:-2[fg];"
          "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p")
    for (t0, t1, label) in windows:
        if len(made) >= max_n:
            break
        out = os.path.join(out_dir, f'short_{len(made) + 1}_{label}.mp4')
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{t0:.2f}', '-to', f'{t1:.2f}',
               '-i', film, '-filter_complex', vf, '-r', '30', '-c:v', 'libx264',
               '-preset', 'medium', '-crf', '20', '-an', out]
        subprocess.run(cmd, check=True)
        made.append(out)
        print('short:', out, f'({t1 - t0:.1f}s)')
    return made


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--film', required=True, help='the rendered full-film mp4')
    ap.add_argument('--out', default='shorts')
    ap.add_argument('--max', type=int, default=6)
    a = ap.parse_args(argv)
    wins = statement_windows()
    print(f'{len(wins)} candidate windows; cutting {min(a.max, len(wins))}')
    made = cut(a.film, wins, a.out, a.max)
    print(f'DONE {len(made)} shorts in {a.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
