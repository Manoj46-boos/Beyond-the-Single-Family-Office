"""Chapter music beds for the premium render: the repo's own sf2 string beds
(public/beds/sf2-*.wav — six moods composed for this film) replace the generated
sine pad, ducked under the narration. Everything is built in 30-second chunks
so peak memory stays ~100 MB — the full-length (27 min / 78 M sample) approach
of ledger.timeline.build_audio exceeds a 4 GB machine.

Benchmark: "compose the score... six new chapter moods" (repo README) — the
Kaggle path was rendering dead air between sentences; this wires the existing
royalty-free score into the offline renderer (PY-13 / U-04).
"""
from __future__ import annotations

import os
import wave

import numpy as np

from ledger import timeline as T

SR = T.SR
CHUNK = SR * 30                    # 30 s of samples per pass (~35 MB of float32)
MOODS = {
    'open': ('dawn', 0), 'ch1': ('focus', 1), 'ch2': ('gravity', 2), 'ch3': ('sift', 3),
    'ch4': ('resolve', 2), 'ch5': ('nocturne', 1), 'ch6': ('focus', 0), 'ch7': ('gravity', 3),
    'close': ('dawn', 2),
}
BED_GAIN = 0.105          # K2: was 0.055 (-25 dBFS) — the beds were inaudible under
                          # speech; -19 dBFS peak keeps the score present, never masking
DUCK = 0.45               # K2: was 0.72 — a -24 dB duck erased the beds; -8 dB keeps
                          # the voice fully intelligible with the mood still audible
CARD_BED = True           # K3/A2: the bed plays through the 2.2 s chapter cards
                          # (was: silence for the whole card span at every chapter)
CHORDS = [(73.42, 110.0, 146.83, 220.0), (58.27, 87.31, 116.54, 174.61),
          (87.31, 130.81, 174.61, 261.63), (65.41, 98.0, 130.81, 196.0)]
BAR = 14.0


def _load_bed(path: str) -> np.ndarray:
    with wave.open(path, 'rb') as w:
        nch, sw, sr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(nf)
    assert sw == 2, f'{path}: expected 16-bit PCM'
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        pcm = pcm.reshape(-1, nch).mean(axis=1)
    if sr != SR:                      # resample with ffmpeg if the rate differs
        import subprocess
        p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1',
                            '-ar', str(SR), '-'], capture_output=True, check=True)
        pcm = np.frombuffer(p.stdout, dtype=np.float32).copy()
    peak = np.abs(pcm).max()
    return pcm / max(peak, 1e-6)


