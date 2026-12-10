# ledger_upgrade — retention + text-integrity layer

A drop-in patch layer for `render-pipeline` (the repo's free Python renderer).
It goes ON TOP of the repo's own `ledger_premium` layer and changes only what
appears on screen: nothing in the narration, the script, or the timeline.

## What it fixes (verified by rendering)

| Problem in the repo render | Here | Verified result |
| --- | --- | --- |
| Key numbers truncated with "…" (ladder costs, stat labels, versus items, trapdoor notes, end tagline) | `fixes.py` `fit_lines` / `fit_stacked` | 0 truncated strings over the full film (`TRUNCATIONS` list prints any that still don't fit) |
| Bar value tags printed on top of the SOURCE line (`barsCompare`, `vintageChart`) | `fixes.py` `_bars_draw` | tag baseline clamped 30 px above the source line |
| 56 of 68 scene runs have a static span ≥ 8 s (up to 33 s) | `retention.py` beat engine | 0 runs with a static span ≥ 6 s; something changes on screen every ≤ 3.2 s |
| Only 58 % of gestures touch the data; stat/versus scenes never touch | `retention.py` reach extension + deep crouch | 64–67 % touch, and every remaining point gesture now carries a visible brass pointer rod |
| `spvRingfence` has no presenter and no elements (30 s of nothing) | `retention.py` ring patch | presenter + 3 tappable elements |
| Curve mark labels collide with the plot, leaders cross the whole chart | `fixes.py` `_curve_draw` | short leaders, rail beside the marks |
| Myth strike lines cross the source text | `fixes.py` `_myth_draw` | strikes confined to the card's upper half |
| The opening hero number appears at 1.5 s | `retention.py` hook patch | counting on screen from frame 5 |
| Camera punch-in skipped most elements (too big / too tall) | `render_up2.py` camera v2 | wider eligibility + idle zoom drift (0.6 % sine) so the frame is never frozen |
| Tiny parked figure on statement scenes, sparse two-row boards, no re-hook between chapters | `fixes.py` staging pass | statement presenter at stage scale 1.3 with a visible brass spotlight, two-row boards fill the frame, every chapter card carries a "COMING UP · <next chapter>" strap |

## Run locally

```
export LEDGER_PKG=/path/to/render-pipeline     # the folder that contains film_script.json and ledger/
pip install pillow numpy edge-tts
python -m ledger_upgrade.render_up2 --out out --name the-private-ledger-v2
python -m ledger_upgrade.render_up2 --from 0 --to 30 --out out --name preview   # smoke test
```

## Run on Kaggle

1. Zip the repo's `render-pipeline/` directory (this package lives inside it) together with the
   repo's `public/beds/` as `private-ledger-upgrade2.zip` and attach it as a dataset.
2. `kaggle_render.ipynb` in this repo already points at the new entry point and adds three
   ship gates before upload (narration present, sf2 beds present, ms/frame within budget):

```
!cd /kaggle/working/pkg/render-pipeline && python -m ledger_upgrade.render_up2 \
  --out /kaggle/working/out --name the-private-ledger-premium --workers {os.cpu_count()}
```

3. The upload cell stays exactly as it is (it reads the same output names).

Everything is free (Pillow + numpy + edge-tts + ffmpeg), CPU-only, deterministic.

## Files

- `fixes.py` — text-integrity fixes (no truncation, no overlapping text), method replacements on the repo's scene classes.
- `retention.py` — the idle-beat engine, `pop_t` re-pop support, reach extension + deep crouch, brass pointer rod, ring-scene presenter, opening-hook patch.
- `render_up2.py` — entry point: applies the layers in order, upgrades the camera engine, wraps `load`, then calls the repo's `render_up.main` (same outputs: mp4, srt, thumbnail, render_report.json).
