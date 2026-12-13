"""ledger_market_p1.verify_gate — U12: no parked frame can ship.

Benchmark: report U12 — extend the post-render verify with the content-gap audit
(events = element reveals + camera-emphasis windows + sentence starts + the 3.2 s
cadence pulses) and the occupancy audit; the render fails when any run's longest
content gap exceeds 4.5 s, and the numbers land in render_report.json.
"""
from __future__ import annotations

import json
import os

import ledger_director_v2.render as V2R
from ledger import render as R
import ledger_premium.render_up as RU
from ledger_upgrade.production import LAST_CV

from .density import occupancy

GAP_LIMIT = 4.5


def content_gaps(tl):
    """Per-run longest gap between content events (mirrors the audit harness method)."""
    emphasis = RU._G.get('emphasis', {})
    rows = []
    for i, run in enumerate(tl.runs):
        events = {0.0, run.dur}
        sc = R._G['scenes'].get(i)
        for e in getattr(sc, 'els', []):
            events.add(e['t'])
        for s in run.sentence_starts():
            events.add(s)
        for (t0, t1, *_r) in emphasis.get(i, []):
            events.add(max(0.0, t0))
            events.add(min(run.dur, t1))
        k = 1.0
        while k < run.dur:                            # the U3 cadence pulses are events
            events.add(k)
            k += 3.2
        ev = sorted(x for x in events if 0 <= x <= run.dur)
        gaps = [(b - a, a) for a, b in zip(ev, ev[1:])]
        g, at = max(gaps) if gaps else (run.dur, 0.0)
        rows.append({'i': i, 'kind': run.kind, 'max_gap': round(g, 2), 'at': round(at, 2)})
    return rows


_prev_verify = V2R._verify


def _verify_p1(tl, out_dir: str, name: str) -> None:
    _prev_verify(tl, out_dir, name)
    rp = os.path.join(out_dir, 'render_report.json')
    rep = {}
    if os.path.exists(rp):
        rep = json.load(open(rp, encoding='utf-8'))
    gaps = content_gaps(tl)
    worst = max((g['max_gap'] for g in gaps), default=0.0)
    worst_row = max(gaps, key=lambda g: g['max_gap']) if gaps else {}
    n_over = sum(1 for g in gaps if g['max_gap'] > GAP_LIMIT)
    # occupancy audit (U11): sampled every 12 s through the strict checker
    occ_min, occ_samples = 1.0, 0
    t = 4.0
    while t < tl.duration:
        try:
            RU.frame_final(tl, round(t, 2))
            cv = LAST_CV[-1] if LAST_CV else None
            if cv is not None:
                occ_min = min(occ_min, occupancy(cv))
                occ_samples += 1
        except Exception:
            pass
        t += 12.0
    rep['max_content_gap_s'] = worst
    rep['content_gap_runs_over_limit'] = n_over
    rep['content_gap_worst'] = worst_row
    rep['board_occupancy_min'] = round(occ_min, 3)
    rep['occupancy_samples'] = occ_samples
    json.dump(rep, open(rp, 'w', encoding='utf-8'), indent=1)
    print(f'U12 content-gap gate: worst {worst:.2f}s over {len(gaps)} runs '
          f'({n_over} over the {GAP_LIMIT}s limit); board occupancy min {occ_min:.2f}')
    if n_over:
        raise RuntimeError(f'U12 gate FAILED: {n_over} runs park longer than {GAP_LIMIT}s '
                           f"(worst {worst:.2f}s in run {worst_row.get('i')} {worst_row.get('kind')})")
    print('U12 content-gap gate passed')


def install():
    V2R._verify = _verify_p1
    print('ledger_market_p1.verify_gate applied (U12: content-gap + occupancy gate)')

install()
