# ledger_market_p1 — market-standard upgrade layer

Patches the shipped render chain (loads **after** `ledger_boost`, i.e. after the whole
`ledger_x2.render` import order) and fixes the five highest-impact flaws from the
frame audit. Free libraries only; runs unchanged on Kaggle CPU.

## What it changes (and does not)

| ID | Change | Flaw it fixes |
|----|--------|---------------|
| U1 | **Reach-walk** — an `aim` gesture the arm cannot reach now walks the Archivist to the target and lands a real touch | floating palm glyphs, permanent aim rod + dashed sight-line |
| U2 | **Rig repairs** — drawn hand discs clamp to the IK wrist (no detached hands), the tie cannot trail into a horizontal rod, walk stride cannot overshoot the stop point | floating hand blobs, gold tie rod, leg fragments at walk-in |
| U3 | **Content motion floor** — a camera pulse (1.05, 0.9 s) on a fixed 3.2 s cadence inside every run + an accent re-pop (fresh contact ripple + nod) whenever the scene has been quiet | 40/78 runs with content gaps > 6 s; 24.2 % of runtime parked |
| U4 | **The Principal reads as a client at his desk** — chair, desk slab, documents, brass nameplate behind the silhouette | anonymous gray "ghost" figure on the two Archegos beats |
| U5 | **Framing tiers** — slow per-sentence camera tier 1.00 / 1.04 / 1.08 inside the shipped safe clamp | one framing repeated for 22 minutes |

**Unchanged:** duration, narration, language, captions text, 1920×1080 / 30 fps,
all ship gates, the Hugging Face upload path.

## Install (Kaggle)

1. Add `ledger_market_p1/` inside the dataset's `render-pipeline/` directory.
2. In `kaggle_render.ipynb`, change the render cell's import line from

```
!cd /kaggle/working/pkg/render-pipeline && LEDGER_PKG=... python -m ledger_x2.render ...
```

to run through a one-line wrapper, or simply add the import before rendering:

```python
import ledger_market_p1   # after ledger_boost — LAST layer wins
```

(If you render with `python -m ledger_x2.render`, create `ledger_x2_p1/render.py`
that imports `ledger_x2.render` then `ledger_market_p1` and calls its `main()`.)

## Verification (this sandbox, estimated-clock render, full film sweep)

- 82 frames sampled every 20 s across the whole film: **0 crashes, 0 layout violations**.
- Cadence pulse verified in a previously quiet window: mean luminance delta 2.19/255
  at 480 px between two frames 0.45 s apart (the audit's "dead" threshold is 0.25).
- A/B: the Principal beat and the host hand staging visibly change; stat-card scenes
  differ only during pulse/accent windows by design.

## Files

- `__init__.py` — imports `patches` (all five upgrades apply on import).
- `patches.py` — the five patches, written against the repo's own patch conventions
  (wrap the last installed callable, restore state in `finally`, never claim new rects).
