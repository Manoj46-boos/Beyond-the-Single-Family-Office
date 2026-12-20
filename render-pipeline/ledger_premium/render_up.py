"""Premium renderer: the repo's timeline + upgraded scenes + camera emphasis + post effects.

    python -m ledger_premium.render_up [--from S] [--to S] [--workers N] --out DIR --name FILE

Camera emphasis: within any scene run, every element reveal gets a ~4 s
punch-in that centres the element (cam_scale 1.14), eases in over 0.5 s and
releases over 0.6 s — the frame keeps changing even when the drawing is
static. Runs whose scenes already fill the board (statement, myth, prompt,
end, presenter) are excluded.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
import wave
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import numpy as np
from PIL import Image, ImageDraw

from ledger import render as R
from ledger import timeline as T
from ledger.scenes import FPS, GROUND, Scene
from ledger.style import Canvas, H, PAL, W, background, clamp01, ease_in_out, ease_out_cubic, font, text_width, wrap

from . import scenes_fix  # noqa: F401  (applies the scene patches on import)
from .scenes_fix import plan_for_fixed
from .upgrades import apply_grain, grain_plate, light_sweep, entry_wipe

CAM_EMPHASIS_EXCLUDE = {'bigText', 'host', 'mythStrike', 'commentPrompt', 'endScreen', 'stampCard'}
_G: dict = {}


def load(pkg: str) -> T.Timeline:
    if os.environ.get('LEDGER_TTS', '1') != '0':
        try:
            import edge_tts  # noqa: F401
            tl = R.load(pkg)
        except ImportError:
            tl = _load_estimated(pkg)
    else:
        tl = _load_estimated(pkg)
    # re-plan every scene with the fixed adapter (duplicate badge numbering)
    R.plan_for = plan_for_fixed
    R._G['scenes'] = {}
    # pre-build every scene once so camera-emphasis windows can read the elements
    for i, run in enumerate(tl.runs):
        R._G['scenes'][i] = R.make_scene(run, plan_for_fixed(run), run.chapter['title'])
    _G['emphasis'] = _build_emphasis(tl)
    _G['tl'] = tl
    return tl


def _load_estimated(pkg: str) -> T.Timeline:
    """Offline timeline: the repo's estimated word clock + cues (no network TTS)."""
    script = json.load(open(os.path.join(pkg, 'film_script.json'), encoding='utf-8'))
    tl = T.Timeline(script, None, False)
    cues = []
    for run in tl.runs:
        for (_, _, text, words) in run.sentences:
            for c in tl._chunks(text, words):
                cues.append((run.start + c[0], run.start + c[1], c[2],
                             [(run.start + w[0], w[1], w[2]) for w in c[3]]))
    R._G.update(tl=tl, cues=cues, cue_starts=[c[0] for c in cues], scenes={}, cards={})
    return tl


def _build_emphasis(tl: T.Timeline) -> dict[int, list[tuple[float, float, float, float, float]]]:
    """per-run list of (t_in, t_out, cx, cy, scale) camera windows."""
    out: dict[int, list] = {}
    for i, run in enumerate(tl.runs):
        if run.kind in CAM_EMPHASIS_EXCLUDE:
            continue
        sc = R._G['scenes'].get(i)
        wins = []
        for e in getattr(sc, 'els', []):
            x0, y0, x1, y1 = e['rect']
            w, h = x1 - x0, y1 - y0
            if w > 1100 or h > 480 or h < 40:        # board-wide or tiny: skip
                continue
            dur = min(4.0, max(2.2, run.dur / max(1, len(sc.els)) - 1.0))
            wins.append((e['t'] - 0.25, min(e['t'] - 0.25 + dur, run.dur - 1.2),
                         (x0 + x1) / 2, (y0 + y1) / 2, 1.08))
        out[i] = wins
    return out


def _cam_for(tl: T.Timeline, t_abs: float) -> tuple[float, float, float]:
    """(scale, dx, dy) camera override for absolute time t."""
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t_abs)
    run = tl.runs[i]
    t = t_abs - run.start
    best = None
    for (t0, t1, cx, cy, s) in _G.get('emphasis', {}).get(i, []):
        if t0 <= t <= t1:
            u = clamp01((t - t0) / 0.5)
            v = clamp01((t1 - t) / 0.6)
            k = ease_in_out(min(u, v))
            best = (1.0 + (s - 1.0) * k, cx, cy)
            break
    if best is None:
        return (1.0, 0.0, 0.0)
    s, cx, _cy = best
    dx = 960 - cx * s
    # vertical: NO pan — at s<=1.08 the title band and the presenter's floor both
    # stay inside the safe area / clear of the caption band (verified by sweep).
    dy = 0.0
    # horizontal: pan is clamped so the board AND the presenter (x ~190..410 at
    # scale 1.3) both stay in frame — a punch-in may drift, never cut anything off.
    m = 40.0
    dx = max(770 * s - 920 + m, min(dx, 864 - 824 * s - m))
    return (s, dx, dy)


