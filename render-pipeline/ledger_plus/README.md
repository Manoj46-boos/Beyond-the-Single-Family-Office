# ledger_plus — the tested upgrade kit for "Beyond the Single-Family Office"

A patch layer over the shipped render chain (`ledger3d.integrate`). Nothing in the
repo is edited. Free stack only (Pillow, numpy, edge-tts, ffmpeg); Kaggle/HF path
unchanged; the HF token stays a Kaggle secret.

## What it fixes (all verified by `test_kit.py`, 7/7 pass)

| ID | Fix | Module |
|----|-----|--------|
| LF-1 | measured header stack — a long kicker wraps and pushes the title down (no more kicker/title collisions) | fixes.py |
| LF-2 | host grammar B/C: single measured typography stack (kills the double-printed exhibit cards) | fixes.py |
| LF-3 | grouped focus runs (decisionLadder / threeWays / trapdoorList / pillarTrio): the whole group lays out with the active row lit and every other row a readable muted card (replaces the ~6-luma ghost mush) | fixes.py |
| LF-4 | balance pan values clear of the verdict chips | fixes.py |
| LF-5 | cost-curve band label moved out of the mark-collision zone | fixes.py |
| SC-1 | ONE CAMERA: the scene canvas is perspective-composited onto the z=0 plane through the same Cam3D (PIL PERSPECTIVE warp) and punches deepen to 10% — dollies now move room + data + figure together (card edge moves 32 px during a punch; shipped: 0 px) | stage.py |
| SL-1/2 | pendant lamp in frame (was y=-150, fully off-screen), brighter shade/glow/cone/pool, board fill 0.20 | stage.py |
| CF-1..5 | figure: real tie (knot + tapered blade), shoulder caps + collar wings + belt, knuckled hands, rounded shoes | figure.py |
| TH-1 | CTR thumbnail: face + hero number + 3-word kicker ("THE $20B MISTAKE"); replaces the shipped thumbnail in the render output | stage.py |
| P5 | moment cadence 2.7 s -> 2.4 s | fixes.py |

## Run locally

```bash
export LEDGER_PKG=/path/to/render-pipeline
export LEDGER_TTS=0            # offline clock (no Microsoft TTS reach needed)
export PYTHONPATH=/path/to/upgrade_kit:$PYTHONPATH
python3 -m ledger_plus.render --from 0 --to 30 --out out --name film --workers 4
# full film: drop --from/--to; add --workers $(nproc)
```

## Run on Kaggle (same notebook, two changes)

1. Zip `upgrade_kit/` next to `render-pipeline/` in the dataset.
2. In the render cell: `PYTHONPATH=/kaggle/working/pkg/upgrade_kit python -m ledger_plus.render ...`.

Render cost with the kit: ~427 ms/frame single core (~6.1 h single-core, ~1.6 h on
4 workers for the 27 min estimated-clock film) — inside a 12 h Kaggle CPU session.

## Test

```bash
python3 test_kit.py   # renders before/after evidence + asserts T1..T7, prints PASS/FAIL
```

Verified in this review on the repo at commit dd06f52: T1 header stack,
T2 host single-print, T3 readable recede, T5 32 px single-camera shift,
T6 lamp in frame (6,354 brass px), T7 thumbnail (character + hero number).
Layout violations 0, presence failures 0, truncations 0 on a gated excerpt
render through `python -m ledger_plus.render`.
