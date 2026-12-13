# The Private Ledger — upgrade renderer

A free, deterministic replacement for the browser render path of *Beyond the Single Family Office*.
It draws the same 78-beat script with a rigged presenter ("The Archivist") who touches the data,
and writes a 1920x1080 / 30 fps MP4 with narration, music and captions.

Stack (all free): Python, Pillow + numpy (drawing), edge-tts (narration), ffmpeg (encoding).

## Run locally

```
pip install pillow numpy edge-tts
python -m ledger.render --out out --name the-private-ledger        # full film
python -m ledger.render --from 0 --to 20 --out out --name preview  # short excerpt
```

`film_script.json` is the script (9 chapters, 78 beats). Voice clips are cached in `tts_cache/`
(create it with `python -m ledger.timeline` or let `render` fetch them; `LEDGER_VOICE` and
`LEDGER_RATE` change the voice and speed).

Outputs: `<name>.mp4`, `<name>.srt`, `<name>_thumbnail.jpg`, `render_report.json`.

## Run on Kaggle and save to Hugging Face

1. Add `private-ledger-upgrade.zip` as a Kaggle dataset and attach it to the notebook.
2. Add a Kaggle secret named `HF_TOKEN` (a Hugging Face write token).
3. Run `kaggle_render.ipynb`: it installs the two small dependencies, renders on CPU with one
   process per core, then uploads the MP4 to a Hugging Face dataset repository.

## Layout checks

`ledger/style.py` keeps a claim log: every card, text block and the presenter's body registers
its rectangle, and anything that overlaps, leaves its card, enters the caption band or leaves the
safe area is reported. Text never shrinks below 40 px. `upgrade_layout_warnings.json` is the
latest full-film report of that check.

## What was and was not verified

- Verified on the development machine: all 68 scene runs build and draw with the real narration
  clock (22.4 min); 76 % of presenter gestures end in physical contact with a data element.
- Not verified: the Kaggle run and the Hugging Face upload were written but not executed here;
   whether the Kaggle network reaches the narration service is unknown. If it is blocked,
   generate `tts_cache/` locally (112 MB, not included in the zip) and add it to the dataset.

## director_v2 audit layer

`ledger_director_v2/` applies the frame-audit fixes and upgrades (camera-space layer crop with
the deferred text pass, presenter-aware camera margins, sight-line clipping, balance labels on
the pans, bar reveal stagger, per-beat era anchoring, no mid-sentence ellipses, contact
gestures via the tap-event path, walk-adjacent beat engine, visible ghost structure, luma-gated
light sweep, honest range re-counts, statement underline trace). Render with:

```
python -m ledger_director_v2.render [--from S] [--to S] --out DIR --name FILE
```

Same outputs as `ledger_director.render`, plus three audit fields in `render_report.json`
(`ellipsis_strings`, `presenter_slice_frames`, `v2_verify` — sampled every 6 s) and the designed
1280x720 thumbnail from `ledger_upgrade.thumbnail` (replaces the film-frame thumbnail).
`kaggle_render.ipynb` uses the new entry point; ship gates unchanged.

## ledger_x + ledger_x2 upgrade layers (frame-audit implementation)

`ledger_x` implements the audit's Part 3 upgrades U1-U10 (fact-snap counts, bar/label
easing sync, 3.4 s reveal-gap clamp, 1.2 s ghost window, stage-column chip, walk-stop
settle, ledger-folder prop, 1.06 camera punch, thumbnail fix). `ledger_x2` implements
the remaining Part 2 flaws (S1-S15 systemic, F01-F19 scene-level) and the next-tier
upgrades U11-U16 (statement re-staging with a 190 px 2-line headline and the palm on
the rule, three genuinely different host grammars, density floor, arc-instead-of-rod,
chapter-midpoint dip cut, the Principal pas de deux), plus the B1/B3 notebook repair
and the B4 chain-ownership audit. Import-order contract: the patch modules apply via
`ledger_x.patches` / `ledger_x2.patches` AFTER the full chain; the entry points enforce it.

    python -m ledger_x2.render [--from S] [--to S] [--workers N] --out DIR --name FILE
    python -m ledger_x2.audit_chain          # B4 ownership audit
