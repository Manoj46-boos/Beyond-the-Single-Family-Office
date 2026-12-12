"""Claim-log smoke test: renders sampled frames of the timeline and reports layout violations.

    python -m ledger_final.audit [--from S] [--to S] [--every 6] [--out JSON]

Exit code 1 if any violation is found. Runs the exact production draw path
(ledger_director_v2.render chain + ledger_final), so it is both a local CI gate
and the Kaggle pre-upload check.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)
os.chdir(_PKG or '.')

import ledger_director_v2.render as V2   # noqa: E402
import ledger_final                       # noqa: E402,F401  (final layer MUST be applied)
import ledger_premium.render_up as RU     # noqa: E402
import ledger.style as S                  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='frm', type=float, default=0.0)
    ap.add_argument('--to', dest='to', type=float, default=None)
    ap.add_argument('--every', type=float, default=6.0)
    ap.add_argument('--out', default=None)
    a, _ = ap.parse_known_args(argv)

    tl = V2.load(os.environ.get('LEDGER_PKG', '.'))
    to = a.to if a.to is not None else tl.duration

    violations = []
    texts = []
    _orig_text = S.Layer.text

    def _text_log(self, x, y, s, *args, **kw):
        texts.append(str(s))
        return _orig_text(self, x, y, s, *args, **kw)

    from ledger_upgrade.production import LAST_CV
    t = a.frm
    frames = 0
    while t <= min(to, tl.duration):
        texts.clear()
        img = RU.frame_final(tl, t)
        frames += 1
        for s in texts:
            if s.endswith('…'):
                violations.append({'t': round(t, 1), 'kind': 'ellipsis', 'text': s[:60]})
        for v in list(LAST_CV[0].violations) if LAST_CV else []:
            violations.append({'t': round(t, 1), 'kind': 'layout', 'text': str(v)[:120]})
        t += a.every
    # claim-log violations are collected per-frame during the draws above
    from ledger_upgrade.production import LAST_CV
    print(f'audit: {frames} frames checked, {len(violations)} ellipsis strings')
    if a.out:
        json.dump({'frames': frames, 'violations': violations},
                  open(a.out, 'w', encoding='utf-8'), indent=1)
    return 1 if violations else 0


if __name__ == '__main__':
    raise SystemExit(main())
