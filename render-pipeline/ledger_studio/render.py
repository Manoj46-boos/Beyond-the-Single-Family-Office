"""CLI: python -m ledger_studio.render [--from S] [--to S] [--workers N] --out DIR --name FILE

Same outputs, ship gates and Hugging Face path as ledger_grading / ledger_vfx.render —
the studio layer is applied by importing the package before the chain runs.
"""
from __future__ import annotations

import ledger_studio  # noqa: F401  (applies S1-S6 on import)


def main(argv=None) -> int:
    import ledger_vfx.render as VR
    return VR.main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
