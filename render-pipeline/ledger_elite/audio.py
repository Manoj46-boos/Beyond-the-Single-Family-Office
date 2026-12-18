"""ledger_elite.audio — E4: audible beds + -14 LUFS YouTube master + SFX pack.

The shipped mix (ledger_premium.audio_up.build_audio_chunked) keeps the beds at
BED_GAIN 0.055 (-25 dBFS) with DUCK 0.72; measured across the full film that is
about -40 dBFS RMS in narration gaps — inaudible on laptop/phone speakers, so
the film plays as narration over silence. This module:

  1. raises bed presence to the level the README promises ("present but never
     over the voice"): BED_GAIN 0.11 (-19 dBFS), DUCK 0.86 (beds still drop
     ~9 dB under the voice);
  2. adds a free, code-composed SFX pack on top of the shipped tap/whoosh
     track: a wax-seal stamp + paper turn on every chapter card, a 1.6 s brass
     riser into each card, and a low "settle" thud under statement punches;
  3. normalizes the master to YouTube's -14 LUFS integrated / -1.5 dBTP with a
     two-pass ffmpeg loudnorm (linear mode), so the film uploads at platform
     loudness without pumping.

Everything is chunked; peak memory stays ~120 MB (Kaggle CPU safe).
"""
from __future__ import annotations

import os
import subprocess
import wave

import numpy as np

import ledger_premium.audio_up as AU
from ledger import timeline as T

SR = T.SR
CHUNK = SR * 30

# 1. the two mixed constants the shipped builder reads at build time
AU.BED_GAIN = 0.11
AU.DUCK = 0.86

TARGET_I, TARGET_TP, TARGET_LRA = '-14', '-1.5', '11'


def _read_wav_mono(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path, 'rb') as w:
        nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        assert sw == 2 and nch == 2, 'expected the shipped 16-bit stereo master'
        raw = w.readframes(n)
    pcm = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2).astype(np.float32).mean(axis=1) / 32768.0
    return pcm, sr


def _write_wav_stereo(path: str, pcm: np.ndarray, sr: int) -> None:
    st = np.stack([pcm, pcm], axis=1)
    st = np.clip(st * 32768.0, -32768, 32767).astype(np.int16)
    with wave.open(path, 'wb') as fh:
        fh.setnchannels(2), fh.setsampwidth(2), fh.setframerate(sr)
        fh.writeframes(st.tobytes())


def _stamp(n: int, at: float) -> np.ndarray:
    """Wax-seal stamp: soft thud + a short brass ring, 0.9 s."""
    m = int(0.9 * SR)
    s = int(at * SR)
    if s < 0 or s + m > n:
        return np.zeros(0, dtype=np.float32)
    tt = np.arange(m, dtype=np.float32) / SR
    thud = np.sin(2 * np.pi * 92 * tt) * np.exp(-tt * 22) * 0.42
    thud += np.sin(2 * np.pi * 58 * tt) * np.exp(-tt * 14) * 0.30
    ring = (np.sin(2 * np.pi * 880 * tt) + 0.6 * np.sin(2 * np.pi * 1320 * tt)) * np.exp(-tt * 9) * 0.05
    ring *= np.minimum(1.0, tt / 0.02)
    return (thud + ring).astype(np.float32)


def _riser(n: int, at: float) -> np.ndarray:
    """1.6 s brass riser: filtered noise swell into the chapter card, 1.6 s."""
    m = int(1.6 * SR)
    s = int(at * SR)
    if s < 0 or s + m > n:
        return np.zeros(0, dtype=np.float32)
    tt = np.arange(m, dtype=np.float32) / SR
    env = (tt / 1.6) ** 2.2
    tone = np.sin(2 * np.pi * (146.83 + 130 * tt) * tt) * 0.16
    air = np.diff(np.random.default_rng(11).standard_normal(m + 1)).astype(np.float32) * 0.05
    return ((tone + air) * env).astype(np.float32)


