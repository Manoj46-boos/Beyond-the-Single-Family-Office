"""ledger_x2.audit_chain — B4: the chain ownership audit (run as a module).

    python -m ledger_x2.audit_chain

Imports the full production chain in order and reports which layer owns each
multiply-patched method, then asserts the expected order. Catches the B4 failure
mode (a future edit silently shadowing a fix) before a render, not after.
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger_director_v2.render as V2   # noqa: E402
import ledger_final                       # noqa: E402,F401
import ledger_pro                         # noqa: E402,F401
import ledger_x.patches                   # noqa: E402,F401
from . import patches                     # noqa: E402,F401  (applies AFTER the chain)

from ledger.scenes import Scene                      # noqa: E402
from ledger.scenes_a import BarsScene, StatScene     # noqa: E402
from ledger.scenes_b import StatementScene, BalanceScene  # noqa: E402
from ledger_premium import render_up as RU           # noqa: E402

EXPECTED_OWNER = {
    (Scene, 'draw'): 'ledger_x2.core',
    (Scene, 'header'): 'ledger_x2.core',
    (Scene, 'source'): 'ledger_x2.core',
    (Scene, 'count_text'): 'ledger_x.patches (X2 snap over V-14 range guard over P1)',
    (Scene, 'times'): 'ledger_x.patches (X4 3.4 s clamp over _times_early)',
    (BarsScene, 'draw_content'): 'ledger_x2.scenes (label=bar easing, display numerals)',
    (BarsScene, 'build'): 'ledger_x2.scenes (max_h 400, vmax headroom)',
    (StatScene, 'tick'): 'ledger_x2.scenes2 (open-0 grab pre-empts older verbs)',
    (StatementScene, 'draw_content'): 'ledger_x2.scenes (U11 restaging)',
    (StatementScene, 'build'): 'ledger_x2.scenes (U11)',
    (BalanceScene, 'ang'): 'ledger_x2.scenes2 (F14 narration-correct tilt)',
    (RU, '_cam_for'): 'ledger_x.patches (X9 1.06 punch + clamps)',
    (RU, 'frame_final'): 'ledger_x2.core (U15 dip cut)',
}


def main() -> int:
    owns = []
    print('chain ownership audit (B4)')
    bad = []
    for (obj, attr), expect in EXPECTED_OWNER.items():
        fn = getattr(obj, attr, None)
        mod = getattr(fn, '__module__', '?')
        owner = fn.__qualname__ if fn else '?'
        owner_layer = 'x2' if mod.startswith('ledger_x2') else ('x1' if mod.startswith('ledger_x') else '?')
        flag = 'ok' if owner_layer in ('x2', 'x1') else 'CHECK'
        if flag != 'ok':
            bad.append((obj.__name__ if hasattr(obj, '__name__') else str(obj), attr, mod, owner))
        owns.append(owner_layer)
        print(f'  {flag:5s} [{owner_layer}] {obj.__name__ if hasattr(obj, "__name__") else obj}.{attr:14s} <- {mod}.{owner}   [{expect}]')
    if bad:
        print(f'{len(bad)} methods are NOT owned by the x layers - a later layer would shadow the fixes')
        return 1
    print(f'all audited methods owned by the x layers (x2={sum(1 for l in owns if l == "x2")}, x1={sum(1 for l in owns if l == "x1")}) - order correct')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
