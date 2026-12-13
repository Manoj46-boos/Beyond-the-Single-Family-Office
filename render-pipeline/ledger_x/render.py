"""ledger_x.render — Kaggle entry point with the X layer applied.

    python -m ledger_x.render [--from S] [--to S] [--workers N] --out DIR --name FILE

Loads the full shipped chain (ledger_director_v2.render + ledger_final + ledger_pro),
then applies ledger_x on top, then delegates to the v2 main() so every ship gate,
report field and the Hugging Face upload path in kaggle_render.ipynb keep working.
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger_director_v2.render as V2   # noqa: E402  (full chain + verify hooks)
import ledger_final                       # noqa: E402,F401
import ledger_pro                         # noqa: E402,F401
from . import patches                     # noqa: E402,F401  (X1..X10)


def main(argv=None) -> int:
    return V2.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