def frame_up(tl: T.Timeline, t: float, chrome: bool = True) -> Image.Image:
    """One upgraded 1920x1080 frame at absolute time t."""
    # A-08: one accent per chapter — the lamp pool (and the kicker rule) carry it
    ch_i = next((c['index'] for c in tl.chapters if c['start'] <= t < c.get('end', 1e18)), 0)
    accent = ('brass', 'up', 'down', 'up', 'brass', 'down', 'brass', 'down', 'brass')[ch_i % 9]
    cv = Canvas(background('neutral', accent=accent))
    s, dx, dy = _cam_for(tl, t)
    card = R.card_at(tl, t)
    i = max(k for k, r in enumerate(tl.runs) if r.start <= t)
    t_rel = t - tl.runs[i].start
    sc_kind = None
    if card is not None:
        card.draw(cv, t)
    else:
        sc = R.scene_at(tl, t)
        sc_kind = getattr(sc, 'plan', {}).get('kind')
        sc._cam_override = (s, dx, dy) if (s, dx, dy) != (1.0, 0.0, 0.0) else None
        sc.draw(cv, t)
        sc._cam_override = None
    if chrome:
        if card is None and sc_kind not in ('statement', 'end'):
            # G-18: chapter chrome hidden on statement and end frames (it competed there)
            ch = next((c for c in tl.chapters if c['start'] <= t < c['end']), tl.chapters[-1])
            L = cv.layer()
            L.text(1848, 60, f"CHAPTER {ch['index'] + 1} / 9  ·  {ch['title']}".upper(),
                   'ui', 700, 40, 'ink_faint', anchor='rs', claim=False)
            L.commit()
        img = cv.rgb() if card is not None else entry_wipe(cv.rgb(), t_rel)
        img = light_sweep(img, t)
        _caption(img, t)
    else:
        img = light_sweep(cv.rgb(), t)
    # G-18: the fake progress bar is gone — YouTube's player renders the real one
    return img


def _caption(img: Image.Image, t: float):
    """Caption drawn straight onto the composited frame (kept from the repo, word-live highlight)."""
    cues, starts = R._G['cues'], R._G['cue_starts']
    k = bisect_right(starts, t) - 1
    if k < 0 or t >= cues[k][1] + 0.05:
        return
    _, _, text, words = cues[k]
    size, lines = 48, wrap(text, font('ui', 600, 48), R.CAP_W)
    if len(lines) > 2:
        size, lines = 44, wrap(text, font('ui', 600, 44), R.CAP_W)
    f, n = font('ui', 600, size), 0
    lead = size * 1.2
    y0 = R.CAP_Y - (len(lines) - 1) * lead / 2
    d = ImageDraw.Draw(img)
    for li, ln in enumerate(lines[:3]):
        parts = ln.split()
        x = (W - (sum(text_width(p, f) for p in parts) + text_width(' ', f) * (len(parts) - 1))) / 2
        for p in parts:
            w = words[n] if n < len(words) else None
            n += 1
            live = w is not None and w[0] <= t < w[0] + w[1] + 0.06
            col = PAL['brass_hi'] if live else PAL['ivory']
            d.text((x - 1, y0 + li * lead + 3), p, font=f, fill=(10, 14, 22, 110), anchor='ls')
            d.text((x, y0 + li * lead), p, font=f, fill=(*col, 255), anchor='ls')
            x += text_width(p, f) + text_width(' ', f)


def _grain(img: Image.Image, t: float) -> Image.Image:
    return apply_grain(img, int(t * FPS))


def frame_final(tl: T.Timeline, t: float, chrome: bool = True) -> Image.Image:
    return _grain(frame_up(tl, t, chrome), t)


