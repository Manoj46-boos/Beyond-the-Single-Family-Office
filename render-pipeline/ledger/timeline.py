"""Timeline for the upgrade renderer: script -> narration -> word clock -> scene runs -> captions.

Narration is Edge TTS (free, no key): one clip per sentence, cached on disk, with WordBoundary
timings.  If the TTS service is unreachable the renderer falls back to an estimated word clock
(the same estimator the original engine uses) and renders a silent film plus an .srt, and says so
in the render report.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import subprocess

import numpy as np

SR = 48000
VOICE = os.environ.get('LEDGER_VOICE', 'en-US-AndrewNeural')
RATE = os.environ.get('LEDGER_RATE', '+4%')
SENTENCE_GAP = 0.24
DEFAULT_PAUSE = 0.5
CHAPTER_CARD = 2.2
END_HOLD = 7.0
FOCUS_TYPES = {'decisionLadder', 'threeWays', 'pillarTrio', 'trapdoorList', 'bessemerTimeline', 'playbookLadder'}

_SPLIT = re.compile(r'(?<=[.!?])["\u201d\u2019\']?\s+(?=[("\u201cA-Z0-9~$])')


def split_sentences(vo: str) -> list[str]:
    out = []
    for part in _SPLIT.split(vo.strip()):
        part = part.strip()
        if not part:
            continue
        # never split after initials / abbreviations: glue the fragment back
        if out and (re.search(r'(J\.P|U\.S|e\.g|i\.e|\b[A-Z])\.?$', out[-1]) or len(part.split()) < 2):
            out[-1] = out[-1] + ' ' + part
        else:
            out.append(part)
    return out


def _money(m: re.Match) -> str:
    s = m.group(0)
    if ',' in s:
        digits = s[1:].replace(',', '')
        name = {4: 'thousand', 5: 'thousand', 6: 'million', 7: 'million', 8: 'million', 9: 'billion', 10: 'billion', 11: 'billion', 12: 'billion'}.get(len(digits), '')
        lead = digits[:len(digits) - {'thousand': 3, 'million': 6, 'billion': 9}[name]]
        return f'{int(lead)} {name} dollars'
    mm = re.match(r'\$([0-9.]+)([MB])', s)
    if mm:
        num = mm.group(1).replace('.', ' point ')
        return f'{num} {"million" if mm.group(2) == "M" else "billion"} dollars'
    return s + ' dollars'


def say(text: str) -> str:
    """What the narrator reads (numbers spelled out so the voice never stumbles)."""
    t = text.replace('J.P.', 'J P')
    t = re.sub(r'\$[0-9][0-9,]{3,}', _money, t)
    t = re.sub(r'\$[0-9.]+[MB]\b', _money, t)
    t = t.replace('~½', ' about half ').replace('½', ' half ')
    t = re.sub(r'([0-9][0-9,]*),000\+', lambda m: m.group(1).replace(',', '') + ' thousand plus', t)
    t = re.sub(r'\b([0-9]{1,2}),000\b', r'\1 thousand', t)
    t = t.replace('%', ' percent').replace('→', ' to ').replace('·', ', ').replace('—', ', ').replace('–', ' to ')
    t = re.sub(r'\s+', ' ', t)
    return t.strip()


def est_words(text: str) -> tuple[list[tuple[float, float, str]], float]:
    """Estimated word clock: 180 + 38*letters ms per word, capped at 650 ms, 45 ms gaps."""
    out, t = [], 0.0
    for w in text.split():
        d = min(0.65, 0.18 + 0.038 * len(w))
        out.append((round(t, 3), round(d, 3), w))
        t += d + 0.045
    return out, t


def decode_pcm(mp3: bytes) -> np.ndarray:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         input=mp3, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16)


def trim(pcm: np.ndarray) -> tuple[np.ndarray, float]:
    """Cut leading silence (keep 60 ms) and trailing silence (keep 160 ms)."""
    a = np.abs(pcm.astype(np.int32))
    idx = np.where(a > 120)[0]
    if len(idx) == 0:
        return pcm[:SR // 10], 0.0
    s = max(0, idx[0] - int(0.06 * SR))
    e = min(len(pcm), idx[-1] + int(0.16 * SR))
    return pcm[s:e], s / SR


async def _one(text: str, cache: str, sem: asyncio.Semaphore) -> dict | None:
    import edge_tts
    key = hashlib.sha1(f'{VOICE}|{RATE}|{text}'.encode()).hexdigest()[:20]
    path = os.path.join(cache, key + '.json')
    if os.path.exists(path):
        return json.load(open(path, encoding='utf-8'))
    async with sem:
        for attempt in range(4):
            try:
                comm = edge_tts.Communicate(say(text), VOICE, rate=RATE, boundary='WordBoundary')
                audio, words = bytearray(), []
                async for c in comm.stream():
                    if c['type'] == 'audio':
                        audio += c['data']
                    elif c['type'] == 'WordBoundary':
                        words.append([c['offset'] / 1e7, c['duration'] / 1e7, c['text']])
                pcm, lead = trim(decode_pcm(bytes(audio)))
                if len(pcm) < 1200:
                    raise RuntimeError('empty clip')
                res = {'dur': len(pcm) / SR, 'words': [[round(max(0.0, w[0] - lead), 3), round(w[2 - 1], 3), w[2]] for w in words],
                       'text': text, 'lead': lead}
                with open(os.path.join(cache, key + '.pcm'), 'wb') as f:
                    f.write(pcm.tobytes())
                json.dump(res, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
                return res
            except Exception as e:      # noqa: BLE001 - any failure falls back / retries
                if attempt == 3:
                    print('tts failed:', type(e).__name__, str(e)[:80], '|', text[:50])
                    return None
                await asyncio.sleep(1.5 * (attempt + 1))


def synthesize(sentences: list[str], cache_dir: str, workers: int = 3) -> dict:
    """Return {sentence: info or None}.  Clips are cached, so re-renders do not call the service."""
    os.makedirs(cache_dir, exist_ok=True)
    uniq = list(dict.fromkeys(sentences))
    sem = asyncio.Semaphore(workers)

    async def run():
        return await asyncio.gather(*[_one(s, cache_dir, sem) for s in uniq])

    res = asyncio.run(run())
    out = dict(zip(uniq, res))
    for s, r in out.items():
        if r is not None:
            key = hashlib.sha1(f'{VOICE}|{RATE}|{s}'.encode()).hexdigest()[:20]
            r['pcm'] = np.frombuffer(open(os.path.join(cache_dir, key + '.pcm'), 'rb').read(), dtype=np.int16)
    return out


class Run:
    """One continuous scene: a beat, or consecutive focus-beats of the same type."""

    def __init__(self, beats: list, chapter: dict, start: float):
        self.beats, self.chapter, self.start = beats, chapter, start
        self.kind = beats[0]['type']
        self.sentences: list[tuple[float, float, str, list]] = []     # (t_rel, dur, text, words)
        self.words: list[tuple[float, float, str]] = []
        self.end = start
        self.scene = None

    @property
    def dur(self) -> float:
        return self.end - self.start

    def sentence_starts(self) -> list[float]:
        return [s[0] for s in self.sentences]


class Timeline:
    def __init__(self, script: dict, tts: dict | None, use_tts: bool):
        self.script = script
        self.use_tts = use_tts
        self.tts = tts or {}
        self.runs: list[Run] = []
        self.chapters: list[dict] = []
        self.captions: list[tuple[float, float, str, list]] = []
        t = 0.0
        self.tts_failed = 0
        for ci, ch in enumerate(script['chapters']):
            card = None
            if ci > 0:
                card = {'t': t, 'dur': CHAPTER_CARD, 'index': ci + 1, 'title': ch['title']}
                t += CHAPTER_CARD
            self.chapters.append({'index': ci, 'id': ch['id'], 'title': ch['title'], 'card': card, 'start': t})
            group: list = []
            for b in ch['beats']:
                if group and b['type'] == group[0]['type'] and b['type'] in FOCUS_TYPES:
                    group.append(b)
                    continue
                if group:
                    t = self._close(group, ch, t)
                group = [b]
            if group:
                t = self._close(group, ch, t)
            self.chapters[-1]['end'] = t
        self.duration = t + END_HOLD


def _place_words(self, run: Run, beat: dict, t: float) -> float:
    """Lay the beat's sentences on the clock; returns the new clock."""
    for text in split_sentences(beat['vo']):
        info = self.tts.get(text) if self.use_tts else None
        if info is not None:
            dur = info['dur']
            words = [(t + w[0], w[1], w[2]) for w in info['words']]
            if not words:                       # boundaries missing: scale the estimate to the real clip length
                est, est_dur = est_words(text)
                words = [(t + w[0] * dur / max(est_dur, 1e-3), w[1], w[2]) for w in est]
        else:
            self.tts_failed += 1
            est, dur = est_words(text)
            words = [(t + w[0], w[1], w[2]) for w in est]
        rel = [(round(w[0] - run.start, 3), w[1], w[2]) for w in words]
        run.sentences.append((round(t - run.start, 3), round(dur, 3), text, rel))
        run.words.extend(rel)
        self.captions.extend(self._chunks(text, rel))
        t += dur + SENTENCE_GAP
    return t


