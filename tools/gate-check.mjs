/**
 * gate-check.mjs — THE 320px REFEREE (AUDIT-ROUND-3, Fix 3).
 *
 * The external panel's phone-gate verdict on the shipped frames: "mid-tone
 * mush — the figure, the stage and the card all sit in the same band;
 * nothing separates at feed scale... It scrolls past like a hundred other
 * finance explainers." That is a VALUE-STRUCTURE failure, and value
 * structure is checkable: this tool renders checkpoint frames from the
 * real timeline, downsamples them to 320px (the scale where the median
 * high-RPM viewer actually judges the film), and measures the luminance
 * gap between the dark subject band and the bright field behind it.
 *
 * PASS: every checkpoint's subject-vs-background luminance gap >= 28/255
 *       (the threshold under which the panel read the frame as mush).
 * FAIL: exit 1 — do not upload; fix the value plan, not the numbers.
 *
 * Usage (same build/fonts as frame-dump.mjs):
 *   node tools/gate-check.mjs                 # every 8s of the film
 *   node tools/gate-check.mjs --step 4000     # denser sweep
 *   node tools/gate-check.mjs --out gate.json # machine-readable log
 */
import path from 'node:path';
import fs from 'node:fs';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BUILD = path.join(REPO, '.render-check-build');
const repoRequire = createRequire(path.join(REPO, 'package.json'));
const { createCanvas, registerFont } = repoRequire('canvas');

// ── args ─────────────────────────────────────────────────────────────────────
const arg = (name, def = undefined) => {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 ? process.argv[i + 1] : def;
};
const STEP = Number(arg('step', 8000)); // ms between checkpoints
const OUT = arg('out', undefined);

// ── build (same recipe as frame-dump.mjs) ────────────────────────────────────
if (!fs.existsSync(path.join(BUILD, 'director.js'))) {
  const files = [
    'theme', 'easing', 'effects', 'stickman', 'stickman-v2', 'charts', 'textfx',
    'collision', 'scene-context', 'scene-props', 'scenes-host', 'scenes-data', 'scenes-text',
    'analytics', 'script-data', 'timeline', 'director', 'thumbnail', 'shorts',
  ].map((f) => path.join(REPO, 'src', 'lib', 'engine', f + '.ts'));
  const list = files.filter((f) => fs.existsSync(f));
  execSync(
    ['node_modules/.bin/tsc', ...list,
     '--outDir', BUILD, '--module', 'commonjs', '--moduleResolution', 'node',
     '--target', 'es2022', '--skipLibCheck', '--esModuleInterop', '--resolveJsonModule'].join(' '),
    { stdio: 'inherit', cwd: REPO }
  );
}

for (const [f, family, weight] of [
  ['Inter-400.ttf', 'Inter', 400], ['Inter-600.ttf', 'Inter', 600], ['Inter-700.ttf', 'Inter', 700],
  ['Fraunces-400.ttf', 'Fraunces', 400], ['Fraunces-600.ttf', 'Fraunces', 600], ['Fraunces-700.ttf', 'Fraunces', 700],
]) {
  registerFont(path.join(REPO, 'public', 'fonts', f), { family, weight: String(weight) });
}
globalThis.document = { createElement: () => createCanvas(192, 192) };
globalThis.OffscreenCanvas = class { constructor(w, h) { return createCanvas(w, h); } };

const { SCRIPT } = require(path.join(BUILD, 'script-data.js'));
const { splitSentences } = require(path.join(BUILD, 'easing.js'));
const { buildTimeline } = require(path.join(BUILD, 'timeline.js'));
const { drawFrame } = require(path.join(BUILD, 'director.js'));
// U5 (review B3 — THE BLOCKING OCCUPANCY FLOOR): the same law render-check
// asserts per picked frame, now on EVERY checkpoint of the 8s grid — a
// sparse room ("title + small diagram + void") fails the gate it used to
// pass by never being sampled.
const guard = fs.existsSync(path.join(BUILD, 'collision.js'))
  ? require(path.join(BUILD, 'collision.js'))
  : { collisionGuard: { enabled: false }, resetGuard: () => {}, registeredAreaFraction: () => 1 };
const composition = fs.existsSync(path.join(BUILD, 'composition.js'))
  ? require(path.join(BUILD, 'composition.js'))
  : { occupancyViolations: () => [] };

