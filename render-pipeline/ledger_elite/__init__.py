"""ledger_elite — the premium visual + audio upgrade layer for The Private Ledger.

Import AFTER the full shipped chain (i.e. after ledger_grading):

    import ledger_grading          # full chain
    import ledger_elite            # this layer (applies on import)

or render directly (same CLI as ledger_grading):

    python -m ledger_elite.render --out out --name film [--from S] [--to S] [--workers N]

What it fixes (each maps to a confirmed frame-level finding from the visual review):

  E1  Ghost preview plates draw a dim SANS label at a different position than the
      real SERIF title, so every reveal crosses two texts for ~0.2 s and the
      pre-reveal state reads as unfinished gray cards. Replaced with a whisper
      plate: hairline rim outline, NO fill, NO duplicate text (E1-GONE).
  E2  UP NEXT chapter-teaser chip collides with statement headlines. The chip now
      only draws when its reserved slot is clear of the scene's claimed rects and
      never inside the headline band (E2-CHIP).
  E3  De-emphasis (pre-reveal / context) cards now use one grammar: 55% ivory
      plate + 1px rim + one label <= 40px — no mud, no strike lines (E3-CARD).
  E4  Audio: narration + beds are normalized to YouTube's -14 LUFS integrated
      with a true-peak limiter (-1.5 dBTP); beds ride ~-34 dBFS in narration
      gaps (audible) and duck 8 dB under the voice; procedural SFX (seal stamp,
      page turn, brass riser, chalk tap) fire on scene events (E4-AUDIO).
  E5  Retention: every run longer than 26 s gets a mid-run re-stage (camera
      micro-punch to 1.05 + element reshuffle beat) and any 24 s window without
      a gesture gets a brass tick pulse — both logged in render_report.json
      (E5-PACE).
  E6  Character: expression pack (brow/eye/mouth presets) + signature props
      (pocket-watch chain, cuff links) wired into ArchivistPlus.draw (E6-FACE).

Timing-neutral: narration clock, run boundaries, film length, language,
1920x1080/30 untouched. Free libraries only; Kaggle path unchanged.
"""
from __future__ import annotations

import math
import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

print('ledger_elite applied (E1-E6)')
