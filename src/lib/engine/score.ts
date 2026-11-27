/**
 * The score, as DATA — single source of truth for the three bed renderers:
 * the deterministic DSP fallback in audio.ts, the MIDI exporter
 * (midi-export.ts), and the offline soundfont bed render (sf2.ts +
 * scripts/render-bed.ts).
 *
 * PRIVATE LEDGER SCORE — deliberately different music from the first film.
 * The K film ran a felt-piano-led score in C major at 92 BPM (bright,
 * arpeggio-driven, morning-brief energy). This film runs a STRING-LED
 * score in D minor at 78 BPM — a slow gravitational pulse. The sound of a
 * private bank at night: low strings breathing, a viola line carrying the
 * melody, a felt piano reduced to punctuating chords, deep double-bass
 * roots, brushed kick and soft rim clicks. Different key, different tempo,
 * different lead instrument, different drum grammar — the same audience
 * will not mistake one bed for the other.
 *
 * Pure data + pure functions. No browser APIs, no audio buffers — runs
 * identically in the studio page, the render harness, and node scripts.
 */

import { seededRandom } from './easing';

export const SR_BGM = 24000;
export const BPM = 78;
export const BEAT = 60 / BPM;
export const BAR = BEAT * 4;
export const LOOP_BARS = 4;
export const LOOP_DUR = BAR * LOOP_BARS; // ≈ 12.308 s
export const LOOP_LEN = Math.round(LOOP_DUR * SR_BGM);

// ── Note vocabulary ──────────────────────────────────────────────────────────

const NOTE_VALUES: Record<string, number> = {
  C: 0, 'C#': 1, D: 2, 'D#': 3, E: 4, F: 5,
  'F#': 6, G: 7, 'G#': 8, A: 9, 'A#': 10, B: 11,
};

