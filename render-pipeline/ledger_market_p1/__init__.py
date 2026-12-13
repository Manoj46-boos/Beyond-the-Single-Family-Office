"""ledger_market_p1 — the frame-audit fix layer (Part 2 flaws + Part 3 upgrades).

Import AFTER the full shipped chain (the ledger_x2.render import order) and BEFORE
the timeline is loaded:

    import ledger_director_v2.render as V2
    import ledger_final, ledger_pro, ledger_x.patches
    from ledger_x2 import patches
    import ledger_boost
    import ledger_market_p1          # <- LAST layer wins; then render as usual

Or render through the wrapper entry:  python -m ledger_x2_p1.render
"""
from . import patches            # noqa: F401  (U1 reach-walk, U2 rig clamps, U3 motion floor,
#                                             U4 principal desk, U5 framing tiers)
from . import text_ladder        # noqa: F401  (U8 ladder + B3 word-boundary ellipsis + B2 clamp)
from . import captions_keyline   # noqa: F401  (S14: brass keyline on the caption pill)
from . import brand              # noqa: F401  (S15 seal, S8 ghosts off, S13 chapter accent)
from . import cards              # noqa: F401  (S11/U10: 4 chapter-card grammars + cold hooks)
from . import drawers            # noqa: F401  (U7: jpmTable / ladder3D / vault / wall)
from . import density            # noqa: F401  (S10/U11: fillers + occupancy audit)
from . import fastfail           # noqa: F401  (S16: estimated clock aborts at load)
from . import verify_gate        # noqa: F401  (U12: content-gap + occupancy gate)