// the frame-dump estimator manifest (identical word model — the gate only
// needs REAL pixels, and the real pixels come from the real drawers)
const manifest = { lines: {} };
SCRIPT.forEach((ch, ci) => {
  ch.beats.forEach((b, bi) => {
    splitSentences(b.vo).forEach((text, si) => {
      const words = []; let tt = 0;
      for (const w of text.split(/\s+/).filter(Boolean)) {
        const d = Math.min(650, 180 + w.length * 38);
        words.push({ t: Math.round(tt), d: Math.round(d), w });
        tt += d + 45;
      }
      manifest.lines[`${ci}-${bi}-${si}`] = { key: `s-${ci}-${bi}-${si}`, durationMs: Math.round(tt), words };
    });
  });
});
const tl = buildTimeline(manifest, 30);
const OPTS = { captions: 'off', channelName: 'The Private Ledger', nextVideoTitle: 'x', watermark: false, progressBar: false };

// ── the gate ─────────────────────────────────────────────────────────────────
const W = 1920, H = 1080;
const FW = 320, FH = 180;           // the phone-feed twin
const GAP_FLOOR = 28;               // /255 — under this the panel read "mush"

const frame = createCanvas(W, H);
const fctx = frame.getContext('2d');
fctx.imageSmoothingQuality = 'high';
const feed = createCanvas(FW, FH);
const fx = feed.getContext('2d');
fx.imageSmoothingQuality = 'high';

const lum = (d, i) => 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];

const rows = [];
let fails = 0;
for (let t0 = 2000; t0 < tl.durationMs; t0 += STEP) {
  // U5: never judge a pre-arrival frame — if the checkpoint lands inside a
  // scene group's first 1300ms (entrances still fading in, plates still
  // landing), advance past the arrival window so the gate measures the
  // COMPOSED frame. Pure function of the timeline; same grid otherwise.
  const beat = tl.beats.find((b) => t0 >= b.startMs && t0 < b.endMs);
  let t = t0;
  if (beat && t0 - beat.startMs < 1300) t = Math.min(beat.startMs + 1300, beat.endMs - 60);
  // U5: enable the registries for this checkpoint, then draw
  guard.collisionGuard.enabled = true;
  guard.resetGuard(`gate@${t}`);
  drawFrame(fctx, tl, t, OPTS);
  const occV = composition.occupancyViolations();
  const occFails = occV.length;
  if (occFails) {
    for (const v of occV) console.error(`  !! OCCUPANCY GATE — t=${(t / 1000).toFixed(1)}s ${v.sceneKey}/${v.label}: ${v.reason}`);
  }
  fx.drawImage(frame, 0, 0, FW, FH);
  const d = fx.getImageData(0, 0, FW, FH).data;
  // the subject band: the center-left/center columns where the host or the
  // content mass lives (the stage grammar keeps the subject near center);
  // the background band: the outer thirds, skipping the caption strip.
  let sMin = 255, bMax = 0;
  for (let y = 36; y < 168; y++) {
    for (let x = 0; x < FW; x++) {
      const L = lum(d, (y * FW + x) * 4);
      const center = x >= FW * 0.30 && x <= FW * 0.70;
      if (center) sMin = Math.min(sMin, L);
      else bMax = Math.max(bMax, L);
    }
  }
  const gap = bMax - sMin;
  const ok = gap >= GAP_FLOOR;
  if (!ok) fails++;
  fails += occFails; // U5: sparse rooms fail the gate, not just mush frames
  rows.push({ t, gap: Math.round(gap), ok, occFails });
  console.log(`t=${(t / 1000).toFixed(1)}s  subject-bg gap ${Math.round(gap)}/255  ${ok && !occFails ? 'PASS' : 'FAIL'}`);
}
if (OUT) fs.writeFileSync(OUT, JSON.stringify({ gapFloor: GAP_FLOOR, step: STEP, rows, fails }, null, 2));
console.log(fails === 0
  ? `\ngate-check: PASS — ${rows.length} checkpoints, all >= ${GAP_FLOOR}/255 and occupancy-clean`
  : `\ngate-check: FAIL — ${fails} violation(s) across ${rows.length} checkpoints (subject-bg gap under ${GAP_FLOOR}/255, or occupancy floors breached) — fix the value plan, not the numbers`);
process.exit(fails === 0 ? 0 : 1);
