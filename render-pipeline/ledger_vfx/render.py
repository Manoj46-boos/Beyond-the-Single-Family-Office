"""ledger_vfx.render — Kaggle entry point: full shipped chain + the review fixes.

    python -m ledger_vfx.render [--from S] [--to S] [--workers N] --out DIR --name FILE

Same CLI, outputs, ship gates and Hugging Face upload path as ledger_x2.render.
Same narration clock, run boundaries, film length, language and 1920x1080/30 —
only frame content changes.
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger_x2.render as X2R     # noqa: E402  (full shipped chain, incl. boost + apex)
import ledger_vfx                  # noqa: E402,F401  (review fixes — imported AFTER the chain)


def main(argv=None) -> int:
    return X2R.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
