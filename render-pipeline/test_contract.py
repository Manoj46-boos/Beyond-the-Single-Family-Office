"""Import-order contract test (U-10, review). Run from render-pipeline/:
    LEDGER_PKG=$PWD LEDGER_TTS=0 python3 test_contract.py
Fails when a later patch layer re-owns what the shipped chain must own — the class of
regression that erased the presenter on 32 beats (F-01).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('LEDGER_PKG', HERE)
os.environ.setdefault('LEDGER_TTS', '0')
for p in (os.path.dirname(HERE), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import ledger3d.integrate as I            # noqa: E402  (applies the whole chain + pulse)
import ledger.scenes as SC                # noqa: E402
from ledger.scenes_b import PresenterScene, StatementScene  # noqa: E402

fails = []

if SC.Scene.presenter.__module__ != 'ledger3d.integrate':
    fails.append(f'Scene.presenter is {SC.Scene.presenter.__module__}, not the 3D factory')
if 'presenter' in PresenterScene.__dict__:
    fails.append('PresenterScene shadows Scene.presenter (the F-01 factory freeze is back)')
if not hasattr(I, '_as_3d'):
    fails.append('integrate.frame_up_3d lost the frame-level 3D conversion guard')
try:
    import ledger_pulse as P  # noqa: F401
except Exception as exc:                   # noqa: BLE001
    fails.append(f'ledger_pulse import failed: {exc}')
if SC.Scene.ripple.__module__ != 'ledger_pulse':
    fails.append('pulse accent-flash (Scene.ripple) is not the last owner')
if SC.Scene.tick.__module__ != 'ledger_pulse':
    fails.append('pulse moments/clamp (Scene.tick) is not the last owner')

# build probe: a host scene and a statement scene must both carry a 3D-capable figure
from ledger_premium import render_up as RU  # noqa: E402
tl = RU.load(os.environ['LEDGER_PKG'])
for want in ('host', 'bigText'):
    for r in tl.runs:
        if r.beats and r.beats[0].get('type') == want:
            sc = RU.plan_for_fixed and __import__('ledger.render', fromlist=['make_scene']) \
                .make_scene(r, RU.plan_for_fixed(r), r.chapter['title'])
            if getattr(sc, 'ch', None) is None or not hasattr(sc.ch, 'draw3d'):
                fails.append(f'{want} scene built without a 3D-capable character')
            break

if fails:
    print('CONTRACT FAILED:')
    for f in fails:
        print('  -', f)
    raise SystemExit(1)
print('contract OK: 3D factory reaches host/statement scenes; frame guard present; pulse layer active')
