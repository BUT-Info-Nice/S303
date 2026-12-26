#!/usr/bin/env python3
"""Run browser-driven ADMIN-01..ADMIN-16 scenarios."""
from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BROWSER = HERE.parent
if str(BROWSER) not in sys.path:
    sys.path.insert(0, str(BROWSER))
from test_card_isolated_db.terminal import orange, red

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--from', '--start-at', dest='start_at', metavar='ADMIN-NN')
    group.add_argument('--tests', '--only', nargs='+', metavar='ADMIN-NN')
    parser.add_argument(
        '--self-check',
        action='store_true',
        help="Ne lance aucun navigateur : vérifie seulement que les pages statiques de la console sont à jour.",
    )
    args = parser.parse_args()
    if args.self_check:
        check = subprocess.run(
            [sys.executable, str(BROWSER / 'generer_admin_statique.py'), '--check'], check=False
        )
        if check.returncode:
            print(red('ÉCHEC self-check ADMIN — pages statiques périmées'), file=sys.stderr)
            return 1
        print('OK self-check ADMIN — console statique dérivée des vues PHP')
        return 0
    def number(value: str) -> int:
        try: n = int(value.upper().removeprefix('ADMIN-'))
        except ValueError: n = 0
        if not 1 <= n <= 16: parser.error(f'cas invalide : {value}; valeurs ADMIN-01 à ADMIN-16')
        return n
    selected = list(dict.fromkeys(number(v) for v in args.tests)) if args.tests else list(range(number(args.start_at), 17)) if args.start_at else list(range(1, 17))
    passed, failed, missing = [], [], []
    for n in selected:
        case = f'ADMIN-{n:02d}'
        print(f'\n===== {case} =====', flush=True)
        try:
            result = subprocess.run([sys.executable, str(HERE / f'test_admin{n:02d}.py')], cwd=HERE, check=False)
        except KeyboardInterrupt:
            print(f'\nSuite interrompue pendant {case}; les cas suivants ne sont pas exécutés.', file=sys.stderr)
            return 130
        if result.returncode == 130: return 130
        if result.returncode == 3: missing.append(case)
        elif result.returncode: failed.append((case, result.returncode))
        else: passed.append(case)
    print('\nRéussis : ' + (', '.join(passed) if passed else 'aucun'))
    line = 'ÉCHECS : ' + (', '.join(f'{case} (code {code})' for case,code in failed) if failed else 'aucun')
    print(red(line, sys.stdout) if failed else line)
    line = 'NON IMPLÉMENTÉS / NON LIVRÉS : ' + (', '.join(missing) if missing else 'aucun')
    print(orange(line, sys.stdout) if missing else line)
    not_run = [f'ADMIN-{n:02d}' for n in range(1,17) if n not in selected]
    print('Non exécutés : ' + (', '.join(not_run) if not_run else 'aucun'))
    return 1 if failed or missing else 0

if __name__ == '__main__': raise SystemExit(main())
