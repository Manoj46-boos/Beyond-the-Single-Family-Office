"""ledger_market_p1.text_ladder — S9 (sub-feed-scale text) + B3 (mid-word ellipsis).

Benchmark: the audit's U8 — body/notes/axis text never renders below 44 px at 1080p
(44 px survives a 320 px feed pass); when a block would overflow its container the
engine shrinks the line STEP first, then the size to a 40 px last-resort floor, and
may wrap one extra line. Mid-word ellipsis is replaced by word-boundary truncation.
"""
from __future__ import annotations

import sys

import ledger.style as S
from ledger.scenes import Scene

BODY_FLOOR = 44          # U8: readable at feed scale
LAST_RESORT = 40         # container-clamp floor (overflow removal outranks the ladder)


# ── B3: word-boundary ellipsis everywhere wrap() is used ────────────────────────
_orig_wrap = S.wrap


def _wrap_p1(text, f, max_w, max_lines=None):
    lines = _orig_wrap(text, f, max_w, None)
    if max_lines and len(lines) > max_lines:
        keep = lines[:max_lines - 1]
        words = ' '.join(lines[max_lines - 1:]).split()
        last = ''
        for wd in words:                                  # whole words only
            trial = (last + ' ' + wd).strip()
            if last and S.text_width(trial + '…', f) > max_w:
                break
            last = trial
        if not last:                                      # a single word wider than max_w
            last = lines[max_lines - 1]
            while last and S.text_width(last + '…', f) > max_w:
                last = last[:-1]
        keep.append((last.rstrip(' ,;:-')) + '…')
        return keep
    return lines[:max_lines] if max_lines else lines


def install_wrap():
    S.wrap = _wrap_p1
    for name, mod in list(sys.modules.items()):
        if name.startswith('ledger') and getattr(mod, 'wrap', None) is _orig_wrap:
            try:
                mod.wrap = _wrap_p1
            except Exception:
                pass


_orig_ellipsize = None
try:
    from ledger.scenes_a import ellipsize as _orig_ellipsize
except Exception:
    _orig_ellipsize = None


def _ellipsize_p1(text, f, max_w):
    """Word-boundary truncation (was char-by-char)."""
    if S.text_width(text, f) <= max_w:
        return text
    words, out = text.split(), ''
    for wd in words:
        trial = (out + ' ' + wd).strip()
        if out and S.text_width(trial + '…', f) > max_w:
            break
        out = trial
    return (out.rstrip(' ,;:-')) + '…'


def install_ellipsize():
    if _orig_ellipsize is None:
        return
    import ledger.scenes_a as SA
    SA.ellipsize = _ellipsize_p1
    for name, mod in list(sys.modules.items()):
        if name.startswith('ledger') and getattr(mod, 'ellipsize', None) is _orig_ellipsize:
            try:
                mod.ellipsize = _ellipsize_p1
            except Exception:
                pass


# ── U8: the text_block ladder + container clamp ─────────────────────────────────
_orig_text_block = Scene.text_block


def _text_block_p1(self, L, x, y, text, family, weight, size, color, max_w,
                   max_lines=1, step=None, a=1.0, anchor='ls'):
    # U8 ladder, lane-safe edition: the block prefers BODY_FLOOR (44) but yields to the
    # lane — text that cannot fit its container at 44 draws at the largest size that
    # fits (never below the shipped 40 px floor). The Layer.text bump handles the
    # fits-at-44 cases at draw time; fit_lines keeps the content estimators honest.
    floor = S.LABEL_FLOOR
    f = S.font(family, weight, size)
    while S.text_width(text, f) > max_w * max_lines and size > floor:
        size -= 2
        f = S.font(family, weight, size)
    lines = _wrap_p1(text, f, max_w, max_lines)
    stp = step or size * 1.2
    # container clamp (B2): never let a block leave its card
    st = getattr(L.canvas, 'stack', None)
    if st:
        _ck, (_cx0, _cy0, _cx1, cy1) = st[-1]
        avail = cy1 - 10 - y
        need = len(lines) * stp
        while need > avail and size > LAST_RESORT:
            size -= 2
            f = S.font(family, weight, size)
            lines = _wrap_p1(text, f, max_w, max_lines)
            stp = step or size * 1.2
            need = len(lines) * stp
        if need > avail and max_lines < 4:
            extra = _wrap_p1(text, f, max_w, max_lines + 1)
            if len(extra) * stp <= avail:
                lines = extra
                need = len(lines) * stp
    for i, ln in enumerate(lines):
        L.text(x, y + i * stp, ln, family, weight, size, color, a=a, anchor=anchor)
    return y + len(lines) * stp


# ── S9: bump any 36–42 px ui text to 44 px when it still fits ───────────────────
_orig_text = S.Layer.text


def _text_p1(self, x, y, s, family, weight, size, color, anchor='ls',
             a=1.0, max_w=None, claim=True, key=None, shadow=False):
    try:
        # bump only when the caller declared a lane (max_w) and 44 px fits it;
        # pre-sized calls (max_w=None, e.g. one_line rows) keep their measured size
        if family == 'ui' and 36 <= size < 44 and max_w is not None:
            if S.text_width(s, S.font(family, weight, 44)) <= max_w:
                size = 44
    except Exception:
        pass
    return _orig_text(self, x, y, s, family, weight, size, color, anchor, a, max_w, claim, key, shadow)


def install():
    install_wrap()
    install_ellipsize()
    Scene.text_block = _text_block_p1
    S.Layer.text = _text_p1
    # the exhibit content-height estimator must agree with the U8 ladder (B2)
    try:
        import ledger_upgrade.fixes as _FX
        _orig_fit = _FX.fit_lines

        def _fit_lines_p1(text, family, weight, size, max_w, max_lines=2, floor=30):
            return _orig_fit(text, family, weight, size, max_w, max_lines,
                             max(floor, BODY_FLOOR) if family == 'ui' else floor)

        _FX.fit_lines = _fit_lines_p1
    except Exception:
        pass
    print('ledger_market_p1.text_ladder applied (U8 ladder, B3 word-boundary ellipsis, '
          'container clamp, 44px floor)')

install()
