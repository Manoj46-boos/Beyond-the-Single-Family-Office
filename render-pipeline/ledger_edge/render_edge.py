from . import main as _edge_main      # applies E1-E7 on import
from . import pass2 as _pass2         # applies E8-E31 on import
run_quality_gates = _pass2.run_quality_gates


def main(argv=None):
    code = _edge_main(argv)
    import argparse, os
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='frm', type=float, default=0.0)
    ap.add_argument('--to', dest='to', type=float, default=None)
    a, _rest = ap.parse_known_args(argv)
    os.environ['LEDGER_TFROM'] = str(a.frm)
    if a.to:
        os.environ['LEDGER_TTO'] = str(a.to)
    run_quality_gates(os.environ.get('LEDGER_OUT', 'out'), os.environ.get('LEDGER_NAME', 'film'))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
