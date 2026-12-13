"""ledger_market_p1.collapse — the cold-open event: the Archegos tower collapse.

A pure-code 9-second choreography for the open-0 beat (replaces the static $20B
stat card):
  0.0-2.4 s  six brass blocks stack into a tower on a pedestal (ease-out-back pops)
  2.4-3.4 s  the tower collapses: blocks fall with ease-in gravity, rotate, settle
             into rubble; dust puffs + ember particles loop; the Archivist recoils
  3.6-5.2 s  the copper $20,000,000,000 counter counts up beside the rubble
  5.2-6.4 s  the label + impact ring land; the figure walks in and grabs the number
Everything stays inside the board (claims registered); captions band untouched.
"""
from __future__ import annotations

import math

from ledger.scenes import Scene, BOARD_X0, BOARD_X1, BOARD_Y0, BOARD_Y1
from ledger.scenes_a import register
from ledger.style import clamp01, ease_in_out, ease_out_back, ease_out_cubic, ramp
from ledger_premium.upgrades import ArchivistPlus

BLK_W, BLK_H = 148.0, 58.0
TOWER_X, BASE_Y = 880.0, 640.0
HERO = (1130.0, 296.0, 1848.0, 600.0)


@register('collapse')
class CollapseScene(Scene):
    def build(self):
        p = self.plan
        self.t_build = 0.55
        self.t_fall = 2.4
        self.t_hero = 3.6
        self.t_label = 5.2
        self.n = 6
        self.el('stage', (TOWER_X - 220, 250.0, TOWER_X + 220, 668.0), 0.35, pose=None)
        self.hero_el = self.el('hero', HERO, self.t_hero, pose='point', react='recoil')
        self.presenter(420.0, 1.35)

    # ── geometry ────────────────────────────────────────────────────────────
    def block_rect(self, i: int, t: float):
        """Resting (stacked) or fallen (rubble) rect + rotation for block i at time t."""
        stack_y = BASE_Y - BLK_H * (i + 1)
        rest = (TOWER_X - BLK_W / 2, stack_y, TOWER_X + BLK_W / 2, stack_y + BLK_H - 6)
        if t < self.t_fall:
            return rest, 0.0
        u = clamp01((t - self.t_fall - i * 0.08) / 0.8)
        if u <= 0:
            return rest, 0.0
        k = ease_in_out(u)
        col = i % 3
        row = 1 - (i // 3) if i >= 3 else 0
        fx0 = TOWER_X - 168 + col * 118
        fy1 = 664 - row * 44
        x0 = rest[0] + (fx0 - rest[0]) * k
        y0 = rest[1] + ((fy1 - BLK_H) - rest[1]) * k * k     # gravity: accelerating
        ang = (0.24 + 0.17 * ((i * 7) % 3)) * k * (1 if i % 2 else -1)
        return (x0, y0, x0 + BLK_W, y0 + BLK_H - 6), ang

    def draw_content(self, cv, L, t: float):
        p = self.plan
        # pedestal + floor
        k0 = ease_out_cubic(clamp01(t / 0.4))
        L.rrect(TOWER_X - 190, BASE_Y + 4, TOWER_X + 190, BASE_Y + 18, 6, fill='navy3', a=0.9 * k0)
        L.rrect(TOWER_X - 150, BASE_Y + 18, TOWER_X + 150, BASE_Y + 26, 4, fill='ink_soft', a=0.5 * k0)
        # blocks
        for i in range(self.n):
            u = clamp01((t - self.t_build - i * 0.3) / 0.45)
            if u <= 0:
                continue
            (x0, y0, x1, y1), ang = self.block_rect(i, t)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            pop = 0.9 + 0.1 * ease_out_back(u, 0.9)
            w, h = (x1 - x0) * pop, (y1 - y0) * pop
            ca, sa = math.cos(ang), math.sin(ang)
            pts = []
            for (px, py) in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
                pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
            a = min(1.0, u * 2)
            L.poly(pts, fill='brass', outline='brass_deep', width=3, a=a)
            L.line([(cx - w * 0.32, cy), (cx + w * 0.32, cy)], 'brass_hi', width=3, a=a)
        # dust + embers after the fall
        if t >= self.t_fall:
            du = clamp01((t - self.t_fall) / 0.5)
            for j in range(6):
                ex = TOWER_X - 150 + j * 60 + math.sin(t * 2.1 + j) * 9
                ey = 650 - du * (26 + (j * 13) % 22)
                L.circle(ex, ey, 8 + j * 1.4, fill='ivory', a=0.24 * (1 - du))
            ph = (t * 1.6) % 1.0
            for j in range(5):
                ex = TOWER_X - 120 + ((j * 83) % 240) + math.sin(t * 3 + j * 2) * 6
                ey = 620 - ph * (150 + (j * 37) % 90)
                L.circle(ex, ey, 3.2, fill='down_hi', a=0.7 * (1 - ph))
        # hero number counts up beside the rubble
        he = self.hero_el
        a = min(1.0, max(0.0, (t - he['t'] + 0.2) / 0.45))
        if a > 0:
            with cv.container('hero', HERO):
                val = p['hero']['value']
                u = clamp01((t - he['t']) / 1.1)
                shown = self.count_text(val, u)
                size = 96
                while size > 64 and self._tw(shown, size) > HERO[2] - HERO[0] - 64:
                    size -= 2
                L.text(HERO[0] + 32, HERO[1] + 120, shown, 'display', 700, size, 'down', a=a)
                if u >= 1:
                    self.text_block(L, HERO[0] + 32, HERO[1] + 178, p['label'], 'ui', 600, 44, 'ivory',
                                    HERO[2] - HERO[0] - 64, 2, 50, ramp(t, self.t_label, 0.6))
                self.ripple(L, he, t)
        cv.claim('collapse-stage', (TOWER_X - 220, 250.0, TOWER_X + 220, 668.0))

    def _tw(self, s: str, size: int) -> float:
        from ledger.style import font as _f, text_width as _w
        return _w(s, _f('display', 700, size))


def install_plan_swap():
    """Route the dropped 'data moment' scenes to their U7 drawers (plus the open-0
    collapse). Patched at R.make_scene — the one call every rebuild path goes through,
    whichever module captured plan_for_fixed at import time. The plan's own data
    fields ride along unchanged; only the drawer kind is upgraded."""
    from ledger import render as R

    _orig_make = R.make_scene

    _ROUTE = {          # beat type (run.kind) -> drawer kind (U7)
        'costTable': 'jpmTable',
        'decisionLadder': 'ladder3D',
        'spvRingfence': 'vault',
        'lockupVisual': 'wall',
    }

    def _make_scene_p1(run, plan: dict, chapter_label: str):
        if run.beats and run.beats[0]['id'] == 'open-0' and plan.get('kind') == 'stat':
            plan = {'kind': 'collapse', 'kicker': plan.get('kicker') or 'MARCH 2021',
                    'hero': {'value': plan.get('hero', {}).get('value', '$20,000,000,000'),
                             'tone': 'down'},
                    'label': plan.get('label') or 'gone in 48 hours · March 2021',
                    'source': plan.get('source')}
        else:
            new_kind = _ROUTE.get(run.kind)
            if new_kind is not None and plan.get('kind') in ('rows', 'ring', 'stat'):
                plan = dict(plan)
                plan['kind'] = new_kind
        return _orig_make(run, plan, chapter_label)

    R.make_scene = _make_scene_p1
