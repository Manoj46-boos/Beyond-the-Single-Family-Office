"""Frame renderer: scenes -> ffmpeg segments (one per chapter) -> concat -> narration, music and tap track.

    python -m ledger.render [--from S] [--to S] [--workers N] --out DIR --name FILE

Every scene is drawn by the same code the layout checker tests, so a contact gesture in a scene
is also a tap on the audio track. Captions sit in the band the layout system keeps free."""
import argparse
import json
import os
import subprocess
import time
import wave
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import ImageDraw

from . import timeline as T
from .adapter import plan_for
from .scenes import FPS, make_scene
from .scenes_b import ChapterCard
from .style import Canvas, PAL, background, font, text_width, wrap

W, H = 1920, 1080
CAP_W, CAP_Y = 1560.0, 946.0            # caption measure and baseline of a one-line cue
_G: dict = {}


def load(pkg: str) -> T.Timeline:
    """Narration clock from the cached voice clips; captions re-timed to absolute seconds."""
    script = json.load(open(os.path.join(pkg, 'film_script.json'), encoding='utf-8'))
    beats = [b for c in script['chapters'] for b in c['beats']]
    sents = [s for b in beats for s in T.split_sentences(b['vo'])]
    tl = T.Timeline(script, T.synthesize(sents, os.path.join(pkg, 'tts_cache')), True)
    cues = []
    for run in tl.runs:
        for (_, _, text, words) in run.sentences:
            for c in tl._chunks(text, words):
                cues.append((run.start + c[0], run.start + c[1], c[2], [(run.start + w[0], w[1], w[2]) for w in c[3]]))
    _G.update(tl=tl, cues=cues, cue_starts=[c[0] for c in cues], scenes={}, cards={})
    return tl


def _init(pkg: str):
    load(pkg)


def scene_at(tl: T.Timeline, t: float):
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
    if i not in _G['scenes']:
        run = tl.runs[i]
        _G['scenes'][i] = make_scene(run, plan_for(run), run.chapter['title'])
    return _G['scenes'][i]


def card_at(tl: T.Timeline, t: float):
    for ch in tl.chapters:
        c = ch['card']
        if c and c['t'] <= t < c['t'] + c['dur']:
            if ch['index'] not in _G['cards']:
                _G['cards'][ch['index']] = ChapterCard(c, ch['title'])
            return _G['cards'][ch['index']]
    return None


def caption(cv, t: float):
    cues, starts = _G['cues'], _G['cue_starts']
    k = bisect_right(starts, t) - 1
    if k < 0 or t >= cues[k][1] + 0.05:
        return
    _, _, text, words = cues[k]
    size, lines = 48, wrap(text, font('ui', 600, 48), CAP_W)
    if len(lines) > 2:
        size, lines = 44, wrap(text, font('ui', 600, 44), CAP_W)
    f, L, n, lead = font('ui', 600, size), cv.layer(), 0, size * 1.2
    y0 = CAP_Y - (len(lines) - 1) * lead / 2
    for li, ln in enumerate(lines[:3]):
        parts = ln.split()
        x = (W - (sum(text_width(p, f) for p in parts) + text_width(' ', f) * (len(parts) - 1))) / 2
        for p in parts:
            w = words[n] if n < len(words) else None
            n += 1
            live = w is not None and w[0] <= t < w[0] + w[1] + 0.06        # the word being spoken
            L.text(x, y0 + li * lead, p, 'ui', 600, size, 'brass_hi' if live else 'ivory', anchor='ls', claim=False, shadow=True)
            x += text_width(p, f) + text_width(' ', f)
    L.commit()


def frame(tl: T.Timeline, t: float, chrome: bool = True):
    """One 1920x1080 frame at absolute time t."""
    cv = Canvas(background('neutral'))
    card = card_at(tl, t)
    if card is not None:
        card.draw(cv, t)
    else:
        scene_at(tl, t).draw(cv, t)
    if chrome:
        if card is None:
            ch = next((c for c in tl.chapters if c['start'] <= t < c['end']), tl.chapters[-1])
            L = cv.layer()
            L.text(1848, 60, f"CHAPTER {ch['index'] + 1} / 9  ·  {ch['title']}".upper(), 'ui', 700, 40, 'ink_faint', anchor='rs', claim=False)
            L.commit()
        caption(cv, t)
    img = cv.rgb()
    if chrome:                                   # watch progress
        ImageDraw.Draw(img).rectangle([0, 0, int(W * min(1.0, t / tl.duration)), 6], fill=PAL['brass'])
    return img