class Beds:
    """Loads each chapter's mood loop once (12.3 s at 24 kHz -> resampled, ~2 MB)."""

    def __init__(self, beds_dir: str):
        self.dir = beds_dir
        self.cache: dict[str, np.ndarray] = {}
        self.ok = os.path.isdir(beds_dir) and bool([f for f in os.listdir(beds_dir)
                                                    if f.startswith('sf2-')]) if os.path.isdir(beds_dir) else False

    def _loop(self, ch_id: str) -> np.ndarray | None:
        mood, var = MOODS.get(ch_id, ('dawn', 0))
        path = os.path.join(self.dir, f'sf2-{mood}-{var}.wav')
        if path in self.cache:
            return self.cache[path]
        if not os.path.exists(path):
            alts = sorted(f for f in os.listdir(self.dir) if f.startswith(f'sf2-{mood}-'))
            if not alts:
                alts = sorted(f for f in os.listdir(self.dir) if f.startswith('sf2-'))
            if not alts:
                self.cache[path] = None
                return None
            path = os.path.join(self.dir, alts[0])
        pcm = _load_bed(path)
        self.cache[path] = pcm
        return pcm

    def segment(self, ch_id: str, start: int, n: int, fade_in: bool = False, fade_out: bool = False) -> np.ndarray:
        """Chapter bed samples [start, start+n) — seamless loop of the mood wav."""
        src = self._loop(ch_id)
        if src is None or n <= 0:
            return np.zeros(n, dtype=np.float32)
        idx = (np.arange(start, start + n, dtype=np.int64) % len(src))
        out = src[idx].copy()
        for p in np.where(np.diff(idx) < 0)[0]:      # U-10: micro-fade at the loop seam (declick)
            f = int(min(1400, p, n - p - 1))
            if f > 0:
                out[p - f:p] *= np.linspace(1.0, 0.25, f, dtype=np.float32)
                out[p + 1:p + 1 + f] *= np.linspace(0.25, 1.0, f, dtype=np.float32)
        f = min(12000, n // 3)
        if f > 0 and fade_in:          # soften the chapter start
            out[:f] *= np.linspace(0, 1, f, dtype=np.float32)
        if f > 0 and fade_out:         # soften the chapter end
            out[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
        return out


def _pad_segment(gstart: int, n: int) -> np.ndarray:
    """The repo's D-minor pad (timeline.music_bed chords), computed chunk-locally."""
    t = (np.arange(gstart, gstart + n, dtype=np.float32)) / SR
    out = np.zeros(n, dtype=np.float32)
    for i in range(int(gstart / SR // BAR), int((gstart + n) / SR // BAR) + 2):
        s0, s1 = int(i * BAR * SR), int((i + 1) * BAR * SR)
        a, b = max(s0, gstart), min(s1, gstart + n)
        if b <= a:
            continue
        seg = t[a - gstart:b - gstart] - t[a - gstart]
        env = np.clip(np.minimum(1, np.minimum(seg / 2.5, (s1 - s0) / SR - seg) / 2.5), 0, 1) ** 1.5
        sig = np.zeros(len(seg), dtype=np.float32)
        ch = CHORDS[i % len(CHORDS)]
        for k, f in enumerate(ch):
            amp = 0.5 if k == 0 else 0.3 if k < 3 else 0.14
            sig += amp * np.sin(2 * np.pi * f * seg + k) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * seg + k))
        out[a - gstart:b - gstart] += sig * env
    return out * 0.028


def _moving_max_env(x: np.ndarray, win: int, carry: float) -> np.ndarray:
    k = max(1, win)
    m = (len(x) // k) * k
    if m:
        e = np.concatenate([x[:m].reshape(m // k, k).max(axis=1).repeat(k),
                            np.full(len(x) - m, carry, dtype=np.float32)])
    else:
        e = np.full(len(x), carry, dtype=np.float32)
    return e


def _whoosh(n_at: int, seg_n: int) -> np.ndarray:
    """A short noise sweep: bright head fading darker — the entry wipe's sound (U-10)."""
    rng = np.random.default_rng(n_at)
    wn = rng.standard_normal(seg_n).astype(np.float32)
    dark = np.convolve(wn, np.ones(96, dtype=np.float32) / 96.0, mode='same')
    mix = np.linspace(0.85, 0.15, seg_n, dtype=np.float32)
    # BUGFIX: sin() goes negative over half the sweep; a negative base to a fractional
    # power is NaN, which poisoned every whoosh after its midpoint. Clamp to >= 0.
    env = np.maximum(np.sin(np.pi * np.arange(seg_n, dtype=np.float32) / max(1, seg_n - 1)), 0.0) ** 1.6
    return (wn * mix + dark * (1.0 - mix)) * env


def build_audio_chunked(tl: T.Timeline, tap_events, beds_dir: str | None,
                        wav_path: str) -> dict:
    """Narration + ducked chapter beds + contact taps + wipe whooshes, streamed chunk by chunk.

    tap_events: iterable of absolute times (floats, hard taps) or (time, kind) tuples
    where kind 'aim' plays the soft pointer tap and 'tap'/'touch' the contact tap.
    Returns {'peak': int, 'mode': str}; writes 16-bit stereo PCM to wav_path.
    """
    beds = Beds(beds_dir) if beds_dir else Beds.__new__(Beds)
    if beds_dir is None:
        beds.ok = False
    n_total = int(tl.duration * SR) + SR
    # sentence voice spans
    spans = []
    for run in tl.runs:
        for (t_rel, dur, text, words) in run.sentences:
            info = tl.tts.get(text) if tl.use_tts else None
            if info is None:
                continue
            spans.append((int(round((run.start + t_rel) * SR)), info['pcm'].astype(np.float32) / 32768.0))
    evs = []
    for x in tap_events:
        if isinstance(x, (tuple, list)):
            evs.append((float(x[0]), 'soft' if x[1] == 'aim' else 'hard'))
        else:
            evs.append((float(x), 'hard'))
    evs = sorted(evs)
    if os.environ.get('LEDGER_WHOOSH_CARDS'):       # U6/A-2/K-3: a whoosh per chapter card,
        _card_ts = [ch['card']['t'] for ch in tl.chapters if ch['card']]   # not per scene run
        whooshes = [int(round(ts * SR)) for ts in _card_ts if ts > 0.3]
    else:
        whooshes = [int(round(run.start * SR)) for run in tl.runs if run.start > 0.3]
    peak = 0.0
    env_carry = 0.0
    with wave.open(wav_path, 'wb') as fh:
        fh.setnchannels(2), fh.setsampwidth(2), fh.setframerate(SR)
        for g0 in range(0, n_total, CHUNK):
            n = min(CHUNK, n_total - g0)
            voice = np.zeros(n, dtype=np.float32)
            for (s, pcm) in spans:
                a, b = max(s - g0, 0), min(s - g0 + len(pcm), n)
                if b > a:
                    off = s - g0                      # pcm index of local sample a
                    voice[a:b] += pcm[a - off:b - off]
            bed = np.zeros(n, dtype=np.float32)
            if beds.ok:
                for ch in tl.chapters:
                    s0 = int(ch['start'] * SR)
                    e0 = min(int(ch['end'] * SR), n_total)
                    a, b = max(s0 - g0, 0), min(e0 - g0, n)
                    if b > a:
                        ch_start = g0 + a - s0
                        bed[a:b] += beds.segment(ch['id'], ch_start, b - a,
                                                 fade_in=(ch_start == 0),
                                                 fade_out=(g0 + b == e0))
                    # K3/A2/U4: the chapter card (2.2 s before ch['start']) plays the
                    # upcoming chapter's mood at a soft fade-in — no more dead air
                    if CARD_BED and ch.get('card'):
                        c0 = int(ch['card']['t'] * SR)
                        c1 = s0
                        a2, b2 = max(c0 - g0, 0), min(c1 - g0, n)
                        if b2 > a2:
                            seg = beds.segment(ch['id'], g0 + a2 - c0, b2 - a2, fade_in=(g0 + a2 == c0))
                            bed[a2:b2] += seg * np.linspace(0.4, 1.0, b2 - a2, dtype=np.float32)
                if CARD_BED and len(tl.chapters) > 1:
                    pass  # (card spans handled above; the film's tail keeps its fade)
            else:
                bed += _pad_segment(g0, n)
            env = _moving_max_env(np.abs(voice), int(SR * 0.25), env_carry)
            env_carry = float(env[-1]) if len(env) else 0.0
            duck = np.clip(env * 6.0, 0, 1)
            out = voice + bed * BED_GAIN * (1.0 - DUCK * duck)
            for (tt, kind) in evs:                    # U-10: hard contact taps, soft aim taps
                s = int(tt * SR)
                a, b = s - g0, min(s - g0 + int(0.09 * SR), n)
                if 0 <= a < b:
                    tt_arr = np.arange(b - a, dtype=np.float32) / SR
                    gain = 0.11 if kind == 'hard' else 0.05
                    out[a:b] += (np.sin(2 * np.pi * 240 * tt_arr) * 0.6 +
                                 np.sin(2 * np.pi * 240 * 2.7 * tt_arr) * 0.4) * np.exp(-tt_arr * 60) * gain
            for s in whooshes:                        # U-10: the wipe gets a sound
                a = s - g0
                if a >= n or a + int(0.38 * SR) <= 0:
                    continue
                b0 = min(a + int(0.38 * SR), n)
                lo, hi = max(a, 0), b0
                if hi > lo:
                    out[lo:hi] += _whoosh(s, hi - lo) * 0.045
            # BUGFIX: report the true peak (Python max() keeps 0.0 when NaN arrives,
            # which falsely reported audio_peak 0 on a full-NaN chunk) and never
            # write NaN samples into the wav.
            out = np.nan_to_num(out, nan=0.0, posinf=32767.0 / 32768.0, neginf=-32767.0 / 32768.0)
            peak = max(peak, float(np.abs(out).max()))
            stx = np.stack([out, out], axis=1)
            cpeak = float(np.abs(stx).max())
            if cpeak > 0.98:                     # A4: soft ceiling, no hard clip
                stx = stx * (0.98 / cpeak)
            st = np.clip(stx * 32768.0, -32768, 32767).astype(np.int16)
            fh.writeframes(st.tobytes())
    return {'peak': int(peak * 32768), 'mode': ('sf2-beds' if beds.ok else 'sine-pad')}
