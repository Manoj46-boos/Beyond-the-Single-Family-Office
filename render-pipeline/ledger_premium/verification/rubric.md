# Rubric — Beyond the Single-Family Office visual audit (one pass/fail check per item)

Rule: a FLAW passes when the problem no longer appears in the AFTER render of the same scene
and timestamp. An UPGRADE passes when the AFTER render shows the new capability working.
Evidence file naming: BEFORE_<ID>_<scene>.png|mp4 / AFTER_<ID>_<scene>.png|mp4.

## Part 2 flaws — TS engine (2.1), 14 checks

- TS-01 threeWays: card 01 text no longer overflows/truncates mid-word; host fully inside frame.
- TS-02 fragmentationTax: chip labels fully inside their pills; no strike over the message;
  number no longer overhangs the card; host present.
- TS-03 host scene: head proportion fixed (no bobblehead read); exhibit sub-line fully readable;
  kicker no longer references film 1; no seal/headline collision.
- TS-04 mythStrike: strike line bounded to the quote; quote contrast readable.
- TS-05 costCurve: chart card fully inside the right frame edge; no disembodied arm.
- TS-06 archegosFall: $20B counter visible at sampled moments; ruin reads as a collapsed tower.
- TS-07 top chip rail: no unexplained stat pills during cold-open/host frames.
- TS-08 costTable: host arm does not cross over the card; "save this table" chip not clipped.
- TS-09 decisionLadder: no chip/ladder/host overlap tangle.
- TS-10 scaleBalance: pans show their values at the reveal moment; label clear of pivot.
- TS-11 spvRingfence: cost line not clipped by the caption pill.
- TS-12 endScreen: SUBSCRIBE pill uses the seal (not the K).
- TS-13 character identity: face features readable at feed scale; scale consistent across scenes.
- TS-14 captions: no mid-phrase orphan wrap in the sampled cue.

## Part 2 flaws — Python pipeline (2.2), 13 checks

- PY-01 vfoNetwork: hub label reads "THE QUARTERBACK" (no mid-word ellipsis).
- PY-02 decisionLadder run: visible camera/visual change within any 12s window of the 94s run.
- PY-03 mfoModel rows: badges 01/02/03/04 unique.
- PY-04 mythStrike: strike lines inside the card; origin citation readable.
- PY-05 PresenterScene: brass underline under the text, no descender collision.
- PY-06 costCurve: mark labels on a collision-free rail.
- PY-07 statement scenes: presenter larger and staged (no tiny-figure dead space).
- PY-08 BarsScene: fingertip/ripple touch the bar's real top edge.
- PY-09 trapdoorList: row 04 visible when the caption says "And fourth".
- PY-10 splitNumbers: both stat cards land close to their sentences (no long lopsided hold).
- PY-11 grain: moving grain (cycling plates), not one frozen plate.
- PY-12 transitions: entry wipe on scene-run starts (no bare hard cuts).
- PY-13 audio: chapter string beds (sf2) used instead of the sine pad.

## Part 2 flaws — cross-cutting (2.3), 2 checks

- XC-01 one cast: ledger_premium draws the same signature presenter in every scene and card.
- XC-02 clock: render report states the audio/narration mode so length is deterministic.

## Part 3 upgrades, 6 checks

- U-01 blockers: none of the TS-01..06 patterns appear in the after-frames (ship-gate).
- U-02 contact-first: fingertip lands ON the element (bars tapped at real top edge; contact verb
  per reveal on sampled scenes).
- U-03 signature character: ArchivistPlus (suit, cuffs, glasses, brass tie) present in every
  scene incl. statements and chapter cards, one stage scale.
- U-04 retention pacing: camera punch-in on reveals (board+presenter safe), entry wipe,
  light sweep, animated grain verified in a motion clip; full-film sweep <= intentional walk-ins.
- U-05 hook: counter slam on the opening number; both stat cards near their words; agenda on
  sentence starts.
- U-06 production line: CLI renders an excerpt with SRT+thumbnail+report; ms/frame within Kaggle
  CPU limits; HF upload cell provided; same length/language/resolution as repo.