def _segment(job):
    ci, t0, t1, path = job
    tl = _G.get('tl') or load(_G['pkg'])
    f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_start = time.time()
    for i in range(f0, f1):
        ff.stdin.write(frame(tl, i / FPS).tobytes())
    ff.stdin.close()
    rc = ff.wait()
    taps = sorted(tt for sc in list(_G['scenes'].values()) + list(_G['cards'].values())
                  for tt, m in sc.events if m in ('tap', 'touch') and t0 <= tt < t1)
    return {'from': round(t0, 2), 'to': round(t1, 2), 'frames': f1 - f0, 'render_s': round(time.time() - t_start, 1), 'ffmpeg': rc, 'taps': taps}


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--from', dest='t_from', type=float, default=0.0, help='start time in seconds')
    ap.add_argument('--to', dest='t_to', type=float, default=None, help='end time in seconds (default: full film)')
    ap.add_argument('--workers', type=int, default=max(1, min(4, os.cpu_count() or 1)))
    ap.add_argument('--out', default='out')
    ap.add_argument('--name', default='the-private-ledger')
    ap.add_argument('--thumb-run', type=int, default=0, help='run index used for the thumbnail')
    a = ap.parse_args(argv)
    pkg = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _G['pkg'] = pkg
    tl = load(pkg)
    t1 = tl.duration if a.t_to is None else min(a.t_to, tl.duration)
    os.makedirs(a.out, exist_ok=True)
    cuts = {a.t_from, t1}
    for ch in tl.chapters:                       # never start a segment inside a scene
        for edge in (ch['start'], ch['card']['t'] if ch['card'] else None):
            if edge is not None and a.t_from < edge < t1:
                cuts.add(edge)
    cuts = sorted(cuts)
    jobs = [(i, cuts[i], cuts[i + 1], os.path.join(a.out, f'seg{i:02d}.mp4')) for i in range(len(cuts) - 1)]
    t_start = time.time()
    with ProcessPoolExecutor(max_workers=min(a.workers, len(jobs)), initializer=_init, initargs=(pkg,)) as ex:
        res = list(ex.map(_segment, jobs))
    segs = os.path.join(a.out, 'segments.txt')
    with open(segs, 'w', encoding='utf-8') as fh:
        fh.write(''.join(f"file '{os.path.abspath(j[3])}'\n" for j in jobs))
    silent = os.path.join(a.out, 'video_silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', segs, '-c', 'copy', silent], check=True)
    taps = sorted(tt for r in res for tt in r['taps'])
    pcm = T.build_audio(tl, taps)
    wav = os.path.join(a.out, 'audio.wav')
    with wave.open(wav, 'wb') as fh:
        fh.setnchannels(2), fh.setsampwidth(2), fh.setframerate(T.SR), fh.writeframes(pcm.tobytes())
    final = os.path.join(a.out, f'{a.name}.mp4')
    # J1/U1: input-side trim for both streams — output-side -ss/-t with `-c:v copy`
    # dropped packets in ffmpeg 7.1 (empty files / truncated video).  U5: loudnorm.
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error',
                    '-ss', f'{a.t_from:.3f}', '-t', f'{t1 - a.t_from:.3f}', '-i', silent,
                    '-ss', f'{a.t_from:.3f}', '-t', f'{t1 - a.t_from:.3f}', '-i', wav,
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-movflags', '+faststart', final], check=True)
    with open(os.path.join(a.out, f'{a.name}.srt'), 'w', encoding='utf-8') as fh:
        fh.write(''.join(f'{n + 1}\n{srt_time(c[0] - a.t_from)} --> {srt_time(c[1] - a.t_from)}\n{c[2]}\n\n'
                         for n, c in enumerate(c for c in _G['cues'] if a.t_from <= c[0] < t1)))
    run = tl.runs[max(0, min(a.thumb_run, len(tl.runs) - 1))]
    frame(tl, run.start + run.dur * 0.62, chrome=False).save(os.path.join(a.out, f'{a.name}_thumbnail.jpg'), quality=92)
    frames = sum(r['frames'] for r in res)
    report = {'duration_s': round(t1 - a.t_from, 2), 'frames': frames, 'size': f'{W}x{H}', 'fps': FPS, 'taps': len(taps),
              'render_s': round(time.time() - t_start, 1), 'ms_per_frame': round(1000 * sum(r['render_s'] for r in res) / max(1, frames), 1),
              'audio_peak': int(np.abs(pcm).max()), 'segments': res}
    json.dump(report, open(os.path.join(a.out, 'render_report.json'), 'w', encoding='utf-8'), indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != 'segments'}))
    return 0 if all(r['ffmpeg'] == 0 for r in res) else 1


if __name__ == '__main__':
    raise SystemExit(main())
