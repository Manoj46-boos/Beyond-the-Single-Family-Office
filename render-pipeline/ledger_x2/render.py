"""ledger_x2.render — Kaggle entry point: full chain + ledger_x + ledger_x2.

    python -m ledger_x2.render [--from S] [--to S] [--workers N] --out DIR --name FILE
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger_director_v2.render as V2   # noqa: E402  (full shipped chain + verify hooks)
import ledger_final                       # noqa: E402,F401
import ledger_pro                         # noqa: E402,F401
import ledger_x.patches                   # noqa: E402,F401  (U1-U10 after the chain)
from . import patches                     # noqa: E402,F401  (applies AFTER the chain)
import ledger_boost                       # noqa: E402,F401  (final layer: F1-F19 fixes + U-01..U-15)
import ledger_apex                        # noqa: E402,F401  (frame-quality remediation: Part 2 + Part 3)


def main(argv=None) -> int:
    return V2.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
