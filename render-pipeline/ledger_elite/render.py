"""Render entry for the elite layer: full chain + ledger_elite upgrades.

    python -m ledger_elite.render --out out --name film [--from S] [--to S] [--workers N]
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)
else:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ledger_grading          # noqa: F401  (full shipped chain)
import ledger_elite            # noqa: F401
import ledger_elite.fixes      # noqa: F401  (E1 E2 E5 E6)
import ledger_elite.audio      # noqa: F401  (E4 — patches the audio builder)
from ledger_vfx.render import main

if __name__ == '__main__':
    raise SystemExit(main())
