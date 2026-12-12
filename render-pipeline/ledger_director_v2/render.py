"""Render entry: repo timeline + every patch layer + director_v2 layer, then scene rebuild.

    python -m ledger_director_v2.render [--from S] [--to S] [--workers N] --out DIR --name FILE

Same CLI/outputs as ledger_director.render; the Kaggle notebook needs this one line changed.
After the render, `_verify` samples the finished timeline every 6 s and writes three audit
fields into render_report.json (review R13 / G16):
    ellipsis_strings      - any text drawn with a mid-sentence '...' (must be empty)
    presenter_slice_frames - timestamps where the stage band suddenly loses the figure
                             (the V-01 camera-crop bug detector)
    v2_verify             - {frames_checked, note}
"""
from __future__ import annotations

import json
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)
os.chdir(_PKG or '.')

import numpy as np  # noqa: E402

from ledger import render as R  # noqa: E402
import ledger_premium.render_up as RU  # noqa: E402
from ledger_premium.scenes_fix import plan_for_fixed  # noqa: E402
import ledger_upgrade.retention as RT  # noqa: E402
import ledger_director.render as DR  # noqa: E402  (applies the director patches)

from . import patches  # noqa: E402,F401  (applies V-01..V-22)
# LEDGER_FINAL=0 renders the pre-final chain (A/B harness + rollback switch)
if os.environ.get('LEDGER_FINAL', '1') != '0':
    import ledger_final  # noqa: F401,E402  (final visual layer: review Part 2 fixes + Part 3 upgrades)


def _rebuild(tl) -> None:
    """Re-plan every scene AFTER the v2 patches (bessemer/personnelBar/tradeoff handlers,
    bars stagger, first-element cap) and rebuild the camera-emphasis windows."""
    R._G['scenes'] = {}
    for i, run in enumerate(tl.runs):
        R._G['scenes'][i] = R.make_scene(run, plan_for_fixed(run), run.chapter['title'])
    RT.post_load_hook(tl)
    RU._G['emphasis'] = RU._build_emphasis(tl)


_dr_load = RU.load          # the director chain's load


def load(pkg: str):
    tl = _dr_load(pkg)
    _rebuild(tl)
    try:
        DR.load._last_tl = tl
    except AttributeError:
        pass
    load._last_tl = tl
    return tl


RU.load = load


def _verify(tl, out_dir: str, name: str) -> None:
    """Sample the film every 6 s; collect truncated strings and figure-slice frames."""
    import ledger.style as S
    texts: list[str] = []
    _orig_text = S.Layer.text

    def _text_log(self, x, y, s, *a, **kw):
        texts.append(str(s))
        return _orig_text(self, x, y, s, *a, **kw)

    S.Layer.text = _text_log
    ell: set[str] = set()
    slices: list[float] = []
    counts: list[float] = []
    stamps: list[float] = []
    t = 0.0
    while t <= min(tl.duration, 1615.0):
        texts.clear()
        img = RU.frame_final(tl, t)
        for s in texts:
            if s.endswith('…'):
                ell.add(s)
        a = np.asarray(img, dtype=np.int32)[150:900, 60:520]
        d = np.abs(a - np.array([246, 241, 227])).sum(axis=2)
        counts.append(float((d < 90).sum()))
        stamps.append(t)
        t += 6.0
    S.Layer.text = _orig_text
    for i, c in enumerate(counts):
        win = counts[max(0, i - 3):i + 4]
        med = float(np.median(win))
        if med > 1500 and c < med * 0.45:
            slices.append(round(stamps[i], 1))
    rp = os.path.join(out_dir, 'render_report.json')
    if os.path.exists(rp):
        rep = json.load(open(rp, encoding='utf-8'))
        rep['ellipsis_strings'] = sorted(ell)
        rep['presenter_slice_frames'] = slices
        rep['v2_verify'] = {'frames_checked': len(stamps),
                            'note': 'sampled every 6 s; ellipsis + presenter-slice audit'}
        json.dump(rep, open(rp, 'w', encoding='utf-8'), indent=1)
    print(f"v2 verify: {len(stamps)} frames checked, {len(ell)} ellipsis strings, "
          f"{len(slices)} slice frames")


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
    code = DR.main(argv)
    tl = getattr(load, '_last_tl', None)
    if os.environ.get('LEDGER_V2_THUMB', '1') != '0' and code == 0 and tl is not None:
        try:                                     # R14: the DESIGNED thumbnail, not a film frame
            from ledger_upgrade.thumbnail import build as thumb_build
            thumb_path = os.path.join(a.out, f'{a.name}_thumbnail.jpg')
            if os.path.exists(thumb_path):
                thumb_build(tl, thumb_path)
                print('v2 thumbnail: designed 1280x720 written')
        except Exception as exc:                 # keep the render shippable either way
            print('v2 thumbnail skipped:', exc)
    if os.environ.get('LEDGER_V2_VERIFY', '1') != '0' and code == 0 and tl is not None:
        _verify(tl, a.out, a.name)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
