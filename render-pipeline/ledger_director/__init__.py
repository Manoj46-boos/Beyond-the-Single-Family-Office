"""ledger_director — the final upgrade layer (applied LAST, after ledger_upgrade.production).

Import order: ledger -> ledger_premium -> ledger_upgrade.fixes -> retention -> production
-> ledger_director (this package).

Upgrades, ranked by viewer impact:
  D-01  text integrity: fit_stacked absolute/relative bug (detail lines were silently
        truncated on every tall row: ladder, pillars, trapdoor, playbook, tradeoffs)
  D-02  header kickers wrap inside the board instead of overflowing into the chapter chrome
  D-03  ghost structure: not-yet-revealed rows/panels/eras draw as faint dashed outlines so
        the board never reads as an empty navy page (pattern-interrupt / full-structure style)
  D-04  character v4: readable silhouette at feed scale — larger head, slimmer torso, natural
        arm hang (no clasped-crotch idle), rounded shoulder caps instead of jutting pads,
        sclera + defined brows/mouth, slimmer coat tails, 3-finger hands
  D-05  honest pointing: dashed brass sight-line from fingertip to far targets; contact
        ripples clamped to the touched edge (kills the floating-ring artifact)
  D-06  balance scale: the hand grips the pan rim for the whole run, not one beat
  D-07  camera v4: punch to 1.12 with real presenter-aware clamps (nothing clipped)
  D-08  restored upgrades that production silently lost: trapdoor fist knock + shiver,
        chapter-card promise strap
  D-09  versus/two-column panels reveal 0.9 s apart (no half-empty comparisons)
  D-10  statement scenes: punch text 88 px, presenter enters a beat earlier

Free libraries only (Pillow + numpy), CPU-only, same CLI and outputs as render_up2:
    python -m ledger_director.render  [--from S] [--to S] --out DIR --name FILE
"""