_FUNCTION = {'in', 'of', 'at', 'to', 'that', 'a', 'an', 'the', 'and', 'or', 'with', 'for', 'on', 'is', 'was', 'it', 'but', 'so',
             'because', 'if', 'when', 'than', 'as', 'not', 'into', 'from', 'by', 'this', 'these', 'those', 'you', 'your', 'we', 'they'}
_NUM = {'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety', 'hundred', 'thousand', 'million', 'billion',
        'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'percent', 'about', 'roughly'}


def best_break(toks: list[str]) -> int:
    """Index to start the next cue at: before the last function word, else before the last number word."""
    n = len(toks)
    for j in range(n - 2, max(1, n - 9), -1):
        if toks[j].lower().strip('.,;:') in _FUNCTION:
            return j
    for j in range(n - 2, max(1, n - 9), -1):
        if toks[j].lower().strip('.,;:') in _NUM and toks[j - 1].lower().strip('.,;:') not in _NUM:
            return j
    return n


def _chunks(text: str, words: list, max_chars: int = 54) -> list[tuple]:
    """Caption cues from the ORIGINAL sentence (punctuation kept), timed by the word clock.
    A cue breaks after punctuation once it is 20+ characters, and is forced at 66 characters.
    Cues shorter than 0.7 s are merged into the previous cue."""
    toks = text.split()
    if len(toks) == len(words):
        timed = list(zip(toks, words))
    else:                                   # word clock and text disagree: spread the time by estimated length
        est, total = est_words(text)
        out, acc = [], 0.0
        for tk in toks:
            d = min(0.65, 0.18 + 0.038 * len(tk))
            out.append((tk, (words[0][0] + (words[-1][0] + words[-1][1] - words[0][0]) * acc / max(total, 1e-3), d, tk)))
            acc += d + 0.045
        timed = out
    cues, cur, chars = [], [], 0
    for i, (tk, w) in enumerate(timed):
        cur.append((tk, w))
        chars += len(tk) + 1
        end_punct = bool(re.search(r'[.,;:!?\u2014\u2026]$', tk))
        last = i == len(timed) - 1
        if last or (chars >= 20 and end_punct):
            cues.append(cur)
            cur, chars = [], 0
        elif chars >= max_chars + 12:                      # forced break: back up to a phrase boundary
            j = best_break([c[0] for c in cur])
            cues.append(cur[:j])
            cur, chars = cur[j:], sum(len(c[0]) + 1 for c in cur[j:])
    out = []
    for c in cues:                          # merge flashes
        span = (c[-1][1][0] + c[-1][1][1]) - c[0][1][0]
        if out and span < 0.7 and len(' '.join(tk for tk, _ in out[-1] + c)) <= max_chars + 12:
            out[-1] = out[-1] + c
        else:
            out.append(c)
    res = []
    for c in out:
        t0, t1 = c[0][1][0], c[-1][1][0] + c[-1][1][1]
        res.append((t0, t1, ' '.join(tk for tk, _ in c), [w for _, w in c]))
    return res


Timeline._place_words = _place_words
Timeline._chunks = staticmethod(_chunks)


def _close(self, group: list, ch: dict, t: float) -> float:
    run = Run(group, ch, t)
    for b in group:
        pause = (b.get('pauseAfter') or DEFAULT_PAUSE * 1000) / 1000
        t = self._place_words(run, b, t)
        t += max(0.35, min(1.0, pause))
    run.end = t
    self.runs.append(run)
    return t


Timeline._close = _close


def build_timeline(script: dict, tts: dict | None, use_tts: bool) -> Timeline:
    return Timeline(script, tts, use_tts)


def build_audio(tl: Timeline, tap_times: list[float], music: bool = True, seed: int = 7) -> np.ndarray:
    """Full narration bed + optional generated music and tap ticks -> int16 stereo."""
    n = int(tl.duration * SR) + SR
    voice = np.zeros(n, dtype=np.float32)
    for run in tl.runs:
        for (t_rel, dur, text, words) in run.sentences:
            info = tl.tts.get(text) if tl.use_tts else None
            if info is None:
                continue
            s = int(round((run.start + t_rel) * SR))
            pcm = info['pcm'].astype(np.float32)
            e = min(n, s + len(pcm))
            voice[s:e] += pcm[:e - s]
    peak = np.abs(voice).max()
    if peak > 0:
        voice *= 0.89 * 32768 / max(peak, 1.0)
    out = voice
    if music:
        out = out + music_bed(n, seed) * 32768
    for tt in tap_times:
        out = out + tick(n, tt) * 32768
    st = np.stack([out, out], axis=1)
    return np.clip(st, -32768, 32767).astype(np.int16)


def music_bed(n: int, seed: int = 7) -> np.ndarray:
    """A quiet generated pad (sine partials, slow chord changes, soft pulse) at about -30 dBFS."""
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=np.float32) / SR
    # D minor colour: chords as (root, third, fifth, colour) in Hz
    chords = [(73.42, 110.0, 146.83, 220.0), (58.27, 87.31, 116.54, 174.61), (87.31, 130.81, 174.61, 261.63), (65.41, 98.0, 130.81, 196.0)]
    out = np.zeros(n, dtype=np.float32)
    bar = 14.0
    for i, ch in enumerate(chords * int(n / SR / bar / len(chords) + 2)):
        s0, s1 = int(i * bar * SR), int((i + 1) * bar * SR)
        if s0 >= n:
            break
        seg = t[s0:min(s1, n)] - t[s0]
        env = np.minimum(1, np.minimum(seg / 2.5, (min(s1, n) - s0) / SR - seg) / 2.5)
        env = np.clip(env, 0, 1) ** 1.5
        sig = np.zeros(len(seg), dtype=np.float32)
        for k, f in enumerate(ch):
            amp = 0.5 if k == 0 else 0.3 if k < 3 else 0.14
            sig += amp * np.sin(2 * np.pi * f * seg + k) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * seg + k))
        out[s0:s0 + len(seg)] += sig * env
    out *= 0.028
    # a soft heartbeat pulse every 2 s (barely audible, keeps long holds alive)
    ph = (t % 2.0)
    pulse_sig = np.sin(2 * np.pi * 55 * t) * np.exp(-ph * 9) * 0.012
    return out + pulse_sig.astype(np.float32)


def tick(n: int, at: float, freq: int = 240) -> np.ndarray:
    """A quiet wooden tap for character contact."""
    m = int(0.09 * SR)
    s = int(at * SR)
    if s < 0 or s >= n:
        return np.zeros(n, dtype=np.float32)
    tt = np.arange(m, dtype=np.float32) / SR
    sig = (np.sin(2 * np.pi * freq * tt) * 0.6 + np.sin(2 * np.pi * freq * 2.7 * tt) * 0.4) * np.exp(-tt * 60)
    out = np.zeros(n, dtype=np.float32)
    e = min(n, s + m)
    out[s:e] = sig[:e - s] * 0.11
    return out