/** 'C3' → MIDI 48 (C4 = 60). Unknown names fall back to 60. */
export function midiOf(note: string): number {
  const m = note.match(/^([A-G]#?)(-?\d)$/);
  if (!m) return 60;
  return NOTE_VALUES[m[1]] + (Number(m[2]) + 1) * 12;
}

// ── The D-minor harmonic world ───────────────────────────────────────────────
// Darker, gravitational voicings with a Bb (D natural minor) and a
// raised leading tone (C#) for the resolve moods. Nothing here shares a
// progression with the first film's C-major set.
export const CHORDS: Record<string, { root: string; notes: string[] }> = {
  Dm:    { root: 'D2', notes: ['D3', 'A3', 'F4'] },
  Dm9:   { root: 'D2', notes: ['D3', 'A3', 'F4', 'E5'] },
  Bb:    { root: 'Bb1', notes: ['Bb2', 'F3', 'D4', 'F4'] },
  Bbmaj9:{ root: 'Bb1', notes: ['Bb2', 'F3', 'D4', 'C5'] },
  F:     { root: 'F2', notes: ['F3', 'C4', 'A4'] },
  Fmaj7: { root: 'F2', notes: ['F3', 'C4', 'A4', 'E5'] },
  C:     { root: 'C2', notes: ['C3', 'G3', 'E4'] },
  Csus2: { root: 'C2', notes: ['C3', 'G3', 'D4', 'G4'] },
  Am:    { root: 'A1', notes: ['A2', 'E3', 'C4'] },
  Am7:   { root: 'A1', notes: ['A2', 'E3', 'C4', 'G4'] },
  Gm:    { root: 'G1', notes: ['G2', 'D3', 'Bb3'] },
  Gm7:   { root: 'G1', notes: ['G2', 'D3', 'Bb3', 'F4'] },
  A7:    { root: 'A1', notes: ['A2', 'E3', 'C#4', 'G4'] },
  DM:    { root: 'D2', notes: ['D3', 'A3', 'F#4'] },
};

export type Mood = 'nocturne' | 'focus' | 'gravity' | 'sift' | 'resolve' | 'dawn';

export const PROGRESSIONS: Record<Mood, string[]> = {
  // Dm9 → Bbmaj9 → Fmaj7 → Am7 — the film's home loop (i → ♭VI → III → v)
  nocturne: ['Dm9', 'Bbmaj9', 'Fmaj7', 'Am7'],
  // focus — the working loop, steadier: i → ♭III → ♭VII → v
  focus:    ['Dm', 'F', 'C', 'Am7'],
  // gravity — the cost/loss loop, lowest strings, ♭VI and iv emphasis
  gravity:  ['Dm9', 'Gm7', 'Bb', 'Dm'],
  // sift — the analysis loop, modal curiosity (sus colors, no resolution)
  sift:     ['Csus2', 'Dm9', 'Bb', 'Gm7'],
  // resolve — the answer loop, picardy-adjacent warmth (D minor → A7 → Dm)
  resolve:  ['Bbmaj9', 'A7', 'Dm9', 'Dm'],
  // dawn — the close: the only loop that touches D MAJOR
  dawn:     ['Bb', 'C', 'DM', 'DM'],
};

/** All distinct moods used by the chapter map (bed render covers these). */
export const MOODS: Mood[] = ['nocturne', 'focus', 'gravity', 'sift', 'resolve', 'dawn'];

/** The chapter → mood map for this film's 10 chapters (open + 7 + close + end). */
export const CHAPTER_MOODS: Mood[] = [
  'nocturne', // the open — the two numbers
  'focus',    // ch1 — it's a company
  'gravity',  // ch2 — the cost math
  'nocturne', // ch3 — Bessemer (history)
  'sift',     // ch4 — the VFO ladder
  'focus',    // ch5 — co-investing mechanics
  'gravity',  // ch6 — private markets reality
  'resolve',  // ch7 — governance
  'dawn',     // the close — what "enough" means
  'dawn',     // the end screen
];

export function levelFor(mood: Mood, vol: number): number {
  const base = 0.5 * vol;
  switch (mood) {
    case 'nocturne': return base * 0.62;
    case 'gravity':  return base * 0.78;
    case 'sift':     return base * 0.88;
    case 'focus':    return base;
    case 'resolve':  return base * 1.06;
    case 'dawn':     return base * 1.0;
  }
}

// ── The score ────────────────────────────────────────────────────────────────

/** The film's voice palette — string-led, piano-punctuating. */
export type VoiceName = 'pad' | 'piano' | 'bass' | 'shaker' | 'kick';

export interface ScoreNote {
  voice: VoiceName;
  midi: number;
  startSec: number;
  durSec: number;
  vel: number;
  pan: number;
}

/**
 * General MIDI mapping for the soundfont render — different instruments
 * from the first film: the melody rides VIOLA (48) instead of piano; the
 * bed is SYNTH STRINGS (51) instead of string-ensemble-1 (48); acoustic
 * bass (32) instead of electric bass; the drum grammar is brush kick +
 * rim click instead of kick+hi-hat eighths.
 */
export const GM_MAP: Record<VoiceName, { bank: number; program: number; drum: boolean }> = {
  pad:   { bank: 0,   program: 51, drum: false }, // SynthStrings 1 — the low bed
  piano: { bank: 0,   program: 48, drum: false }, // Viola — the melody voice
  bass:  { bank: 0,   program: 32, drum: false }, // Acoustic Bass — deep roots
  shaker:{ bank: 128, program: 0,  drum: true  }, // GM kit · rim click (key 37)
  kick:  { bank: 128, program: 0,  drum: true  }, // GM kit · brush kick (key 33)
};

/** Percussion keys for the drum voices. */
export const DRUM_KEYS: Record<'shaker' | 'kick', number> = {
  shaker: 37, // Side Stick / rim click
  kick: 33,   // Bass drum brush-soft
};

/** DSP score velocity → musical MIDI velocity (1..127), per voice. */
export function midiVelocityFor(n: ScoreNote): number {
  let v: number;
  switch (n.voice) {
    case 'pad':    v = 28 + n.vel * 80;  break; // soft string bed
    case 'piano':  v = 38 + n.vel * 220; break; // expressive viola line
    case 'bass':   v = 40 + n.vel * 170; break;
    case 'shaker': v = 22 + n.vel * 300; break;
    case 'kick':   v = 35 + n.vel * 160; break;
  }
  return Math.max(1, Math.min(127, Math.round(v)));
}

/**
 * One 4-bar loop of a mood as note events. Deterministic per (mood,
 * variant). THE GRAMMAR (vs the first film's arpeggio roll):
 *   - the pad breathes in WHOLE-BAR sustains (strings, not picked notes)
 *   - the melody voice (viola) plays a SLOW LINE — one to two notes per
 *     bar, long bows, chosen from the chord's upper structure
 *   - the bass lands ROOT-FIFTH pulses on beats 1 and 3 (the heartbeat)
 *   - drums: brush kick on 1, rim clicks on the upbeat of 2 and 4
 */
export function moodScore(mood: Mood, variant: number): ScoreNote[] {
  const notes: ScoreNote[] = [];
  const rng = seededRandom(variant * 977 + mood.length * 131 + 17);
  const prog = PROGRESSIONS[mood];
  const eighth = BEAT * 0.5;

  // the DSP renderer draws its rim-click noise from the same seeded stream
  // (2400 draws per 0.08 s hit); consume those draws here in the same order
  // so the melody picks below see the identical stream state.
  const NOISE_DRAWS_PER_HIT = Math.round(0.08 * SR_BGM);
  const burnRimNoise = (hits: number) => {
    for (let h = 0; h < hits; h++) for (let i = 0; i < NOISE_DRAWS_PER_HIT; i++) rng();
  };

  for (let bar = 0; bar < LOOP_BARS; bar++) {
    const barT = bar * BAR;
    const chordName = prog[bar % 4];
    const chord = CHORDS[chordName];

    // pad — whole-bar string sustain, every chord tone (a breath, not a roll)
    chord.notes.forEach((n) => {
      notes.push({ voice: 'pad', midi: midiOf(n), startSec: barT, durSec: BAR * 1.04, vel: 0.34, pan: 0 });
    });
    // bass — the heartbeat: root on 1, fifth on 3 (deep, short-ish)
    notes.push({ voice: 'bass', midi: midiOf(chord.root), startSec: barT, durSec: BEAT * 1.7, vel: 0.42, pan: 0 });
    const fifth = midiOf(chord.root) + 7;
    notes.push({ voice: 'bass', midi: fifth, startSec: barT + BEAT * 2, durSec: BEAT * 1.5, vel: 0.30, pan: 0 });

    // drums per mood — the quiet grammar: brush kick on 1; rim clicks on
    // the upbeats in the working moods only
    const clicky = mood === 'focus' || mood === 'sift' || mood === 'resolve';
    notes.push({ voice: 'kick', midi: DRUM_KEYS.kick, startSec: barT, durSec: 0.26, vel: mood === 'gravity' ? 0.46 : 0.34, pan: 0 });
    if (mood === 'dawn') {
      notes.push({ voice: 'kick', midi: DRUM_KEYS.kick, startSec: barT + BEAT * 2, durSec: 0.26, vel: 0.26, pan: 0 });
    }
    if (clicky) {
      notes.push({ voice: 'shaker', midi: DRUM_KEYS.shaker, startSec: barT + eighth * 3, durSec: 0.08, vel: 0.24, pan: -0.1 });
      notes.push({ voice: 'shaker', midi: DRUM_KEYS.shaker, startSec: barT + eighth * 7, durSec: 0.08, vel: 0.22, pan: 0.1 });
      burnRimNoise(2);
    } else if (mood === 'gravity') {
      // gravity: one click on the half — the metronome of cost
      notes.push({ voice: 'shaker', midi: DRUM_KEYS.shaker, startSec: barT + BEAT * 2, durSec: 0.08, vel: 0.26, pan: 0 });
      burnRimNoise(1);
    }

    // the melody — a SLOW viola line: one or two long bows per bar drawn
    // from the chord's upper structure (3rd/5th/9th above the bed)
    const mel = [...chord.notes.slice(1)];
    const melDensity = mood === 'nocturne' ? 0.55 : mood === 'gravity' ? 0.5 : 0.8;
    const bows = rng() < melDensity ? (rng() < 0.4 ? 2 : 1) : 0;
    for (let b = 0; b < bows; b++) {
      const ni = (bar + b + variant) % mel.length;
      let note = mel[ni];
      if (rng() < 0.12) note = note.replace(/(\d)$/, (d) => String(Number(d) + 1));
      const swing = (rng() - 0.5) * 0.02;
      const vel = 0.36 + rng() * 0.22;
      const pan = (rng() - 0.5) * 0.8;
      const startSec = Math.max(0, barT + b * BEAT * 2 + swing);
      notes.push({ voice: 'piano', midi: midiOf(note), startSec, durSec: BEAT * (rng() < 0.5 ? 3.4 : 2.6), vel, pan });
    }
  }

  return notes;
}

/** Absolute DSP velocities for a mood loop at a given mix volume. */
export function scaledScore(mood: Mood, variant: number, vol: number): ScoreNote[] {
  const lv = levelFor(mood, vol);
  return moodScore(mood, variant).map((n) => ({ ...n, vel: n.vel * lv }));
}

// ── THE SHOW THEME — 8 bars, stated three times ──────────────────────────────
// This film's theme QUOTES THE SEAL CHIME (D4→F4→A4→D5 — the brand sound
// the audience hears on every chapter card, a rising D-minor arpeggio —
// the K film's chime was E4→C5→E5; this one is its darker cousin), then
// answers with a falling resolution through C natural and Bb. Stated at
// the cold open, the governance reveal, and the end screen.

export const THEME_BARS = 8;
export const THEME_DUR = BAR * THEME_BARS; // ≈ 24.6 s

/** The theme's own progression — a minor-question → major-answer arc. */
const THEME_PROGRESSION = ['Dm9', 'Bbmaj9', 'Fmaj7', 'Csus2', 'Dm9', 'Gm7', 'Bb', 'DM'];

/** [midi, bar, beat, durBeats, vel, pan] — the melody, phrase by phrase. */
const THEME_MELODY_NOTES: Array<[number, number, number, number, number, number]> = [
  // phrase 1 — the seal-motif quote: D4 … F4 … A4
  [62, 0, 0, 2, 0.44, -0.12],
  [65, 0, 2, 1.5, 0.40, 0.14],
  [69, 1, 0, 3, 0.46, 0.08],
  // phrase 1 answer — the apex, then falling: D5 C5 A4
  [74, 1, 3, 1.5, 0.44, -0.16],
  [72, 2, 0, 1.5, 0.38, 0.10],
  [69, 2, 1.5, 2.5, 0.40, -0.08],
  // phrase 2 — the gravity answer: Bb3 … D4 … F4
  [58, 3, 0, 2, 0.38, 0.16],
  [62, 3, 2, 1.5, 0.36, -0.12],
  [65, 3, 3.5, 1.5, 0.38, 0.12],
  // lift into the second half: E4 F4 A4
  [64, 4, 0, 1.5, 0.40, -0.10],
  [65, 4, 1.5, 1.5, 0.38, 0.12],
  [69, 4, 3, 1, 0.42, 0.18],
  // phrase 3 — the question returns higher: A4 D5 C5
  [69, 5, 0, 2, 0.44, -0.08],
  [74, 5, 2, 1.5, 0.42, 0.14],
  [72, 5, 3.5, 1.5, 0.36, -0.14],
  // settles: A4 F4
  [69, 6, 0, 2, 0.42, 0.08],
  [65, 6, 2, 2, 0.36, -0.16],
  // resolution — D5 held over D MAJOR (the picardy answer)
  [74, 7, 0, 4, 0.50, 0.00],
];

/**
 * The theme as note events, truncated to `bars` (2 = the signature quote,
 * 4 = the A-phrase statement, 8 = the full arc). Melody in the viola
 * voice, soft string pads, deep bass, rim clicks in the back half only.
 */
export function themeScore(bars: number = THEME_BARS): ScoreNote[] {
  const notes: ScoreNote[] = [];
  const nBars = Math.max(1, Math.min(THEME_BARS, bars));
  for (let bar = 0; bar < nBars; bar++) {
    const barT = bar * BAR;
    const chord = CHORDS[THEME_PROGRESSION[bar]];
    chord.notes.forEach((n) => {
      notes.push({ voice: 'pad', midi: midiOf(n), startSec: barT, durSec: BAR * 1.04, vel: 0.11, pan: 0 });
    });
    notes.push({ voice: 'bass', midi: midiOf(chord.root), startSec: barT, durSec: BEAT * 1.7, vel: 0.18, pan: 0 });
    if (bar >= 4) {
      notes.push({ voice: 'shaker', midi: DRUM_KEYS.shaker, startSec: barT + BEAT * 1.5, durSec: 0.08, vel: 0.16, pan: 0 });
      notes.push({ voice: 'shaker', midi: DRUM_KEYS.shaker, startSec: barT + BEAT * 3.5, durSec: 0.08, vel: 0.12, pan: 0 });
    }
  }
  for (const [midi, bar, beat, durBeats, vel, pan] of THEME_MELODY_NOTES) {
    const startSec = bar * BAR + beat * BEAT;
    if (startSec >= nBars * BAR - 0.05) continue;
    notes.push({ voice: 'piano', midi, startSec, durSec: durBeats * BEAT, vel, pan });
  }
  return notes;
}

/** The coda — bar 8 alone (the held D5 over D major): appended after a
 *  4-bar statement so the end screen both quotes the theme AND resolves it. */
export function themeCoda(): ScoreNote[] {
  return themeScore(THEME_BARS).filter((n) => n.startSec >= 7 * BAR - 0.05)
    .map((n) => ({ ...n, startSec: n.startSec - 7 * BAR }));
}
