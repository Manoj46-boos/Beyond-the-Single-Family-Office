"""ledger_market_p1.fastfail — S16: the silent-film failure mode aborts at load time.

Benchmark: report S16 — when edge-tts is unavailable the old chain silently rendered
a 27-minute silent film with an estimated clock (a 90-minute wasted Kaggle run).
Now the estimated-clock path raises at load unless LEDGER_ALLOW_EST=1 is set
explicitly. The shipped Kaggle gates still assert the narration clock afterwards.
"""
from __future__ import annotations

import os

import ledger_premium.render_up as RU

_prev_estimated = RU._load_estimated


def _estimated_p1(pkg: str):
    if os.environ.get('LEDGER_ALLOW_EST', '0') != '1':
        raise RuntimeError(
            'S16 gate: the narration service is unavailable, so the timeline would use the '
            'estimated word clock (a silent film with shifted reveals). Refusing to render. '
            'Fix TTS access or ship tts_cache with the dataset; pass LEDGER_ALLOW_EST=1 to '
            'render the offline estimated-clock version on purpose.')
    return _prev_estimated(pkg)


def install():
    RU._load_estimated = _estimated_p1
    print('ledger_market_p1.fastfail applied (S16: estimated clock aborts at load)')

install()
