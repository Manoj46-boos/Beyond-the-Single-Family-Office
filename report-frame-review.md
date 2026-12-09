# Frame Review — Beyond the Single-Family Office (visual audit + fix log)

Judged from rendered pixels only: both render paths were rendered to stills,
clips and full-film layout sweeps. Evidence: `render-pipeline/ledger_premium/verification/`
(BEFORE/AFTER pairs per finding) and the upgrade package `render-pipeline/ledger_premium/`.

Film specs read from code: 9 chapters · 78 beats · 68 scene runs · 1920x1080 · 30 fps ·
English · ~22.4 min (Edge TTS) / ~27 min (estimated word clock).

## Part 2 — flaws found (29) and their fixes

### Browser studio path (src/lib/engine)
- TS-01 threeWays: card text overflowed mid-word, host half off-frame → measured
  shrink + two-line wrap inside the card; host pulled inside the frame.
- TS-02 fragmentationTax: chip labels spilled out of their pills (systemic
  `ctx.textAlign` leak in `theme.chip()`), strike line crossed the scene's own
  message, headline number overlapped the card, presenter absent → textAlign fixed
  inside chip() (every call site benefits), absence staged as a dashed slot,
  number moved below the plate, presenter added.
- TS-03 host: kicker named film 1, the seal disc plated the kicker/headline,
  sub-copy plated behind the K-figure panel → kicker re-voiced for this film,
  seal tucked into the top-right corner (kMotifs), sub column narrowed with a
  real room budget.
- TS-04 mythStrike: quote sub-legible grey-on-navy, strike rode the glyph tops →
  ivory ink, auto-fit, strike through the optical center bounded to the text.
- TS-05 costCurve: chart, $1B tick and host all crossed the frame/plate edges →
  plot ends 40 px inside the plate; host pulled inside.
- TS-06 archegosFall: **the $20B counter never rendered** — `springTo()` was
  called with a 0-1 progress where it expects MILLISECONDS, so the alpha spring
  sat at ~0 forever; the ruin sank behind the ledger plate under the caption →
  ms passed, plate/floor re-blocked so the rubble rests on the plate below the
  caption band. (12 more `springTo` misuses fixed repo-wide.)
- TS-07 ticker rail: unexplained stat pills on the cold open → tags removed,
  brass tape kept.
- TS-08 costTable: arm swept over the table, save-chip plated by the caption →
  palm on the plate edge; chip moved under the card.
- TS-09 decisionLadder: arm crossed the ladder rails, floating band + save chip
  collided with ladder/host/captions → palm on the ladder foot, band retired,
  tier detail moved into its card (drawn only when the name leaves room).
- TS-10 scaleBalance: beam floated above the pillar, strings missed the beam
  ends, pans straddled the plate → scene re-blocked (pivot cap, rotated-end
  anchors, plate below the assembly).
- TS-11 spvRingfence: cost line inside the caption band → lifted clear.
- TS-12 endScreen: SUBSCRIBE avatar still used the film-1 K → seal monogram.
- TS-13 character identity: head shrank ~8% (HEAD_SHRINK 0.78→0.72). The TS cast
  keeps its stylized proportions (see design choices).
- TS-14 captions: one-word orphan wrap → balanced word-break fallback.

### Kaggle Python pipeline (render-pipeline/ledger) — fixed by ledger_premium/
- PY-01 hub label truncated mid-word ("THE QUARTERBA"): radial text fitting.
- PY-02 94 s static run: camera emphasis (punch-in per reveal, presenter-safe
  clamps) + entry wipe + light sweep + animated grain.
- PY-03 duplicate `03` badges: renumbered.
- PY-04 myth strikes overshooting the card: bounded inside; citation readable.
- PY-05 presenter-card underline through descenders: placed under the text.
- PY-06 curve mark-label pile-up: collision-free rail.
- PY-07 statement scenes: presenter at stage scale (1.15) + spotlight pool.
- PY-08 bars tapped at their nominal rect top: tapped at the real top edge.
- PY-09 trapdoor row 04 never appeared (`focus_t=99` from the per-beat
  `_starts()` mapping): keyword re-anchor to the sentence that names it;
  reveals land 0.35 s early everywhere.
- PY-10 stat cards on an even spread: anchored to the sentence that names them.
- PY-11 frozen grain: 4 cycling plates.
- PY-12 hard cuts: brass entry wipe per run.
- PY-13 sine pad: the repo's own sf2 chapter beds (ducked, chunked streaming
  audio builder — the naive full-length build OOMs a 4 GB machine).

### Cross-cutting
- XC-01 one cast: ArchivistPlus (breathing, nod-on-contact, head squash, cuffs,
  shoulder pads) in every scene and chapter card of the Kaggle path.
- XC-02 narration clock: `render_report.json` now records the audio/narration
  mode so film length is deterministic.

## Part 3 — upgrades (U-01..U-06), implemented in ledger_premium/
- U-01 ship-gate: all BLOCKER-class layout patterns fixed on both paths.
- U-02 contact-first: real-geometry tap targets, contact verb per reveal,
  touch nod synced with the tap SFX.
- U-03 signature character: one nameable presenter at one stage scale.
- U-04 retention pacing: camera emphasis + wipe + sweep + moving grain +
  composed beds; full-film sweep = 7 findings (all the scripted walk-in).
- U-05 hook: counter slam, both numbers on their sentence, agenda on sentence
  starts.
- U-06 production line: `python -m ledger_premium.render_up` → MP4+SRT+
  thumbnail+report on Kaggle CPU (~186 ms/frame on 2 sandbox cores ≈ 75-90 min
  on Kaggle's 4), Hugging Face upload via the existing notebook cell.

Score after the independent panel pass + iteration: see `verification/` and the
final report delivered with this commit.
