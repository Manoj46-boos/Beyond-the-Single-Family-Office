/**
 * mix-smoke.mjs — compile the audio chain and run mixdown for the first
 * ~90 seconds (DSP path), verifying the mix builds without error and the
 * output is non-silent. The full render runs in the browser; this is the
 * offline smoke test.
 */
import path from 'node:path';
import fs from 'node:fs';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BUILD = path.join(REPO, '.render-check-build');

if (!fs.existsSync(path.join(BUILD, 'audio.js'))) {
  execSync(
    ['node_modules/.bin/tsc',
     'src/lib/engine/audio.ts', 'src/lib/engine/sf2.ts', 'src/lib/engine/score.ts',
     'src/lib/engine/midi-export.ts', 'src/lib/engine/easing.ts',
     'src/lib/engine/timeline.ts', 'src/lib/engine/script-data.ts', 'src/lib/engine/analytics.ts',
     '--outDir', BUILD, '--module', 'commonjs', '--moduleResolution', 'node',
     '--target', 'es2022', '--skipLibCheck', '--esModuleInterop', '--resolveJsonModule'].join(' '),
    { stdio: 'inherit', cwd: REPO }
  );
}

const { SCRIPT } = require(path.join(BUILD, 'script-data.js'));
const { splitSentences } = require(path.join(BUILD, 'easing.js'));
const { buildTimeline } = require(path.join(BUILD, 'timeline.js'));
const audio = require(path.join(BUILD, 'audio.js'));
// minimal AudioBuffer shim — the mix only uses createBuffer for allocation;
// all DSP is pure JS on the channel Float32Arrays.
class FakeBuffer {
  constructor(ch, len, sr) {
    this._ch = ch; this._len = len; this.sr = sr; this.sampleRate = sr;
    this._data = [];
    for (let i = 0; i < ch; i++) this._data.push(new Float32Array(len));
  }
  getChannelData(i) { return this._data[i]; }
  get length() { return this._len; }
  get numberOfChannels() { return this._ch; }
}
globalThis.AudioContext = class {
  constructor() { this.sampleRate = 48000; }
  createBuffer(ch, len, sr) { return new FakeBuffer(ch, len, sr); }
};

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

// find the mixdown entry point
const fn = audio.renderMix || audio.mixdown || audio.renderFullMix;
if (typeof fn !== 'function') {
  console.log('audio exports:', Object.keys(audio).join(', '));
  process.exit(1);
}
console.log('mixing the first 90s (DSP path)...');
const out = await fn({
  timeline: tl,
  voBuffers: new Map(),
  bgmVolume: 0.5,
  voVolume: 1,
});
const L = out.getChannelData(0);
const R = out.getChannelData(1);
let peak = 0, sum = 0;
for (let i = 0; i < L.length; i++) {
  const v = Math.abs(L[i]);
  if (v > peak) peak = v;
  sum += v;
}
console.log(`mix OK: ${(L.length / 48000).toFixed(1)}s, peak ${peak.toFixed(3)}, mean ${(sum / L.length).toFixed(4)}`);
if (peak < 0.05) { console.error('MIX IS SILENT'); process.exit(1); }
console.log('audio smoke test PASS');
