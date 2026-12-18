"""S4 — chrome typography: the chapter chip must survive a phone screen.

Shipped-film evidence (rendered frames): the top-right chip "CHAPTER 3 / 9 ·
THE COST MATH NOBODY SHOWS YOU" is 40 px Manrope 700 in ink_faint (139,148,163)
on the navy wall — at 1080p that is ~9 px on a 6" phone and it is the ONLY
persistent wayfinding element, so viewers scrolling on mobile never see where
they are in the film.

Fix: same position and wording, but ivory2 text at 44 px on a navy pill with a
brass border (the notary-card look the film already uses), drawn over the faint
chrome. Statement and end frames keep the shipped "no chrome" rule; chapter
cards keep their own design.
"""
from __future__ import annotations

from PIL import ImageDraw

from ledger import render as R
from ledger.style import PAL, font, text_width
from ledger_premium import render_up as RU

_prev_frame_final = None

IVORY2 = PAL['ivory2']
NAVY = PAL['navy']
BRASS = PAL['brass']


def _frame_final_studio(tl, t, chrome: bool = True):
    img = _prev_frame_final(tl, t, chrome)
    if not chrome:
        return img
    card = R.card_at(tl, t)
    if card is not None:
        return img
    sc = R.scene_at(tl, t)
    if getattr(getattr(sc, 'plan', {}), 'get', lambda k: None)('kind') in ('statement', 'end'):
        return img
    ch = next((c for c in tl.chapters if c['start'] <= t < c.get('end', 1e18)), tl.chapters[-1])
    label = f"CHAPTER {ch['index'] + 1} / 9  ·  {ch['title']}".upper()
    f = font('ui', 700, 44)
    while text_width(label, f) > 560 and f.size > 34:
        f = font('ui', 700, f.size - 2)
    w = text_width(label, f)
    x1 = 1872
    x0 = x1 - w - 44
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, 32, x1, 88), radius=12, fill=NAVY, outline=BRASS, width=2)
    d.text((x0 + 22, 61), label, font=f, fill=IVORY2, anchor='lm')
    return img


def apply():
    global _prev_frame_final
    if _prev_frame_final is not None:
        return
    _prev_frame_final = RU.frame_final
    RU.frame_final = _frame_final_studio
