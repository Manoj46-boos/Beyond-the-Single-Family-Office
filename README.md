# 🎬 Beyond the Single-Family Office — Video Studio

Renders your complete YouTube script — **"The Family Office Playbook: What $5M–$50M Should Actually Build"** — as a premium, night-themed stick-man explainer video, **frame by frame**, and saves a YouTube-ready MP4 straight to your laptop.

- **~20–22 minutes** of finished video (the full script — cold open + 7 chapters + close)
- **Human-like neural voiceover** (free Microsoft Edge voices — Andrew by default)
- **Original score** composed by code (royalty-free, fully monetizable) with automatic ducking under the voice
- **Karaoke captions** synced word-by-word to the voice
- **"PRIVATE LEDGER" design** — deep navy night-bank rooms (never pure black), aged brass light, emerald & copper data ink, ivory Playfair Display headlines over Manrope labels, the ruled-ledger wall texture, and a wax-red margin line. A completely different visual world from the first film.
- **The SEAL and the LADDER brand system** — a notary double-ring seal (stamped on chapter cards, the watermark, the end screen) and a hairline brass ladder (the four-tier motif), replacing the old K letterform everywhere
- **Stickman v3 — THE PRIVATE BANKER**: midnight-navy tailored suit with lapels and a brass tie, ivory shirt wedge, side-part hair, oxford brogue shoes with a brass welt. A different character from the gold-vest host of the first film
- **39 bespoke scene drawers** for this script: the Archegos $20B collapse (with physics tumble + aftermath), the J.P. Morgan cost table, the cost-as-%-of-AUM curve with the efficiency zone, the fragmentation tax tangle, the Bessemer 1907→1974 timeline, the four-tier decision ladder, the SPV ringfence, the trapdoor risks, the private-markets lock-up wall, the myth-strike cross-examination, the three governance pillars, and the compressed playbook close
- **A D-MINOR STRING-LED SCORE at 78 BPM** — viola melody, synth-string bed, acoustic bass, brush kick + rim clicks. Different key, tempo, instruments and drum grammar from the first film's C-major felt-piano score; six new chapter moods (nocturne / focus / gravity / sift / resolve / dawn), a new 8-bar show theme quoting the D-minor seal chime, and the brand strike retuned to the seal chord
- Chapter cards with the **SEAL-WIPE transition** (a giant notary ring rolls across every chapter), karaoke captions on a navy broadcast pill, progress bar, end screen with WATCH NEXT target, and a **thumbnail generator**
- **Offline render QA harness** — `node tools/frame-dump.mjs` renders any scene to PNG; `node tools/preview-clip.mjs --scene costTable --dur 6` renders a few seconds as an MP4 so you can judge any moment without opening the studio
- Built for an **8 GB office laptop**: frames render one at a time and stream directly to disk

---

## 1 · One-time setup

You only need **Node.js** and **Chrome or Edge**. Nothing else.

1. Install **Node.js LTS** from <https://nodejs.org>.
2. Copy this project folder anywhere, e.g. `C:\fo-video-studio`.
3. Open **Command Prompt** in that folder and run:

   ```
   npm install
   ```

4. Start the studio:

   ```
   npm run dev
   ```

5. Open <http://localhost:3000> in **Chrome or Edge** (WebCodecs video encoding needs a Chromium browser).

> ⚡ If your network blocks the voice service, run it from a home / phone-hotspot network for the voice step. Once generated, the voice lines are cached on disk — the video renders 100% offline.

## 2 · Making the video (3 clicks)

| Step | What you click | What happens | Time |
|---|---|---|---|
| 1 | **Prepare project** | Generates all voice clips (cached), measures them, builds the frame-accurate timeline, composes the score and mixes the audio | ~2–4 min first time |
| 2 | *(optional)* **▶ Play** | Watch the whole video before committing | real time |
| 3 | **Render full MP4** → choose where to save | Renders **frame by frame** and streams the MP4 to that folder | **30–90 min** — let it run |

Then upload the MP4 to YouTube. Use the **Upload kit** panel (description, chapters, tags, pinned comment — chapter timestamps computed from the actual render) and the **Thumbnail** button (1280×720 PNG).

### Preview seconds before the full render

```bash
node tools/preview-clip.mjs --scene archegosFall --dur 7 --out preview.mp4   # the cold open
node tools/preview-clip.mjs --scene costTable --dur 8 --out preview.mp4     # the JPM table
node tools/frame-dump.mjs --scene decisionLadder --nth 3 --frac 0.55 --out frame.png
```

