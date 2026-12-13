"""ledger_x2 - flaw-fix and next-tier upgrade layer for "The Private Ledger".

Import-order contract (same pattern the repo layers use): the patch modules are
applied by importing ledger_x2.patches AFTER the full chain has been imported.
The entry points (ledger_x2.render, ledger_x2.audit_chain) enforce that order.
`python -m ledger_x2.render --out DIR --name FILE` is the Kaggle entry point.
"""
