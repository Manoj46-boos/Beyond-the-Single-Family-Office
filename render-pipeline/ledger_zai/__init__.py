"""ledger_zai — the market-grade upgrade layer (applies after ledger_final).

Entry point (drop-in replacement for the Kaggle notebook line):
    python -m ledger_zai.render [--from S] [--to S] --out DIR --name FILE

Same outputs as ledger_director_v2.render (mp4, srt, thumbnail, chapters,
render_report.json + audit fields). Free libs only; CPU-only; deterministic.
"""
import os
import sys

# ledger_zai owns the frame LAST: make sure ledger_final is applied before the
# Z patches, no matter which module was imported first.
if os.environ.get('LEDGER_FINAL', '1') != '0' and 'ledger_final' not in sys.modules:
    import ledger_final  # noqa: F401,E402

from . import patches  # noqa: F401,E402  (applies Z-01..Z-11 on import)
from . import refine   # noqa: F401,E402  (remaining audit fixes + R-13 diagrams)
print('ledger_zai applied (camera v8, walk-to-touch, hero hook, honest re-pops, signature props, diagrams)')
