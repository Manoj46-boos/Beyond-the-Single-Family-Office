"""ledger_studio — the market-panel upgrade layer for The Private Ledger.

Part 3 of the review implemented, plus every Part 2 fix. Import AFTER the full
shipped chain (it wraps the patches that ledger_grading already applied):

    import ledger_grading            # full chain + R1-R11 + G1-G9
    import ledger_studio             # this layer (applies on import)

or render directly (same CLI as ledger_grading):

    python -m ledger_studio.render --out out --name film [--from S] [--to S] [--workers N]

Timing-neutral for the narration clock except F3 (END_HOLD 7 -> 20 s: the end
card becomes a real YouTube end screen; the 22.4-minute script is untouched —
nothing is shortened). Free libraries only; Kaggle path unchanged.
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger_grading  # noqa: F401,E402  (must come first: full shipped chain + G-layer)

from . import retention, rig, interact, fixes, hook, typefix, sound  # noqa: F401,E402

for _m in (retention, rig, interact, fixes, hook, typefix, sound):
    _m.apply()

print('ledger_studio applied (S1-S6: retention, rig, contact, fixes, hook-collapse, '
      'rooms, chrome, foley)')
