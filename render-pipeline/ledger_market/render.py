"""Render entry point for the ledger_market layer.

    python -m ledger_market.render --out DIR --name FILE [--from S] [--to S] [--workers N]

Same outputs and ship gates as the shipped chain, plus the market upgrades.
"""
import sys

if __package__ in (None, ''):            # allow `python ledger_market/render.py`
    sys.path.insert(0, '.')

import ledger_market.patches  # noqa: F401  applies M1/M4/M6/M7 on import


def main(argv=None) -> int:
    import ledger_vfx.render as VR
    return VR.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
