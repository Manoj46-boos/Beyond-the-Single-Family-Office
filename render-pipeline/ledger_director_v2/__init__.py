"""ledger_director_v2 — the audit-response layer for The Private Ledger.

Applies every fix (V-01..V-22) from the frame-quality review's Part 2 and every
implementable upgrade (R1..R13) from Part 3, on top of the existing chain:

    ledger -> ledger_premium -> ledger_upgrade.fixes -> retention -> production
           -> ledger_director -> THIS PACKAGE (last, wins).

Entry point (Kaggle notebook uses this line):
    python -m ledger_director_v2.render [--from S] [--to S] --out DIR --name FILE

Same outputs as ledger_director.render (mp4, srt, thumbnail, chapters, render_report.json)
plus three new report fields from the audit gates: `ellipsis_strings`,
`presenter_slice_frames` and `v2_verify`.
"""
