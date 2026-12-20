"""Entry point: python -m ledger_plus.render [RU.main args]  (Kaggle-compatible)."""
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)
_KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _KIT not in sys.path:
    sys.path.insert(0, _KIT)

import ledger3d.integrate  # noqa: F401,E402  shipped chain first
import ledger_plus  # noqa: F401,E402  then the upgrade layer

import ledger_premium.render_up as RU  # noqa: E402

if __name__ == '__main__':
    raise SystemExit(RU.main(sys.argv[1:]))
