"""ledger_plus — the solo-creator upgrade layer. Import AFTER the shipped chain.

    import ledger3d.integrate          # the shipped film
    import ledger_plus                 # this kit (applies on import)
    python -m ledger_plus.render --from 0 --to 30 --out out --name film
"""
from __future__ import annotations

from . import stage    # lighting + single camera + thumbnail (first: lambert patch)
from . import fixes    # measured typography + readable recede + collisions
from . import figure   # tie, shoulders, hands, shoes, belt

__all__ = ['stage', 'fixes', 'figure']
