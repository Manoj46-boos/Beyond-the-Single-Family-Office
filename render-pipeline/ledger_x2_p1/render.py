"""ledger_x2_p1.render — the Kaggle entry with the frame-audit fix layer applied.

    python -m ledger_x2_p1.render [--from S] [--to S] [--workers N] --out DIR --name FILE

Same CLI/outputs/ship-gates/Hugging Face path as ledger_x2.render; the notebook needs
this one line changed. Import order matters: the full shipped chain first (the ledger_x2
render import applies ledger -> ... -> ledger_boost), then ledger_market_p1 LAST, then main().
"""
from __future__ import annotations

import ledger_x2.render as X2          # noqa: F401  (full shipped chain: ... -> ledger_boost)
import ledger_market_p1                # noqa: F401  (the audit fix layer — LAST, wins)


def main(argv=None) -> int:
    return X2.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
