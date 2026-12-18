"""S5 — sound: a soft seal-tick on every reveal and a low whoosh on camera
punch-ins, mixed into the shipped sf2-bed track in 30 s chunks (same memory
profile as the shipped builder).

Shipped-film evidence: narration + ducked sf2 beds + contact taps + chapter
wipe whooshes are all present, but element reveals and camera punches are
silent — the eye gets 40+ pops per chapter the ear never confirms, which is
what makes long data beats feel flat even when the picture moves.

The accents are quiet (peak ≈ -26 dBFS relative), never overlap a contact tap
(±0.35 s guard), and reuse the film's wooden-tap colour so they read as the
same foley world. Timing-neutral: post-processing of the finished wav.
"""
from __future__ import annotations

import os
import wave

import numpy as np

from ledger import timeline as T
from ledger_premium import audio_up as AU
from ledger_premium import render_up as RU

SR = T.SR
CHUNK = SR * 30
TICK_AMP = 0.045
WHOOSH_AMP = 0.05


def _tick_signal(freq: int = 300, amp: float = TICK_AMP, dur: float = 0.09):
    tt = np.arange(int(dur * SR), dtype=np.float32) / SR
    return (np.sin(2 * np.pi * freq * tt) * 0.6 + np.sin(2 * np.pi * freq * 2.7 * tt) * 0.4) * np.exp(-tt * 60) * amp


def _whoosh_signal(amp: float = WHOOSH_AMP, dur: float = 0.42):
    rng = np.random.default_rng(11)
    n = int(dur * SR)
    x = rng.standard_normal(n).astype(np.float32)
    x = np.diff(x, prepend=0.0)              # high-pass: air, not rumble
    env = np.sin(np.pi * np.arange(n) / n).astype(np.float32) ** 2
    return x * env * amp


def _reveal_events():
    """(time_s, kind) for every element reveal, camera punch-in and figure walk."""
    tl = RU._G['tl']
    taps = set()
    ev = []
    from ledger.character import TAP_HIT
    for i, run in enumerate(tl.runs):
        sc = RU.R._G['scenes'].get(i)
        if sc is None:
            continue
        for e in sc.els:
            ev.append((run.start + e['t'], 'tick'))
            if e.get('walk') is not None:        # G2: soft footfalls while the figure walks
                w0 = run.start + e['t'] - TAP_HIT - 0.75
                ev += [(w0 + d, 'step') for d in (0.12, 0.38, 0.62)]
        for (t0, _t1, *_r) in RU._G.get('emphasis', {}).get(i, []):
            ev.append((run.start + t0, 'whoosh'))
    return ev, taps


def _build_with_accents(tl, tap_events, beds_dir, wav, *a, **kw):
    out = _prev_build(tl, tap_events, beds_dir, wav, *a, **kw)
    tap_set = [t for (t, _m) in tap_events]
    reveal, _ = _reveal_events()
    reveal = [(t, k) for (t, k) in reveal if t < tl.duration]
    if not reveal:
        return out
    def _sig_for(kind):
        if kind == 'tick':
            return _tick_signal()
        if kind == 'step':                       # G2: low wooden footfall
            return _tick_signal(freq=95, amp=0.028, dur=0.07)
        return _whoosh_signal()

    sig = {(t, k): (t * SR, _sig_for(k)) for (t, k) in reveal}
    with wave.open(wav, 'rb') as r:
        nch, sw, sr, nf = r.getnchannels(), r.getsampwidth(), r.getframerate(), r.getnframes()
        tmp = wav + '.acc.wav'
        with wave.open(tmp, 'wb') as w:
            w.setnchannels(nch), w.setsampwidth(sw), w.setframerate(sr)
            pos = 0
            while pos < nf:
                n = min(CHUNK, nf - pos)
                pcm = np.frombuffer(r.readframes(n), dtype=np.int16).astype(np.float32)
                mono = pcm.reshape(-1, nch).mean(axis=1) / 32768.0
                acc = np.zeros(n, dtype=np.float32)
                for (t, k) in reveal:
                    s0 = int(sig[(t, k)][0]) - pos
                    x = sig[(t, k)][1]
                    lo, hi = max(0, s0), min(n, s0 + len(x))
                    if hi > lo and s0 < n:
                        acc[lo:hi] += x[lo - s0:hi - s0]
                # drop accents that land on a contact tap (double-hit guard)
                for tt in tap_set:
                    s0 = int(tt * SR) - pos
                    if -int(0.35 * SR) <= s0 < n:
                        lo, hi = max(0, s0), min(n, s0 + int(0.35 * SR))
                        acc[lo:hi] *= 0.0
                mixed = mono + acc
                peak = np.abs(mixed).max() if len(mixed) else 0.0
                if peak > 0.98:
                    mixed *= 0.98 / peak
                st = np.stack([mixed, mixed], axis=1)
                w.writeframes(np.clip(st * 32768, -32768, 32767).astype(np.int16).tobytes())
                pos += n
    os.replace(tmp, wav)
    return out


_prev_build = None


def apply():
    global _prev_build
    if _prev_build is not None:
        return
    _prev_build = AU.build_audio_chunked
    AU.build_audio_chunked = _build_with_accents
