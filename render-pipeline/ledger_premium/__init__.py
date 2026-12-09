"""ledger_premium — drop-in premium upgrade layer for the repo's render-pipeline.

Put this folder inside render-pipeline/ (next to ledger/) and run:

    python -m ledger_premium.render_up --out out --name the-private-ledger-premium

It imports the existing `ledger` package and upgrades WHAT THE VIEWER SEES:

  1. signature character  — ArchivistPlus: breathing idle, head squash on
     reactions, a touch nod exactly when a fingertip lands, shirt cuffs,
     wider coat silhouette, thumb on the palm pose.
  2. contact-first data   — bars are tapped at their real top edge, the
     network hub text is radially fitted (no mid-word ellipsis), curve
     mark labels move to a collision-free rail.
  3. layout bug fixes     — duplicate 03 badge (multi-family office rows),
     myth strike lines clipped inside the card (no overshoot onto the
     wall, origin line no longer crossed), presenter-card underline placed
     under the text (no descender collision), statement punch container
     enlarged, network satellites fully inside the board.
  4. retention pacing     — camera emphasis: every hero reveal gets a
     4 s punch-in that centres the element, then releases; an animated
     grain (4 cycling plates), a slow light sweep, and a brass entry wipe
     on the first 0.4 s of every scene run.
  5. same outputs         — MP4 + SRT + thumbnail + render report; audio
     is the repo's own pipeline (edge-tts when reachable, estimated word
     clock otherwise) plus its music bed and contact taps.

Free libraries only: Pillow + numpy + ffmpeg (already the pipeline's stack).
"""
