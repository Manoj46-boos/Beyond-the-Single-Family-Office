/**
 * preview-clip.mjs — render a few seconds of the film as an MP4 (offline,
 * node-canvas + ffmpeg), for premium/difference judgment before the full
 * studio render. Usage:
 *   node tools/preview-clip.mjs --scene costTable --nth 0 --dur 6 --out /tmp/clip.mp4
 *   node tools/preview-clip.mjs --at 3000 --dur 5 --out /tmp/clip.mp4
 */
import path from 'node:path';
import fs from 'node:fs';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { createCanvas, registerFont } from 'canvas';

const require = createRequire(import.meta.url);
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BUILD = path.join(REPO, '.render-check-build');

const arg = (name, def = undefined) => {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 ? process.argv[i + 1] : def;
};
const flag = (name) => process.argv.includes(`--${name}`);

if (flag('rebuild') || !fs.existsSync(path.join(BUILD, 'director.js'))) {
  const files = [
    'theme', 'easing', 'effects', 'stickman', 'stickman-v2', 'charts', 'textfx',
    'collision', 'scene-context', 'scene-props', 'scenes-host', 'scenes-data', 'scenes-text',
    'scenes-familyoffice', 'analytics', 'script-data', 'timeline', 'director', 'thumbnail', 'shorts',
  ].map((f) => path.join(REPO, 'src', 'lib', 'engine', f + '.ts'));
  execSync(
    ['node_modules/.bin/tsc', ...files,
     '--outDir', BUILD, '--module', 'commonjs', '--moduleResolution', 'node',
     '--target', 'es2022', '--skipLibCheck', '--esModuleInterop', '--resolveJsonModule'].join(' '),
    { stdio: 'inherit', cwd: REPO }
  );
}

for (const [f, family, weight] of [
  ['Manrope-400.ttf', 'Manrope', 400], ['Manrope-600.ttf', 'Manrope', 600], ['Manrope-700.ttf', 'Manrope', 700], ['Manrope-800.ttf', 'Manrope', 800],
  ['Playfair-400.ttf', 'Playfair Display', 400], ['Playfair-600.ttf', 'Playfair Display', 600], ['Playfair-700.ttf', 'Playfair Display', 700],
]) {
  registerFont(path.join(REPO, 'public', 'fonts', f), { family, weight: String(weight) });
}
globalThis.document = { createElement: () => createCanvas(192, 192) };
globalThis.OffscreenCanvas = class { constructor(w, h) { return createCanvas(w, h); } };

// U-05 (report Upgrade 5): `--cut first` renders the 12-15min first-upload
  // edit (FIRST_UPLOAD_CUT) instead of the full 26.6min film.
  const USE_CUT = process.argv.includes('--cut') && process.argv[process.argv.indexOf('--cut') + 1] === 'first';
  const { SCRIPT: FULL_SCRIPT, FIRST_UPLOAD_CUT } = require(path.join(BUILD, 'script-data.js'));
  const SCRIPT = USE_CUT ? FIRST_UPLOAD_CUT : FULL_SCRIPT;
const { splitSentences } = require(path.join(BUILD, 'easing.js'));
const { buildTimeline } = require(path.join(BUILD, 'timeline.js'));
const { drawFrame } = require(path.join(BUILD, 'director.js'));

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

// resolve start time
let t0;
if (flag('at')) {
  t0 = Number(arg('at'));
} else {
  const type = arg('scene', 'host');
  const nth = Number(arg('nth', 0));
  const hits = tl.beats.filter((b) => b.beat.scene.type === type);
  const b = hits[Math.min(nth, hits.length - 1)];
  if (!b) throw new Error(`no beat of type ${type}`);
  t0 = b.startMs;
}
const dur = Number(arg('dur', 6));
const fps = 30;
const N = Math.round(dur * fps); // dur is in SECONDS

const W = 1920, H = 1080;
const canvas = createCanvas(W, H);
const ctx = canvas.getContext('2d');
ctx.imageSmoothingQuality = 'high';

const frameDir = '/tmp/preview-frames';
fs.rmSync(frameDir, { recursive: true, force: true });
fs.mkdirSync(frameDir, { recursive: true });
for (let i = 0; i < N; i++) {
  const t = t0 + (i / fps) * 1000;
  drawFrame(ctx, tl, t, OPTS);
  fs.writeFileSync(path.join(frameDir, `f${String(i).padStart(4, '0')}.png`), canvas.toBuffer('image/png'));
  if (i % 60 === 0) console.log(`frame ${i}/${N}`);
}
const out = arg('out', '/tmp/preview-clip.mp4');
execSync(
  `ffmpeg -y -framerate ${fps} -i ${frameDir}/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -preset medium ${out}`,
  { stdio: 'inherit' }
);
console.log(`saved ${out} (${dur}s @ ${fps}fps, from t=${(t0 / 1000).toFixed(1)}s of ${(tl.durationMs / 60000).toFixed(1)}min)`);
