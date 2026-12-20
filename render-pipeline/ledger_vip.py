"""ledger_vip — tested repair layer for the shipped ledger3d.integrate chain.

Fixes verified on-screen defects (see review):
  VIP-1  host beats render with NO character: ledger_upgrade.production.py:449
         (`_cls.presenter = _cls.presenter`) froze the pre-3D factory as a class
         attribute on PresenterScene, so ledger3d.integrate's Scene.presenter
         patch never reaches host scenes; their ArchivistPlus has draw() stubbed
         out by integrate._draw_stub -> nothing is drawn.
  VIP-2  statement beats render with NO character: ledger_upgrade/fixes.py:361
         (_statement_build2) re-assigns self.ch = ArchivistPlus(...) after the
         3D conversion chain has run, silently downgrading the figure to the
         stubbed 2D class.
  VIP-3  chapter-card walker same problem (scenes_fix._chapter_card_init builds
         ArchivistPlus directly).
Mechanism: one frame-level guard that converts ANY live ArchivistPlus character
to Archivist3D right before drawing. Robust against the whole 20-layer chain —
no patch-order reasoning required.

Usage:
    import ledger_vip           # after ledger3d.integrate (it re-wires the frame)
    python -m ledger_vip --from S --to S --out DIR --name FILE
"""
from __future__ import annotations

import os
import sys

_PKG = os.environ.get('LEDGER_PKG')
if _PKG and _PKG not in sys.path:
    sys.path.insert(0, _PKG)

import ledger.render as R  # noqa: E402
import ledger.scenes as SC  # noqa: E402
from ledger3d.camera3d import BOARD_Z  # noqa: E402
from ledger3d.figure3d import Archivist3D  # noqa: E402
from ledger_premium.upgrades import ArchivistPlus  # noqa: E402
from ledger_premium import render_up as RU  # noqa: E402
import ledger3d.integrate as I3D  # noqa: E402  (the chain must be applied first)

print('ledger_vip applied (VIP-1/2/3: every live figure becomes the 3D Archivist)')


def _vip_character(ch):
    """Convert a live 2D ArchivistPlus into the 3D Archivist (draw3d path)."""
    if ch is None or isinstance(ch, Archivist3D):
        return ch
    ch.__class__ = Archivist3D
    ch.z = 90.0
    ch.target_z = BOARD_Z
    return ch


_orig_frame_up_3d = I3D.frame_up_3d


def _frame_up_vip(tl, t: float, chrome: bool = True):
    card = R.card_at(tl, t)
    sc = None if card is not None else R.scene_at(tl, t)
    ch = getattr(card, 'ch', None) if card is not None else getattr(sc, 'ch', None)
    _vip_character(ch)                     # VIP-1/2/3: any survivor becomes 3D
    return _orig_frame_up_3d(tl, t, chrome)


I3D.frame_up_3d = _frame_up_vip
RU.frame_up = _frame_up_vip              # frame_final_3d reads RU.frame_up via module attr
_orig_frame_final_3d = I3D.frame_final_3d


def _frame_final_vip(tl, t: float, chrome: bool = True):
    # frame_final_3d closes over the module-global frame_up_3d at def time, so
    # re-derive it here explicitly (same body, with the VIP guard).
    card = R.card_at(tl, t)
    sc = None if card is not None else R.scene_at(tl, t)
    ch = getattr(card, 'ch', None) if card is not None else getattr(sc, 'ch', None)
    _vip_character(ch)
    return RU._grain(_frame_up_vip(tl, t, chrome), t)


I3D.frame_final_3d = _frame_final_vip
RU.frame_final = _frame_final_vip


def main(argv=None):
    return RU.main(argv)


if __name__ == '__main__':
    main()
