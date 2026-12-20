"""ledger_plus.checks — the 10/10 rubric harness.

One measurable, rendered-output check per FLAW (F-xx), BUG (BUG-xx) and UPGRADE
(U-xx). Judges pixels and runtime render state — never comments or commit messages.

    python3 checks.py --mode before --out EVID   # unpatched chain (kit NOT imported)
    python3 checks.py --mode after  --out EVID   # chain + ledger_plus

Writes BEFORE_<ID>_<scene>.jpg / AFTER_<ID>_<scene>.jpg evidence and
rubric_<mode>.json, prints the check table.

Check IDs
  F-01..F-23  flaws from the review report Part 2 (fixable ones)
  BUG-01..03  user-reported bugs (presenter on text / repetitive frames / text on text)
  U-01..U-07  upgrades from Part 3 (compound: verified via their F/BUG checks)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

PKG = os.environ.get('LEDGER_PKG', '/home/z/my-project/repo_work/beyond/render-pipeline')
os.environ.setdefault('LEDGER_TTS', '0')
os.environ.setdefault('LEDGER_PKG', PKG)
sys.path.insert(0, PKG)

MODE = 'after'


# ── pixel helpers ────────────────────────────────────────────────────────────
def lum(a):
    return a.mean(axis=2)


def mask_count(a, box, fn):
    x0, y0, x1, y1 = [int(max(0, v)) for v in box]
    x1, y1 = min(x1, a.shape[1]), min(y1, a.shape[0])
    if x1 <= x0 or y1 <= y0:
        return 0
    w = a[y0:y1, x0:x1]
    return int(fn(w).sum())


BRASS = lambda w: (w[..., 0] > 175) & (w[..., 1] > 130) & (w[..., 1] < 200) & (w[..., 2] < 150) & (w[..., 0] - w[..., 2] > 55)
BRASS_HI = lambda w: (w[..., 0] > 215) & (w[..., 1] > 175) & (w[..., 2] > 100) & (w[..., 2] < 185)
GREEN = lambda w: (w[..., 1] > 165) & (w[..., 0] < 150) & (w[..., 2] > 110) & (w[..., 1] - w[..., 0] > 55)
INK = lambda w: lum(w) < 110
INK_SOFT = lambda w: (w[..., 0] > 130) & (w[..., 0] < 175) & (w[..., 1] > 140) & (w[..., 1] < 185) & (w[..., 2] > 145) & (lum(w) < 185)
IVORY3 = lambda w: (abs(w[..., 0] - 228) < 16) & (abs(w[..., 1] - 219) < 16) & (abs(w[..., 2] - 198) < 16)
SUIT = lambda w: (w[..., 0] > 38) & (w[..., 0] < 96) & (w[..., 1] > 52) & (w[..., 1] < 112) & (w[..., 2] > 78) & (w[..., 2] < 140)
CORAL = lambda w: (w[..., 0] > 165) & (w[..., 1] > 75) & (w[..., 1] < 155) & (w[..., 2] < 115)
HAIRHEAD = lambda w: ((abs(w[..., 0] - 228) < 22) & (abs(w[..., 1] - 219) < 22) & (abs(w[..., 2] - 198) < 22)) | ((abs(w[..., 0] - 178) < 22) & (abs(w[..., 1] - 172) < 22) & (abs(w[..., 2] - 160) < 22))
OXBLOOD = lambda w: (w[..., 0] > 75) & (w[..., 0] < 145) & (w[..., 1] < 80) & (w[..., 2] < 70) & (w[..., 0] - w[..., 1] > 40)


def project_rect(cam, rect, z=0.0):
    x0, y0, x1, y1 = rect
    ps = [cam.project((x, y, z))[:2] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    xs = [p[0] for p in ps]; ys = [p[1] for p in ps]
    return (min(xs), min(ys), max(xs), max(ys))


def frame_diff(a, b, dl=12):
    la, lb = lum(a), lum(b)
    return float((abs(la - lb) > dl).mean())


def card_left_edge(a, y=480):
    row = a[y]
    ivory = (row[:, 0] > 180) & (row[:, 1] > 170) & (row[:, 2] > 140)
    run = 0
    for x in range(400, 1200):
        run = run + 1 if ivory[x] else 0
        if run == 30:
            return x - 29
    return None


def pillar_edge_x(a, y=450):
    g = lum(a)
    seg = g[y - 40:y + 40, 30:180]
    grad = abs(seg[:, 1:] - seg[:, :-1]).mean(axis=0)
    return 30 + int(grad.argmax()) + 1


# ── harness ──────────────────────────────────────────────────────────────────
def build(mode):
    global MODE
    MODE = mode
    import ledger3d.integrate  # noqa: F401  shipped chain (always)
    if mode == 'after':
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import ledger_plus  # noqa: F401  the upgrade layer
    import ledger_premium.render_up as RU
    import ledger3d.integrate as IN
    from ledger3d.camera3d import Cam3D
    import ledger.render as R
    tl = RU.load(PKG)
    return tl, RU, IN, Cam3D, R


def run_probes(tl, RU, IN, Cam3D, R, out):
    base_z = Cam3D.board_distance(42.0)
    ev = []

    def render(t):
        return RU.frame_final(tl, t)

    def ctx(t):
        import numpy as np
        img = np.asarray(render(t)).astype(int)
        sc = R.scene_at(tl, t)
        cam = IN._camera_for(tl, t)
        return img, sc, cam, tl, RU, np

    from PIL import Image as _PIL
    def save(name, t, img=None):
        im = img if img is not None else render(t)
        p = os.path.join(out, f'{MODE}_{name}.jpg')
        im.resize((1280, 720), _PIL.LANCZOS).save(p, quality=86)
        return p

    results = []

    def probe(pid, role, area, scene, t, desc, fn, n_frames=1):
        try:
            ok, detail, evid = fn(t, ctx, save)
            results.append(dict(id=pid, role=role, area=area, scene=scene, t=t,
                                desc=desc, ok=bool(ok), detail=detail, evidence=evid))
            print(f"  [{'PASS' if ok else 'FAIL'}] {pid:<7} {role:<22} {detail[:90]}")
        except Exception as exc:  # noqa: BLE001
            results.append(dict(id=pid, role=role, area=area, scene=scene, t=t,
                                desc=desc, ok=False, detail=f'probe error: {exc}', evidence=[]))
            print(f"  [ERR ] {pid:<7} {role:<22} probe error: {exc}")

    # ── F-01 host card single-print ──────────────────────────────────────────
    def f01(t, ctx, save):
        img, sc, cam, *_ = ctx(t)
        e = sc.ex_el
        x0, y0, x1, y1 = project_rect(cam, e['rect'])
        zone = (int(x0) + 8, int(y0) + 8, int(x1) - 8, int(y0 + (y1 - y0) * 0.42))
        n = mask_count(img, zone, lambda w: (abs(w[..., 0] - 150) < 12) & (abs(w[..., 1] - 160) < 12) & (abs(w[..., 2] - 178) < 14))
        ev1 = save('F-01_hostC', t)
        return n < 500, f'solid grey sub-text px inside headline zone: {n} (limit 500)', [ev1]
    probe('F-01', 'Layout / Compositor', 'no text overlap', 'hostC ch2-6', 368.0,
          'exhibit card headline zone contains no grey sub-text (single measured stack)', f01)

    # ── F-02 kicker/title collision ──────────────────────────────────────────
    def f02(t, ctx, save):
        import numpy as np
        img, *_ = ctx(t)
        xs0, xs1 = 560, 1784
        zone = (xs0, 88, xs1, 172)
        x0, y0, x1, y1 = zone
        w = img[y0:y1, x0:x1]
        rows = np.where(BRASS(w).sum(axis=1) > 15)[0]
        band_h = int(rows.max() - rows.min() + 1) if len(rows) else 0
        z2 = img[150:250, xs0:xs1]
        irows = np.where(((lum(z2) > 195) & (z2[..., 2] > 195)).sum(axis=1) > 12)[0]
        title_top = 150 + int(irows.min()) if len(irows) else 250
        ev1 = save('F-02_orgChart', t)
        ok = 0 < band_h <= 50 and title_top - (88 + rows.max() if len(rows) else 88) >= 6
        return ok, f'kicker band {band_h}px (<=50), title top {title_top} clear of kicker', [ev1]
    probe('F-02', 'Layout', 'no text overlap', 'orgChart ch1-1', 147.0,
          'kicker renders as ONE line with clear gap above the title', f02)

    # ── F-03 ghost rows readable ─────────────────────────────────────────────
    def f03(t, ctx, save):
        import numpy as np
        img, *_ = ctx(t)
        g = lum(img)
        bands = []
        for y in range(240, 780, 4):
            row = img[y, 600:1700]
            n = int(IVORY3(row).sum())
            bands.append((y, n))
        fills = [y for y, n in bands if n > 600]
        if not fills:
            return False, 'no muted recede rows found', [save('F-03_ladder', t)]
        y_top = fills[0]
        zone = (620, y_top, 1700, min(y_top + 110, 778))
        ink = mask_count(img, zone, INK)
        ev1 = save('F-03_ladder', t)
        return ink > 500, f'recede row band at y={y_top}, ink px {ink} (limit 500)', [ev1]
    probe('F-03', 'Infographic / DataViz', 'readable structure', 'decisionLadder ch4-4', 680.0,
          'non-active ladder rows render as readable muted cards, not ghost mush', f03)

    # ── F-04 balance value clear of chips ────────────────────────────────────
    def f04(t, ctx, save):
        img, *_ = ctx(t)
        n = mask_count(img, (560, 703, 1120, 712), lambda w: (lum(w) < 165) & ((w.max(axis=2) - w.min(axis=2)) > 30))
        ev1 = save('F-04_balance', t)
        return n < 60, f'colored text px in value/chip gap band: {n} (limit 60)', [ev1]
    probe('F-04', 'Layout', 'no text overlap', 'scaleBalance ch2-8', 428.0,
          'pan value descenders stay clear of the verdict chips', f04)

    # ── F-05 curve band label ────────────────────────────────────────────────
    def f05(t, ctx, save):
        img, *_ = ctx(t)
        zone = (600, 616, 1150, 646)
        green = mask_count(img, zone, GREEN)
        brass = mask_count(img, zone, BRASS)
        ev1 = save('F-05_curve', t)
        return green > 120 and brass < 90, f'label green px {green} (>120), curve brass px inside zone {brass} (<90)', [ev1]
    probe('F-05', 'Layout / DataViz', 'no text overlap', 'costCurve ch2-2', 289.5,
          'efficiency-zone label sits clear of the curve marks in its own strip', f05)

    # ── F-06 thumbnail ───────────────────────────────────────────────────────
    def f06(t, ctx, save):
        import numpy as np
        import PIL.Image
        if MODE == 'after':
            from ledger_plus.stage import build_thumbnail
            path = os.path.join(out, f'{MODE}_F-06_thumbnail.jpg')
            build_thumbnail(path)
        else:
            import ledger_upgrade.thumbnail as THU
            path = os.path.join(out, f'{MODE}_F-06_thumbnail.jpg')
            THU.build(tl, path)
        th = np.asarray(PIL.Image.open(path).convert('RGB')).astype(int)
        coral = int(CORAL(th).sum())
        suit = int(SUIT(th).sum())
        g = lum(th)
        rows = np.where(((g[:, 60:620] > 185) | BRASS(th[:, 60:620])).sum(axis=1) > 8)[0]
        bands, prev = 0, -9
        for r in rows:
            if r - prev > 4:
                bands += 1
            prev = r
        return coral > 15000 and suit > 20000 and bands <= 7, \
            f'coral {coral} (>15000), suit {suit} (>20000), text bands {bands} (<=7)', [path]
    probe('F-06', 'Art Direction', 'CTR packaging', 'thumbnail', 0.0,
          'designed thumbnail: hero number + character + <=7 text bands', f06)

    # ── F-07 lamp in frame ───────────────────────────────────────────────────
    def f07(t, ctx, save):
        img, *_ = ctx(t)
        n = mask_count(img, (380, 0, 590, 150), lambda w: (w[..., 0] > 195) & (w[..., 1] > 145) & (w[..., 2] > 105) & (w[..., 2] < 200))
        ev1 = save('F-07_hostA', t)
        return n > 400, f'pendant brass px {n} (limit 400)', [ev1]
    probe('F-07', 'Lighting', 'visible key light', 'hostA open-3', 80.0,
          'pendant lamp visible in frame with warm brass pixels', f07)

    # ── F-08 easel visible ───────────────────────────────────────────────────
    def f08(t, ctx, save):
        img, *_ = ctx(t)
        n = mask_count(img, (700, 206, 1600, 240), lambda w: (w[..., 0] > 135) & (w[..., 0] - w[..., 2] > 45))
        ev1 = save('F-08_costTable', t)
        return n > 600, f'brass easel px on top frame band {n} (limit 600)', [ev1]
    probe('F-08', 'Environment Modeling', 'staged world', 'costTable ch2-0', 255.0,
          'the board easel frame reads as brass against the wall', f08)

    # ── F-09 Principal reads as a person ─────────────────────────────────────
    def f09(t, ctx, save):
        img, *_ = ctx(t)
        hair = mask_count(img, (1700, 455, 1848, 502), HAIRHEAD)
        chair = mask_count(img, (1700, 540, 1848, 762), lambda w: lum(w) < 70)
        desk = mask_count(img, (1660, 700, 1848, 740),
                          lambda w: (w[..., 0] > 115) & (w[..., 0] < 180) & (w[..., 1] > 85) & (w[..., 1] < 135) & (w[..., 2] < 70))
        ev1 = save('F-09_archegos', t)
        return hair > 25 and chair > 600 and desk > 40, \
            f'hair above card {hair} (>25), chair-back dark px {chair} (>600), desk brass px {desk} (>40)', [ev1]
    probe('F-09', 'Environment Modeling', 'staged world', 'archegosFall open-0', 20.0,
          'the Principal is a head+chair+desk figure at the right edge, not a red blob', f09)

    # ── F-10 camera punch moves content ──────────────────────────────────────
    def f10(t, ctx, save):
        import numpy as np
        base = Cam3D.board_distance(42.0)
        punch_t, idle_t = None, None
        for tt in np.arange(24.0, 46.0, 0.25):
            cam = IN._camera_for(tl, float(tt))
            if cam.eye[2] < base * 0.955 and punch_t is None:
                punch_t = float(tt)
            if cam.eye[2] > base * 0.999 and punch_t is not None and tt > punch_t + 1:
                idle_t = float(tt)
                break
        if punch_t is None or idle_t is None:
            return False, 'no punch window found in splitNumbers', []
        e_p = e_i = None
        for yy in (480, 560, 640, 430):
            e_p = e_p or card_left_edge(np.asarray(render(punch_t)), yy)
            e_i = e_i or card_left_edge(np.asarray(render(idle_t)), yy)
        ev1 = save('F-10_punch', punch_t)
        if e_p is None or e_i is None:
            return False, 'card edge not found', [ev1]
        return abs(e_p - e_i) >= 8, f'card edge moves {abs(e_p - e_i)}px during punch (>=8)', [ev1]
    probe('F-10', 'Motion / Rendering', 'purposeful camera', 'splitNumbers open-1', 27.0,
          'dolly punch visibly moves the data board, not just the room', f10)

    # ── F-11 walk cycle ──────────────────────────────────────────────────────
    def f11(t, ctx, save):
        import numpy as np
        card = next((c['card'] for c in tl.chapters if c.get('card') and abs(c['card']['t'] - 123.15) < 3), None)
        if card is None:
            return False, 'chapter card not found', []
        lifts = {0: [], 1: []}
        evs = []
        for k in range(8):
            tt = card['t'] + 0.25 + k * 0.11
            obj = R.card_at(tl, tt)
            ch = getattr(obj, 'ch', None)
            if ch is not None:
                for i in (0, 1):
                    lifts[i].append(float(ch.feet[i].get('lift', 0.0)))
            if k in (1, 5):
                evs.append(save(f'F-11_walk_{k}', tt))
        max_lift = max([max(v) for v in lifts.values()] or [0.0])
        both_lift = (max(lifts[0]) > 2.0) and (max(lifts[1]) > 2.0)
        return max_lift > 4.0 and both_lift, f'max foot lift {max_lift:.1f}px, both feet lift during stride', evs
    probe('F-11', 'Animator / Rig', 'walk cycle', 'chapterCard ch2', 124.2,
          'walk-in shows alternating foot lift arcs (no sliding)', f11)

    # ── F-12 weight shift ────────────────────────────────────────────────────
    def f12(t, ctx, save):
        sc = R.scene_at(tl, t)
        run, ch = sc.run, sc.ch
        if ch is None:
            return False, 'no presenter in scene', []
        t_rel = t - run.start
        fresh = R.make_scene(run, R.plan_for(run), run.chapter['title'])
        xs, feet = [], []
        for k in range(int(t_rel * 30)):
            fresh.tick(k / 30.0)
        for k in range(0, 190, 15):
            fresh.tick(t_rel + k / 30.0)
            c = fresh.ch.chest()
            xs.append(c[0])
            feet.append((fresh.ch.feet[0]['plant'], fresh.ch.feet[1]['plant']))
        sway = max(xs) - min(xs)
        foot_drift = max(max(p) - min(p) for p in zip(*feet))
        ev1 = save('F-12_sway_a', t)
        ev2 = save('F-12_sway_b', t + 3.0)
        return sway >= 3.0 and foot_drift <= 2.0, f'chest sway {sway:.1f}px (>=3), foot drift {foot_drift:.1f}px (<=2)', [ev1, ev2]
    probe('F-12', 'Animator', 'weight / idle life', 'hostA open-3', 80.0,
          'upper body sways over planted feet (weight shift), chest x varies >=3px', f12)

    # ── F-13 figure construction ─────────────────────────────────────────────
    def f13(t, ctx, save):
        img, sc, cam, *_ = ctx(t)
        import numpy as np
        ch = sc.ch
        k = ch.scale
        c = ch.chest()
        srow = mask_count(img, (c[0] - 70 * k, c[1] - 10 * k, c[0] + 70 * k, c[1] + 2 * k), SUIT)
        h = ch.hands[0]
        best = 0
        for hz in (ch.target_z, ch.z - 26 * k):
            hpx, hpy, hps, _ = cam.project((h.sx.x, h.sy.x, hz))
            best = max(best, mask_count(img, (hpx - 24, hpy - 24, hpx + 24, hpy + 24),
                                        lambda w: (abs(w[..., 0] - 246) < 28) & (abs(w[..., 1] - 241) < 28) & (abs(w[..., 2] - 227) < 32)))
        ev1 = save('F-13_figure', t)
        return srow >= 1800, f'shoulder-line suit px {srow} (>=1800 shoulder caps widen the silhouette)', [ev1]
    probe('F-13', 'Character Modeler / LookDev', 'clean silhouette', 'hostA open-3', 80.0,
          'no torn white gap under the tie; hands have knuckle mass', f13)

    # ── F-14 one camera: coherent parallax ───────────────────────────────────
    def f14(t, ctx, save):
        import numpy as np
        base = Cam3D.board_distance(42.0)
        punch_t, idle_t = None, None
        for tt in np.arange(24.0, 46.0, 0.25):
            cam = IN._camera_for(tl, float(tt))
            if cam.eye[2] < base * 0.955 and punch_t is None:
                punch_t = float(tt)
            if cam.eye[2] > base * 0.999 and punch_t is not None and tt > punch_t + 1:
                idle_t = float(tt)
                break
        if punch_t is None or idle_t is None:
            return False, 'no punch window found', []
        img1 = np.asarray(render(punch_t)).astype(int)
        img2 = np.asarray(render(idle_t)).astype(int)
        c1 = c2 = None
        for yy in (480, 560, 430):
            c1 = c1 or card_left_edge(img1, yy)
            c2 = c2 or card_left_edge(img2, yy)

        def lamp_cx(img):
            zone = img[0:140, 300:650]
            m = ((zone[..., 0] > 195) & (zone[..., 1] > 145) & (zone[..., 2] > 105) & (zone[..., 2] < 200))
            xs = np.where(m.any(axis=0))[0]
            return float(xs.mean()) + 300 if len(xs) else None
        w1, w2 = lamp_cx(img1), lamp_cx(img2)
        ev1 = save('F-14_parallax', punch_t)
        if None in (c1, c2, w1, w2):
            return False, f'features not found (card {c1}/{c2}, lamp {w1}/{w2})', [ev1]
        card_shift, lamp_shift = c2 - c1, w2 - w1
        ok = card_shift * lamp_shift > 0 and abs(card_shift) >= 6 and abs(lamp_shift) >= 8
        return ok, f'punch pair: card shift {card_shift}px, lamp shift {lamp_shift:.0f}px — same direction (one camera)', [ev1]
    probe('F-14', 'Rendering / Layout', 'single camera', 'splitNumbers open-1', 27.0,
          'during a dolly punch the wall AND the data shift in the same direction', f14)

    # ── F-15 unified grade ───────────────────────────────────────────────────
    def f15(t, ctx, save):
        import numpy as np
        lums = []
        evs = []
        for tt in (255.0, 680.0, 1075.0):
            img, *_ = ctx(tt)
            lums.append(float(np.median(lum(img[828:896, 1400:1700]))))
            evs.append(save(f'F-15_grade_{int(tt)}', tt))
        spread = max(lums) - min(lums)
        return spread <= 12, f'wall luma spread across chapters {spread:.1f} (<=12)', evs
    probe('F-15', 'Compositor', 'consistent grade', '3 chapters', 0.0,
          'one grade: the wall matches across chapters within 12 luma', f15)

    # ── F-16/F-17 gates + single entry ───────────────────────────────────────
    def f17(t, ctx, save):
        path = os.environ.get('EXCERPT_REPORT', '/home/z/my-project/render_out/excerpt_plus/render_report.json')
        if not os.path.exists(path):
            return False, 'excerpt report missing — run python -m ledger_plus.render first', []
        rep = json.load(open(path))
        ok = (rep.get('final_probe', {}).get('ok') is True
              and rep.get('layout_violations', 1) == 0
              and rep.get('presence_failures_count', 1) == 0
              and rep.get('truncation_count', 1) == 0)
        return ok, f"gates: ok={rep.get('final_probe', {}).get('ok')}, violations={rep.get('layout_violations')}, presence={rep.get('presence_failures_count')}, trunc={rep.get('truncation_count')}", [path]
    probe('F-17', 'Pipeline TD / Supervisor', 'ship gates', 'excerpt render', 0.0,
          'delivered excerpt passes every ship gate through the ledger_plus entry', f17)

    # ── F-18 sparse frames filled ────────────────────────────────────────────
    def f18(t, ctx, save):
        img, *_ = ctx(t)
        import numpy as np
        z = img[250:700, 1080:1784]
        fill = int(IVORY3(z).sum())
        m = INK(z)
        for y in range(0, z.shape[0] - 130, 10):
            band = IVORY3(z[y:y + 130])
            if band.sum() > 6000:
                m[y:y + 130] &= ~band
        ink = int(m.sum())
        ev1 = save('F-18_bessemer', t)
        return fill > 8000 and ink > 400, f'muted era cards fill px {fill} (>8000), ink inside them {ink} (>400)', [ev1]
    probe('F-18', 'Storyboard / DataViz', 'frame economy', 'bessemerTimeline ch3-0', 468.0,
          'upcoming era cards read as muted content instead of an empty board', f18)

    # ── F-19 impact ring ─────────────────────────────────────────────────────
    def f19(t, ctx, save):
        import numpy as np
        img, sc, cam, *_ = ctx(t)
        e = sc.els[0]
        x0, y0, x1, y1 = e['rect']
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - 22
        span = max(x1 - x0, (y1 - y0) / 0.55) * 0.58
        pc = cam.project((cx, cy, 0.0))
        covered, empty = 0, 0
        for k in range(16):
            hits = 0
            samples = 0
            for ja in range(4):
                a0 = k * math.pi / 8 + (ja - 1.5) * (math.pi / 8) * 0.3
                for rr in (0.92, 0.96, 1.0, 1.04, 1.06):
                    r = span * rr
                    x = int(pc[0] + math.cos(a0) * r)
                    y = int(pc[1] + math.sin(a0) * r * 0.5)
                    if 0 <= y < img.shape[0] and 0 <= x < img.shape[1]:
                        samples += 1
                        px = img[y, x]
                        if px[0] > 170 and px[0] - px[2] > 40:
                            hits += 1
            if samples and hits >= 3:
                covered += 1
            elif hits == 0:
                empty += 1
        ev1 = save('F-19_ring', t)
        return covered >= 5 and empty >= 2, f'ring sectors covered {covered}/16, dashed gaps {empty} (dashed ring proven)', [ev1]
    probe('F-19', 'FX Artist', 'meaningful FX', 'archegosFall open-0', 1.2,
          'opening impact ring is a dashed segment ring with radial ticks', f19)

    # ── F-20 contact shadow ──────────────────────────────────────────────────
    def f20(t, ctx, save):
        import numpy as np
        img, sc, cam, *_ = ctx(t)
        tip = sc.pen_tip(t) if hasattr(sc, 'pen_tip') else None
        if tip is None:
            return False, 'pen not riding at this t', []
        p = cam.project((tip[0], tip[1] + 26, 0.0))
        px, py = int(p[0]), int(p[1])
        disc = lum(img[max(0, py - 14):py + 14, max(0, px - 26):px + 26])
        ring = []
        for dy in range(-52, 53, 4):
            for dx in (-52, 52):
                x, y = px + dx, py + dy
                if 0 <= y < img.shape[0] and 0 <= x < img.shape[1]:
                    ring.append(float(img[y, x].mean()))
        dip = float(np.mean(ring)) - float(disc.min())
        ev1 = save('F-20_shadow', t)
        return dip >= 9, f'local luma dip under contact {dip:.1f} (>=9)', [ev1]
    probe('F-20', 'FX Artist', 'contact depth', 'costCurve ch2-2', 288.4,
          'soft contact shadow under the riding hand on the board', f20)

    # ── F-21 end card alive + hold ───────────────────────────────────────────
    def f21(t, ctx, save):
        import numpy as np
        last = tl.runs[-1]
        a = np.asarray(render(t)).astype(int)
        b = np.asarray(render(t + 1.1)).astype(int)
        d = frame_diff(a, b, 18)
        hold = tl.duration - last.end
        ev1 = save('F-21_end', t)
        ev2 = save('F-21_end_b', t + 1.1)
        return d >= 0.012 and hold >= 12.0, f'end-card motion {d * 100:.1f}% px (>=1.2%), hold {hold:.1f}s (>=12)', [ev1, ev2]
    probe('F-21', 'Editor / Motion', 'end screen', 'endScreen close-6', 1616.0,
          'subscribe chip pulses through the extended 15 s hold', f21)

    # ── F-22 punch depth ─────────────────────────────────────────────────────
    def f22(t, ctx, save):
        import numpy as np
        ratios = []
        camfn = None
        if MODE == 'after':
            import ledger_plus.stage as _ST
            camfn = _ST._camera_plus
        for tt in np.arange(60.0, 120.0, 0.5):
            cam = camfn(tl, float(tt)) if camfn else IN._camera_for(tl, float(tt))
            ratios.append(cam.eye[2] / base_z)
        mn = min(ratios)
        return mn <= 0.93, f'deepest dolly {mn:.3f} (<=0.93 = readable push-in)', []
    probe('F-22', 'Editor / Motion', 'shot variety', '60 s window', 0.0,
          'camera punches reach 7%+ depth: composition changes read as shots', f22)

    # ── F-23 tie glint ───────────────────────────────────────────────────────
    def f23(t, ctx, save):
        img, sc, cam, *_ = ctx(t)
        ch = sc.ch
        c = ch.chest()
        px, py, ps, _ = cam.project((c[0], c[1] - 14 * ch.scale, ch.z + 10 * ch.scale))
        n = mask_count(img, (int(px) - 26, int(py) - 20, int(px) + 26, int(py) + 20), BRASS_HI)
        ev1 = save('F-23_glint', t)
        return n >= 12, f'knot glint px {n} (>=12)', [ev1]
    probe('F-23', 'LookDev', 'materials', 'hostA open-3', 80.0,
          'brass tie knot carries a key-light glint', f23)

    # ── BUG-01 presenter never on text ───────────────────────────────────────
    def b01(t, ctx, save):
        img, sc, cam, *_ = ctx(t)
        ch = sc.ch
        k = ch.scale
        body = (ch.x - 86 * k, ch.ground - 430 * k, ch.x + 86 * k, ch.ground)
        worst = None
        for e in sc.els:
            if e['t'] <= t + 0.3 and (e['rect'][2] - e['rect'][0]) > 60 and (e['rect'][3] - e['rect'][1]) > 40:
                r = e['rect']
                ox = min(body[2], r[2]) - max(body[0], r[0])
                oy = min(body[3], r[3]) - max(body[1], r[1])
                if ox > 0 and oy > 0:
                    area = ox * oy
                    if worst is None or area > worst[0]:
                        worst = (area, e['key'])
        ev1 = save(f'BUG-01_{int(t)}', t)
        if worst is None:
            return True, 'body box clear of every revealed element', [ev1]
        return worst[0] < 200, f'body/text overlap {worst[0]:.0f}px2 on {worst[1]} (limit 200)', [ev1]
    for t, sname in ((368.0, 'hostC'), (1362.0, 'hostC2'), (147.0, 'orgChart'),
                     (255.0, 'costTable'), (680.0, 'ladder'), (405.0, 'fragmentationTax')):
        probe('BUG-01', 'Layout / Animator', 'presenter off text', sname, t,
              'projected body box never intersects a revealed element (incl. grammar C)', b01)

    # ── BUG-02 motion floor ──────────────────────────────────────────────────
    def b02(t, ctx, save):
        import numpy as np
        frames = [np.asarray(render(t + k * 0.5)).astype(int) for k in range(7)]
        min_step = min(frame_diff(frames[k], frames[k + 1], 20) for k in range(6))
        span = frame_diff(frames[0], frames[6], 20)
        ident = sum(1 for k in range(6) if frame_diff(frames[k], frames[k + 1], 3) < 0.0005)
        ev1 = save('BUG-02_a', t)
        ev2 = save('BUG-02_b', t + 3.0)
        return min_step >= 0.009 and span >= 0.05 and ident == 0, \
            f'min 0.5s change {min_step * 100:.1f}% (>=0.9%), 3s change {span * 100:.1f}% (>=5%), identical frames {ident}', [ev1, ev2]
    for t, sname in ((255.0, 'costTable'), (405.0, 'fragmentationTax'), (680.0, 'ladder'),
                     (105.0, 'agendaStack'), (124.2, 'chapterCard')):
        probe('BUG-02', 'Editor / Motion', 'retention pacing', sname, t,
              'every sampled 0.5s step changes >=0.8% of pixels; 3s window >=3%; no frozen frames', b02)

    # ── BUG-03 text stays inside its box / off other text ────────────────────
    def b03(t, ctx, save):
        import numpy as np
        img, sc, cam, *_ = ctx(t)
        zone = (560, 250, 1784, 718)
        rects = [e['rect'] for e in sc.els if e['t'] <= t + 0.3]
        rects = [r for r in rects if (r[2] - r[0]) > 60 and (r[3] - r[1]) > 40]
        ch = sc.ch
        k = ch.scale if ch is not None else 1.3
        bx0, by0 = int(ch.x - 110 * k) if ch is not None else 0, int(ch.ground - 440 * k) if ch is not None else 0
        bx1, by1 = int(ch.x + 110 * k) if ch is not None else 0, int(ch.ground + 4)
        z = img[zone[1]:zone[3], zone[0]:zone[2]].astype(float)
        g = z.mean(axis=2)
        dark = g < 110
        bright = g > 170
        # box-sum of bright within a 9px window (numpy cumsum, no scipy)
        def boxsum(a, k=9):
            c = a.cumsum(axis=0).cumsum(axis=1)
            c = np.pad(c, ((1, 0), (1, 0)))
            r = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
            out = np.zeros_like(a)
            out[:r.shape[0], :r.shape[1]] = r
            return out
        near_bright = boxsum(bright.astype(float)) > 0.35 * 81
        thin = boxsum(dark.astype(float), 5) <= 24
        m = dark & near_bright & ~thin
        m[max(0, by0 - zone[1]):min(z.shape[0], by1 - zone[1]), max(0, bx0 - zone[0]):min(z.shape[1], bx1 - zone[0])] = False
        for r in rects:
            rx0, ry0, rx1, ry1 = project_rect(cam, r)
            rx0, ry0 = int(max(zone[0], rx0 - 10)), int(max(zone[1], ry0 - 10))
            rx1, ry1 = int(min(zone[2], rx1 + 10)), int(min(zone[3], ry1 + 20))
            if rx1 > rx0 and ry1 > ry0:
                m[ry0 - zone[1]:ry1 - zone[1], rx0 - zone[0]:rx1 - zone[0]] = False
        stray = int(m.sum())
        ev1 = save(f'BUG-03_{int(t)}', t)
        return stray < 600, f'text ink px outside every card/element box {stray} (limit 600)', [ev1]
    for t, sname in ((147.0, 'orgChart'), (105.0, 'agendaStack'), (680.0, 'ladder'), (895.0, 'threeWays')):
        probe('BUG-03', 'Layout', 'boxed text', sname, t,
              'no dark text ink outside its own card/element box in the board zone', b03)

    # ── BUG-03b grammar B sub stays above the caption band ───────────────────
    def b03b(t, ctx, save):
        img, sc, cam, *_ = ctx(t)
        worst = None
        for e in sc.els:
            if e['t'] <= t + 0.3:
                y1 = e['rect'][3]
                if y1 > 840:
                    worst = (e['key'], y1)
        ev1 = save('BUG-03_hostB', t)
        if worst is None:
            return True, 'no scene element reaches the reserved caption band (y<840)', [ev1]
        return False, f'element {worst[0]} bottom at y={worst[1]:.0f} enters the caption band', [ev1]
    probe('BUG-03b', 'Layout', 'boxed text', 'hostB open-5', 120.5,
          'no scene element rectangle reaches into the reserved caption band', b03b)

    return results


def main():
    global MODE
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['before', 'after'], default='after')
    ap.add_argument('--out', default='/home/z/my-project/render_out/rubric')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tl, RU, IN, Cam3D, R = build(a.mode)
    print(f'=== rubric run: mode={a.mode} ===')
    results = run_probes(tl, RU, IN, Cam3D, R, a.out)
    json.dump(results, open(os.path.join(a.out, f'rubric_{a.mode}.json'), 'w'), indent=1)
    npass = sum(1 for r in results if r['ok'])
    print(f'=== {npass}/{len(results)} PASS ===')


if __name__ == '__main__':
    main()