def _segment(job):
    ci, t0, t1, path = job
    tl = _G.get('tl') or load(_G['pkg'])
    R._G['pkg'] = _G['pkg']
    import ledger_upgrade.fixes as _FX
    n_trunc0 = len(_FX.TRUNCATIONS)
    f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    crf = '20' if os.environ.get('LEDGER_EDGE') else '21'   # U6: lighter grain pays for CRF 20
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', crf, '-pix_fmt', 'yuv420p', path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_start = time.time()
    violations = []                               # G-20: the claim log reaches the render report
    presence_fail = []                            # U-02: the presenter must be ON SCREEN
    from ledger_upgrade.production import LAST_CV
    import ledger_pulse as _PULSE
    from bisect import bisect_right as _br
    _starts = [r.start for r in tl.runs]
    for i in range(f0, f1):
        img = frame_final(tl, i / FPS)
        ff.stdin.write(img.tobytes())
        if LAST_CV and LAST_CV[0].violations:
            for v in LAST_CV[0].violations:
                violations.append([round(i / FPS, 2), v])
        if i % FPS == 0:                          # U-02: sample presence at 1 Hz
            _t = i / FPS
            _ri = _br(_starts, _t) - 1
            _sc = R.scene_at(tl, _t)
            # statement beats walk in at their punch word (sc.t2); sample after the walk
            _settled = max(2.2, getattr(_sc, 't2', 1.9) + 1.3)
            if _t - tl.runs[_ri].start > _settled:
                _probe = _PULSE.probe_without_figure(lambda tt: frame_final(tl, tt), _t)
                if _PULSE.presence_fail(img, _probe):
                    presence_fail.append(round(_t, 2))
    ff.stdin.close()
    rc = ff.wait()
    events = sorted((tt, m) for sc in list(R._G['scenes'].values()) + list(R._G['cards'].values())
                    for tt, m in sc.events if m in ('tap', 'touch', 'aim') and t0 <= tt < t1)
    return {'from': round(t0, 2), 'to': round(t1, 2), 'frames': f1 - f0,
            'render_s': round(time.time() - t_start, 1), 'ffmpeg': rc,
            'taps': [(round(tt, 3), m) for tt, m in events],
            'violations': violations,
            'presence': presence_fail,
            'trunc': list(_FX.TRUNCATIONS[n_trunc0:])}   # P-1: truncations reach the report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--from', dest='t_from', type=float, default=0.0)
    ap.add_argument('--to', dest='t_to', type=float, default=None)
    ap.add_argument('--workers', type=int, default=max(1, min(4, os.cpu_count() or 1)))
    ap.add_argument('--out', default='out')
    ap.add_argument('--name', default='the-private-ledger-premium')
    ap.add_argument('--thumb-run', type=int, default=0)
    a = ap.parse_args(argv)
    pkg = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pkg = os.environ.get('LEDGER_PKG', pkg)
    _G['pkg'] = pkg
    tl = load(pkg)
    t1 = tl.duration if a.t_to is None else min(a.t_to, tl.duration)
    os.makedirs(a.out, exist_ok=True)
    cuts = {a.t_from, t1}
    for ch in tl.chapters:
        for edge in (ch['start'], ch['card']['t'] if ch['card'] else None):
            if edge is not None and a.t_from < edge < t1:
                cuts.add(edge)
    # J1: float drift (ch['start'] = 97.70000000000002 vs --from 97.7) used to create
    # a 0-frame phantom segment whose stream-less MP4 broke the concat (exit 234) or
    # shipped a corrupt final file. Merge cuts closer than 50 ms and drop empty jobs.
    merged = []
    for c in sorted(cuts):
        if merged and c - merged[-1] < 0.25:   # 0.04 s of frame-snap drift seen in practice
            continue
        merged.append(c)
    cuts = sorted(merged)
    # L4: per-run file names — concurrent/repeated renders into one out dir no
    # longer overwrite each other's segments and reports
    seg_names = [os.path.join(a.out, f'{a.name}_seg{i:02d}.mp4') for i in range(len(cuts) - 1)]
    jobs = [(i, cuts[i], cuts[i + 1], seg_names[i]) for i in range(len(cuts) - 1)
            if cuts[i + 1] - cuts[i] > 0.02]                     # J1: no zero-frame jobs
    t_start = time.time()
    with ProcessPoolExecutor(max_workers=min(a.workers, len(jobs)), initializer=_init_worker, initargs=(pkg,)) as ex:
        res = list(ex.map(_segment, jobs))
    bad = [r for r in res if r['ffmpeg'] != 0]                   # J1: never concat a failed segment
    if bad:
        raise SystemExit(f'{len(bad)} segment(s) failed to encode: {bad[:2]}')
    segs = os.path.join(a.out, f'{a.name}_segments.txt')
    with open(segs, 'w', encoding='utf-8') as fh:
        fh.write(''.join(f"file '{os.path.abspath(j[3])}'\n" for j in jobs))
    silent = os.path.join(a.out, 'video_silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', segs,
                    '-c', 'copy', silent], check=True)
    taps = sorted(tt for r in res for tt, _m in r['taps'])
    touch_taps = sorted(tt for r in res for tt, m in r['taps'] if m in ('tap', 'touch'))
    aim_taps = sorted(tt for r in res for tt, m in r['taps'] if m == 'aim')
    all_violations = [v for r in res for v in r['violations']]
    # narration + the repo's own sf2 chapter beds (ducked) + contact taps + wipe whooshes
    beds_dir = os.path.join(os.path.dirname(pkg), 'public', 'beds')
    audio_mode = 'estimated-voice+sine-pad'
    if tl.use_tts:
        audio_mode = 'edge-tts'
    wav = os.path.join(a.out, 'audio.wav')
    try:
        from .audio_up import build_audio_chunked
        audio = build_audio_chunked(tl, [tuple(x) for r in res for x in r['taps']],
                                    beds_dir if os.path.isdir(beds_dir) else None, wav)
        audio_mode += '+' + audio['mode']
        audio_peak = audio['peak']
    except Exception as exc:                         # noqa: BLE001 - fall back to the repo's builder
        print('chunked beds unavailable (%s); using ledger timeline audio' % type(exc).__name__)
        pcm = T.build_audio(tl, touch_taps)
        with wave.open(wav, 'wb') as fh:
            fh.setnchannels(2), fh.setsampwidth(2), fh.setframerate(T.SR), fh.writeframes(pcm.tobytes())
        audio_peak = int(np.abs(pcm).max())
    final = os.path.join(a.out, f'{a.name}.mp4')
    # J1/U1: the trim moves to the INPUT side for both streams. Output-side
    # `-ss/-t` with `-c:v copy` was dropping packets in ffmpeg 7.1 (a 35 s excerpt
    # shipped 29.5 s of video against 35 s of audio; a 2 s render shipped zero
    # streams). The wav is full-film length, so both inputs are trimmed to the
    # excerpt window here.  U5: two-pass loudnorm to -16 LUFS (speech target;
    # peaks under -1.5 dBTP), measured from this render's own wav.
    try:
        meas = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav,
                               '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                              capture_output=True, text=True, check=True)
        import re as _re
        mj = _re.search(r'\{[^{}]*"input_i"[^{}]*\}', meas.stderr, _re.S)
        af = 'loudnorm=I=-16:TP=-1.5:LRA=11'
        if mj:
            import json as _json
            try:
                mvals = _json.loads(mj.group(0))
                af = ('loudnorm=I=-16:TP=-1.5:LRA=11'
                      f':measured_I={mvals["input_i"]}:measured_TP={mvals["input_tp"]}'
                      f':measured_LRA={mvals["input_lra"]}:measured_thresh={mvals["input_thresh"]}'
                      ':linear=true')
            except (KeyError, ValueError):
                pass
    except subprocess.CalledProcessError:
        af = 'loudnorm=I=-16:TP=-1.5:LRA=11'
    af = af + ',alimiter=limit=0.891:level=false' if os.environ.get('LEDGER_LIMITER') else af
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error',
                    '-i', silent,                                  # J1/U1 fix: video is already
                    '-t', f'{t1 - a.t_from:.3f}',                  # window-relative; only the
                    '-ss', f'{a.t_from:.3f}', '-t', f'{t1 - a.t_from:.3f}', '-i', wav,  # full-film
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy',  # wav needs the absolute trim
                    '-af', af, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
                    '-movflags', '+faststart', final], check=True)
    # L1/U1: the ship gate probes the finished FILE (both streams, full video length)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration',
                            '-of', 'json', final], capture_output=True, text=True)
    streams = json.loads(probe.stdout).get('streams', [])
    v_ok = [s for s in streams if s.get('codec_type') == 'video']
    a_ok = [s for s in streams if s.get('codec_type') == 'audio']
    final_probe = {'streams': len(streams),
                   'video_s': round(float(v_ok[0]['duration']), 2) if v_ok else None,
                   'audio_s': round(float(a_ok[0]['duration']), 2) if a_ok else None,
                   'expected_s': round(t1 - a.t_from, 2), 'ok': False}
    if v_ok and a_ok:
        final_probe['ok'] = (abs(final_probe['video_s'] - final_probe['expected_s']) < 0.5
                             and final_probe['audio_s'] >= final_probe['video_s'] - 0.1)
    # U9/L-1/L-2: ship-gate fields measured from the DELIVERED file, not from intermediates.
    v_nf = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
                           'stream=nb_frames', '-of', 'csv=p=0', final], capture_output=True, text=True)
    final_probe['frames_written'] = int(v_nf.stdout.strip()) if v_nf.stdout.strip().isdigit() else 0
    final_probe['frames_expected'] = int(round((t1 - a.t_from) * FPS))
    final_probe['concat_ok'] = final_probe['frames_written'] >= 0.98 * final_probe['frames_expected']
    _vd = subprocess.run(['ffmpeg', '-nostats', '-i', final, '-map', '0:a:0',
                          '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True)
    import re as _re2
    _mp = _re2.search(r'mean_volume: (-?[\d.]+) dB', _vd.stderr)
    _xp = _re2.search(r'max_volume: (-?[\d.]+) dB', _vd.stderr)
    final_probe['decoded_max_volume_db'] = float(_xp.group(1)) if _xp else None
    final_probe['decoded_mean_volume_db'] = float(_mp.group(1)) if _mp else None
    with open(os.path.join(a.out, f'{a.name}.srt'), 'w', encoding='utf-8') as fh:
        fh.write(''.join(f'{n + 1}\n{srt_time(c[0] - a.t_from)} --> {srt_time(c[1] - a.t_from)}\n{c[2]}\n\n'
                         for n, c in enumerate(c for c in R._G['cues'] if a.t_from <= c[0] < t1)))
    # U-12/G-19: a designed thumbnail — hero number, grab pose, 3-word overlay (1280x720)
    thumb_path = os.path.join(a.out, f'{a.name}_thumbnail.jpg')
    try:
        from ledger_upgrade.thumbnail import build as build_thumb
        build_thumb(tl, thumb_path)
    except Exception as exc:                         # noqa: BLE001 - never block the film on the thumb
        print('designed thumbnail unavailable (%s); using a film frame' % type(exc).__name__)
        run = tl.runs[max(0, min(a.thumb_run, len(tl.runs) - 1))]
        frame_final(tl, run.start + run.dur * 0.62, chrome=False).save(thumb_path, quality=92)
    frames = sum(r['frames'] for r in res)
    all_trunc = [s for r in res for s in r.get('trunc', [])]      # P-1: from every worker
    all_presence = [t for r in res for t in r.get('presence', [])]   # U-02: from every worker
    report = {'duration_s': round(t1 - a.t_from, 2), 'frames': frames, 'size': f'{W}x{H}', 'fps': FPS,
              'taps': len(touch_taps), 'aim_taps': len(aim_taps),
              'render_s': round(time.time() - t_start, 1),
              'ms_per_frame': round(1000 * sum(r['render_s'] for r in res) / max(1, frames), 1),
              'audio_peak': audio_peak, 'audio_mode': audio_mode,
              'final_probe': final_probe,           # U9: frames_expected/written, concat_ok, decoded peak
              'narration_clock': 'edge-tts' if tl.use_tts else 'estimated-voice',   # P-1: the notebook gate reads this
              'truncation_count': len(all_trunc),
              'text_truncations': all_trunc[:200],
              'layout_violations': len(all_violations),
              'violations': all_violations[:800],
              'presence_failures': all_presence[:100],   # U-02: sample frames with no figure
              'presence_failures_count': len(all_presence),
              'segments': [{'from': r['from'], 'to': r['to'], 'frames': r['frames'],
                            'render_s': r['render_s'], 'ffmpeg': r['ffmpeg']} for r in res],
              'final_file': final_probe,
              'upgrades': ['archivist-plus rig', 'camera v3 punch', 'entry wipe', 'light sweep',
                           'animated grain', 'verb library (grab/grip/lean)', 'beat engine v2',
                           'honest count-ups', 'rig repairs (tie/rim/stance/face/mouth)',
                           'per-beat focus runs', 'layout violations surfaced',
                           'market layer (review fixes + U1-U10)']}
    report_path = os.path.join(a.out, f'{a.name}_render_report.json')
    json.dump(report, open(report_path, 'w', encoding='utf-8'), indent=1)
    json.dump(report, open(os.path.join(a.out, 'render_report.json'), 'w', encoding='utf-8'), indent=1)  # legacy name
    print(json.dumps({k: v for k, v in report.items() if k not in ('segments', 'violations')}))
    # the gate: never report success for a film whose file is broken or truncated
    if not final_probe['ok']:
        print('SHIP GATE FAILED: final MP4', final_probe)
        return 1
    if all_presence:                                 # U-02 gate: the subject must be on screen
        print('SHIP GATE FAILED: %d sampled frame(s) with no presenter on screen '
              '(first: %s)' % (len(all_presence), all_presence[:3]))
        return 1
    return 0 if all(r['ffmpeg'] == 0 for r in res) else 1


def _init_worker(pkg: str):
    load(pkg)


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


if __name__ == '__main__':
    raise SystemExit(main())
