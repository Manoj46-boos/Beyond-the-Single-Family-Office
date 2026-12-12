"""ledger_final — the last visual layer for "The Private Ledger".

Implements the frame-quality review's Part 2 (flaws C1-C4, H1-H3, M1-M6, LOW) and
Part 3 upgrades R2-R9 on top of ledger_director_v2. Import order:

    ledger -> ledger_premium -> ledger_upgrade -> ledger_director -> ledger_director_v2
    -> ledger_final (this package; owns the beat engine, the rig and the camera from here on)

Everything is free-library (Pillow + numpy), CPU-only, timing-neutral: scene durations,
the narration clock, resolution and fps are untouched, so the Kaggle notebook, the ship
gates and the Hugging Face upload path work unchanged.
"""
from . import patches   # noqa: F401  (character/rig level: grip, dash, beats, legs, arm, head, visemes)
from . import scenes_up  # noqa: F401  (scene/camera/compositor level: header, cards, density, pill, tint)
print('ledger_final applied (review Part 2 + Part 3)')
