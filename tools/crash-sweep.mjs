/**
 * crash-sweep.mjs — render one frame from EVERY beat of the film and
 * report any scene that throws (the director catches errors and paints a
 * fallback; this sweep surfaces them via the sceneRenderErrors registry).
 * Also renders one frame per scene TYPE for visual sanity.
 */
import path from 'node:path';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { createCanvas, registerFont } from 'canvas';

const require = createRequire(import.meta.url);
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BUILD = path.join(REPO, '.render-check-build');

for (const [f, family, weight] of [
  ['Manrope-400.ttf', 'Manrope', 400], ['Manrope-600.ttf', 'Manrope', 600], ['Manrope-700.ttf', 'Manrope', 700], ['Manrope-800.ttf', 'Manrope', 800],
  ['Playfair-400.ttf', 'Playfair Display', 400], ['Playfair-600.ttf', 'Playfair Display', 600], ['Playfair-700.ttf', 'Playfair Display', 700],
]) {
  registerFont(path.join(REPO, 'public', 'fonts', f), { family, weight: String(weight) });
}
globalThis.document = { createElement: () => createCanvas(192, 192) };
globalThis.OffscreenCanvas = class { constructor(w, h) { return createCanvas(w, h); } };

const { SCRIPT } = require(path.join(BUILD, 'script-data.js'));
const { splitSentences } = require(path.join(BUILD, 'easing.js'));
const { buildTimeline } = require(path.join(BUILD, 'timeline.js'));
const { drawFrame, sceneRenderErrors } = require(path.join(BUILD, 'director.js'));

function estWords(text) {
  const words = text.split(/\s+/).filter(Boolean);
  const out = [];
  let t = 0;
  for (const w of words) {
    const d = Math.min(650, 180 + w.length * 38);
    out.push({ t: Math.round(t), d: Math.round(d), w });
    t += d + 45;
  }
  return { words: out, durMs: Math.round(t) };
}
const manifest = { lines: {} };
SCRIPT.forEach((chapter, ci) => {
  chapter.beats.forEach((beat, bi) => {
    splitSentences(beat.vo).forEach((text, si) => {
      const { words, durMs } = estWords(text);
      manifest.lines[`${ci}-${bi}-${si}`] = { key: `s-${ci}-${bi}-${si}`, durationMs: durMs, words };
    });
  });
});
const tl = buildTimeline(manifest, 30);
const OPTS = {
  captions: 'karaoke', channelName: 'The Private Ledger',
  nextVideoTitle: 'The Co-Investment Diligence Checklist',
  watermark: true, progressBar: true,
};

const canvas = createCanvas(1920, 1080);
const ctx = canvas.getContext('2d');
const outDir = '/tmp/sweep-frames';
fs.rmSync(outDir, { recursive: true, force: true });
fs.mkdirSync(outDir, { recursive: true });

// one frame at 25% and one at 70% of every beat (entrances + settled)
let n = 0;
const types = new Set();
for (const b of tl.beats) {
  types.add(b.beat.scene.type);
  for (const frac of [0.25, 0.7]) {
    const t = b.startMs + (b.endMs - b.startMs) * frac;
    try {
      drawFrame(ctx, tl, t, OPTS);
    } catch (e) {
      console.error(`HARD CRASH at ${(t / 1000).toFixed(1)}s (${b.beat.scene.type}/${b.beat.scene.sceneKey}): ${e.message}`);
      process.exitCode = 1;
    }
    n++;
  }
}
// also sweep every chapter card
for (const cc of tl.chapterCards) {
  try { drawFrame(ctx, tl, cc.startMs + 200, OPTS); n++; } catch (e) {
    console.error(`HARD CRASH at chapter card ${cc.index}: ${e.message}`);
    process.exitCode = 1;
  }
}

console.log(`\nswept ${n} frames across ${tl.beats.length} beats, ${types.size} scene types, ${tl.chapterCards.length} chapter cards`);
console.log(`film duration: ${(tl.durationMs / 60000).toFixed(1)} min`);
if (sceneRenderErrors.length) {
  console.error(`\n!! ${sceneRenderErrors.length} scene render errors (soft-caught, painted fallback):`);
  for (const e of sceneRenderErrors) console.error(`   ${e.scene}: ${e.message}`);
  process.exitCode = 1;
} else {
  console.log('scene render errors: NONE — every beat renders clean');
}
// per-type frame dump for spot checks
let i = 0;
for (const type of [...types].sort()) {
  const b = tl.beats.find((x) => x.beat.scene.type === type);
  drawFrame(ctx, tl, b.startMs + (b.endMs - b.startMs) * 0.6, OPTS);
  fs.writeFileSync(path.join(outDir, `${String(i++).padStart(2, '0')}-${type}.png`), canvas.toBuffer('image/png'));
}
console.log(`type samples written to ${outDir}`);