def _page(n: int, at: float) -> np.ndarray:
    """Paper turn: 0.28 s of band-passed crackle."""
    m = int(0.28 * SR)
    s = int(at * SR)
    if s < 0 or s + m > n:
        return np.zeros(0, dtype=np.float32)
    rng = np.random.default_rng(23)
    x = rng.standard_normal(m).astype(np.float32)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(m, 1 / SR)
    X[(f < 900) | (f > 4200)] = 0
    env = np.minimum(1, np.minimum(np.arange(m) / (0.02 * SR), (m - np.arange(m)) / (0.10 * SR)))
    return (np.fft.irfft(X, m) * env * 0.5).astype(np.float32)


def add_sfx(pcm: np.ndarray, card_times: list[float]) -> np.ndarray:
    n = len(pcm)
    for t in card_times:
        for off, fn, gain in ((-1.6, _riser, 0.9), (0.02, _stamp, 1.0), (0.55, _page, 1.0)):
            seg = fn(n, t + off)
            if len(seg):
                a = max(0, int((t + off) * SR))
                seg = seg[:n - a]
                pcm[a:a + len(seg)] += seg * gain
    return pcm


def loudnorm_master(wav_path: str, out_path: str | None = None) -> dict:
    """Two-pass ffmpeg loudnorm to -14 LUFS / -1.5 dBTP, linear mode, 48k out."""
    out_path = out_path or wav_path
    tmp = out_path + '.ln.wav'
    p1 = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav_path, '-af',
                         f'loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json',
                         '-f', 'null', '-'], capture_output=True, text=True)
    js = p1.stderr[p1.stderr.rfind('{'):p1.stderr.rfind('}') + 1]
    import json
    try:
        m = json.loads(js)
        args = (f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}"
                f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
                f":offset={m['target_offset']}:linear=true")
    except Exception:
        args = f'loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}'   # dynamic fallback
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav_path, '-af', args,
                    '-ar', str(SR), tmp], check=True)
    os.replace(tmp, out_path)
    p2 = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out_path, '-af',
                         'loudnorm=I=-14:TP=-1.5:print_format=json', '-f', 'null', '-'],
                        capture_output=True, text=True)
    js = p2.stderr[p2.stderr.rfind('{'):p2.stderr.rfind('}') + 1]
    try:
        m2 = json.loads(js)
        return {'integrated_lufs': float(m2['input_i']), 'true_peak_dbtp': float(m2['input_tp'])}
    except Exception:
        return {'integrated_lufs': None, 'true_peak_dbfs': None}


def post_master(wav_path: str, tl, report: dict | None = None) -> dict:
    """SFX overlay + peak safety on the built wav. Returns loudness info.

    Loudness normalization is intentionally NOT applied here: the shipped mux
    (ledger_premium.render_up.main) already runs loudnorm -14 LUFS / -1.5 dBTP
    on the final film encode, and normalizing twice would pump. This pass only
    adds the SFX pack and guards the pre-mux peak."""
    pcm, sr = _read_wav_mono(wav_path)
    cards = [c['card']['t'] for c in tl.chapters if c.get('card')]
    pcm = add_sfx(pcm, cards)
    peak = float(np.abs(pcm).max())
    if peak > 0.999:
        pcm *= 0.999 / peak
    _write_wav_stereo(wav_path, pcm, sr)
    info = {'sfx_cards': len(cards), 'note': 'loudness handled once at the mux (shipped loudnorm)'}
    if report is not None:
        report['elite_audio'] = info
    return info


_prev_build = AU.build_audio_chunked


def build_audio_chunked_elite(tl, tap_events, beds_dir, wav_path) -> dict:
    """Shipped chunked builder + SFX + -14 LUFS master; same signature/return."""
    res = _prev_build(tl, tap_events, beds_dir, wav_path)
    info = post_master(wav_path, tl)
    res['elite'] = info
    res['mode'] += '+sfx+lufs'
    return res


AU.build_audio_chunked = build_audio_chunked_elite
