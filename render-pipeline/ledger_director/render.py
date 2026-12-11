"""Render entry: repo timeline + every patch layer + director layer, then scene rebuild.

    python -m ledger_director.render [--from S] [--to S] [--workers N] --out DIR --name FILE

Same CLI/outputs as ledger_upgrade.render_up2; the Kaggle notebook needs one line changed.
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

from ledger import render as R                 # noqa: E402
import ledger_premium.render_up as RU          # noqa: E402
from ledger_premium.scenes_fix import plan_for_fixed  # noqa: E402
import ledger_upgrade.retention as RT          # noqa: E402

from . import patches                          # noqa: F401,E402  (applies every patch)


def _rebuild_scenes(tl) -> None:
    """Re-plan every scene AFTER the director patches (trapdoor knock, lock-up kicker,
    versus stagger, statement staging) and rebuild the camera-emphasis windows."""
    R._G['scenes'] = {}
    for i, run in enumerate(tl.runs):
        R._G['scenes'][i] = R.make_scene(run, plan_for_fixed(run), run.chapter['title'])
    RT.post_load_hook(tl)
    RU._G['emphasis'] = RU._build_emphasis(tl)


_orig_load = RU.load


def load(pkg: str):
    tl = _orig_load(pkg)
    _rebuild_scenes(tl)
    load._last_tl = tl
    return tl


RU.load = load


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='frm', type=float, default=None)
    ap.add_argument('--to', type=float, default=None)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--out', default='out')
    ap.add_argument('--name', default='the-private-ledger')
    a, _rest = ap.parse_known_args(argv)
    os.environ['LEDGER_OUT'] = a.out
    os.environ['LEDGER_NAME'] = a.name
    code = RU.main(argv)
    _augment_report(a)
    return code


def _augment_report(a) -> None:
    """L-4 + U-10: surface TRUNCATIONS and chapter timestamps in render_report.json,
    and write a YouTube chapter file next to the MP4."""
    import json
    import ledger_upgrade.fixes as FX
    rp = os.path.join(a.out, 'render_report.json')
    if os.path.exists(rp):
        rep = json.load(open(rp, encoding='utf-8'))
        uniq = sorted(set(FX.TRUNCATIONS))
        rep['text_truncations'] = uniq
        rep['truncation_count'] = len(uniq)
        json.dump(rep, open(rp, 'w', encoding='utf-8'), indent=1)
    tl = getattr(load, '_last_tl', None)
    if tl is not None:
        lines = ['00:00 ' + tl.chapters[0]['title']]
        for c in tl.chapters[1:]:
            sec = int(c['start'])
            lines.append(f"{sec // 60:02d}:{sec % 60:02d} {c['title']}")
        with open(os.path.join(a.out, f'{a.name}_chapters.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    raise SystemExit(main())
