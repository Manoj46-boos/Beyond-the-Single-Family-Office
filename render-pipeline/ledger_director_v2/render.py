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
# ledger_pro: the frame-audit report's Part 2 flaw fixes + Part 3 upgrades (P1-P20).
# LEDGER_PRO_OFF=1 renders the pre-fix chain (before/after audit harness).
if os.environ.get('LEDGER_PRO_OFF', '0') != '1':
    try:
        import ledger_pro  # noqa: F401,E402
    except ImportError as _exc:  # pragma: no cover - the layer ships with the pipeline
        print('ledger_pro not available:', _exc)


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
    import ledger_upgrade.production as _PR
    while t <= min(tl.duration, 1615.0):
        texts.clear()
        img = RU.frame_final(tl, t)
        for s in texts:
            if s.endswith('…'):
                ell.add(s)
        # figure presence = non-wall pixels inside the presenter's OWN claim box
        # (camera-independent: the stage-band version false-flagged camera shifts
        # that move cards/title across the fixed sample window)
        c = 0.0
        cv = _PR.LAST_CV[-1] if _PR.LAST_CV else None
        if cv is not None:
            rect = next((r for k, r in (cv.claims or []) if k == 'presenter'), None)
            if rect and len(rect) == 4:
                x0, y0, x1, y1 = (max(0, int(rect[0]) - 4), max(0, int(rect[1]) - 4),
                                  min(1920, int(rect[2]) + 4), min(1080, int(rect[3]) + 4))
                if x1 > x0 and y1 > y0:
                    a = np.asarray(img, dtype=np.int32)[y0:y1, x0:x1]
                    d = np.abs(a - np.array([29, 42, 61])).sum(axis=2)
                    c = float((d > 90).sum())
        counts.append(c)
        stamps.append(t)
        t += 6.0
    S.Layer.text = _orig_text
    # run-aware slice detection: group samples by run; a slice = the figure present,
    # then SUDDENLY gone (the V-01 camera-crop bug). A walk-in entrance is the reverse
    # direction and must not flag; statement scenes (figure at x=1560, outside the
    # 60..520 sample band) never reach the threshold, so they cannot false-flag.
    import collections as _cl
    run_of = [max(k for k, r in enumerate(tl.runs) if r.start <= st) for st in stamps]
    by_run: dict[int, list[int]] = _cl.defaultdict(list)
    for idx, ri in enumerate(run_of):
        by_run[ri].append(idx)
    for ri, idxs in by_run.items():
        idxs.sort(key=lambda j: stamps[j])
        for a_j, b_j in zip(idxs, idxs[1:]):
            if counts[a_j] > 8000 and counts[b_j] < counts[a_j] * 0.45:
                slices.append(round(stamps[b_j], 1))
    slices.sort()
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