## 3 · Make it yours

Everything is editable in the left panel, no code: **voice** (8 narrators), **speaking pace**, **score volume**, **captions**, **watermark**, **progress bar**, **channel name** (The Private Ledger by default), **next video title**.

## 4 · The design system — "PRIVATE LEDGER" vs the first film

| | The K-Shaped Economy (film 1) | Beyond the Single-Family Office (this film) |
|---|---|---|
| World | Warm ivory paper, morning-briefing light | Deep navy night-bank rooms, brass lamp light |
| Type | Fraunces + Inter | **Playfair Display + Manrope** |
| Data ink | Teal / coral | **Emerald / burnished copper** |
| Accent | Gold (one ramp) | **Aged brass** (three registers) |
| Brand mark | The K letterform | **The notary SEAL + the LADDER** |
| Host outfit | Dark tee + gold vest + scarf | **Midnight suit, brass tie, oxfords** |
| Chapter transition | K-wipe sweep | **Seal-wipe roll** |
| Score | C major, 92 BPM, felt piano + e-piano bass | **D minor, 78 BPM, viola + strings + acoustic bass** |
| Chime | E-major metal strike | **D-minor seal chord strike (wax thud)** |
| Wall texture | flat wash | **ruled ledger lines + wax-red margin** |

Same battle-tested engine (timeline, collision guard, camera, render pipeline) — completely different clothes.

## 5 · What's inside

```
src/app/page.tsx                       ← the Studio UI (Next.js + shadcn/ui)
src/app/api/tts/…                      ← free neural voiceover service (Edge TTS) + disk cache
src/lib/engine/script-data.ts          ← the complete Family Office script (verbatim VO, 9 chapters)
src/lib/engine/scenes-familyoffice.ts  ← the 39 bespoke scene drawers for this script
src/lib/engine/theme.ts                ← the PRIVATE LEDGER design system
src/lib/engine/stickman-v2.ts          ← stickman v3 — the private banker
src/lib/engine/score.ts                ← the D-minor string score, as data
src/lib/engine/director.ts             ← draws any frame at any time (the "camera")
src/lib/engine/audio.ts                ← the mix: score + seal chimes + whooshes + dings + ducking
src/lib/engine/encode.ts               ← WebCodecs H.264 + MP4 muxing, streamed to disk
public/beds/sf2-*.wav                  ← the rendered soundfont beds (committed)
```

**Every visual and every sound is generated by code** — zero copyrighted assets, fully monetizable.

## 6 · The upload rituals

```bash
# the feed gate — judge frames as the phone sees them (320px twin)
node tools/frame-dump.mjs --scene host --nth 0 --frac 0.55 --out gate.png --feed

# motion preview — render a few seconds and watch them before committing
node tools/preview-clip.mjs --scene mythStrike --dur 8 --out gate.mp4
```

Run these before every upload. No upload while a frame fails the squint test.

---

*This video is for informational purposes only and does not constitute investment, legal, or tax advice — the disclaimer is in the video itself, exactly as the script specifies.*

---

## Render pipeline (Python, free, Kaggle-ready)

`render-pipeline/` holds a second, deterministic render path for the same script —
Pillow + numpy drawing, edge-tts narration, ffmpeg encoding. It exists because the
review found the stick man absent from half the scene runs and never touching a
number; this pipeline puts a rigged presenter ("The Archivist") beside every scene
with a layout checker that proves contact (175 of 233 gestures physically touch the
data) and forbids overlapping or clipped text (40 px floor, reserved caption band).

```
cd render-pipeline
python -m ledger.render --out out --name the-private-ledger          # full film
python -m ledger.render --from 0 --to 30 --out out --name preview    # excerpt
```

`kaggle_render.ipynb` renders the film on Kaggle CPUs and uploads the MP4 to a
Hugging Face dataset repo (your own `HF_TOKEN` secret — never printed).

QA gates that ship with the repo:
- `node tools/render-check.mjs` — compiles the engine, renders evidence frames,
  and FAILS on any collision-guard violation, caption-zone breach, hand-ink miss
  or scale-law breach (the PHASE-6 layout pass drives this to zero findings).
- `python render-pipeline` layout check — every card, text block and the
  presenter's body is claimed per frame; overlaps, off-card text, caption-band
  entries and safe-area exits are reported per run.
