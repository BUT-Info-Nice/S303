"""Run browser-level invoice scenarios FACT-01..FACT-18."""
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
BROWSER = HERE.parent
if str(BROWSER) not in sys.path: sys.path.insert(0, str(BROWSER))
from test_card_isolated_db.terminal import orange, red

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--from', '--start-at', dest='start_at')
    group.add_argument('--tests', '--only', nargs='+', help='Sélection précise, ex. --tests FACT-01 FACT-05')
    args = parser.parse_args()
    def number(value):
        try: n=int(value.upper().removeprefix('FACT-'))
        except ValueError: n=0
        if not 1 <= n <= 18: parser.error(f'cas invalide: {value}; valeurs FACT-01 à FACT-18')
        return n
    selected = list(dict.fromkeys(number(x) for x in args.tests)) if args.tests else list(range(number(args.start_at),19)) if args.start_at else list(range(1,19))
    passed=[]; failed=[]; missing=[]
    for n in selected:
        case=f'FACT-{n:02d}'; print(f'\n===== {case} =====',flush=True)
        try: result=subprocess.run([sys.executable,str(HERE/f'test_fact{n:02d}.py')],cwd=HERE,check=False)
        except KeyboardInterrupt:
            print(f'\nSuite interrompue pendant {case}; les cas suivants ne sont pas exécutés.',file=sys.stderr); return 130
        if result.returncode==130: return 130
        if result.returncode==3: missing.append(case)
        elif result.returncode: failed.append((case,result.returncode))
        else: passed.append(case)
    print('\nRéussis : '+(', '.join(passed) if passed else 'aucun'))
    text='ÉCHECS : '+(', '.join(f'{c} (code {r})' for c,r in failed) if failed else 'aucun')
    print(red(text,sys.stdout) if failed else text)
    text='NON IMPLÉMENTÉS / NON LIVRÉS : '+(', '.join(missing) if missing else 'aucun')
    print(orange(text,sys.stdout) if missing else text)
    not_run=[f'FACT-{n:02d}' for n in range(1,19) if n not in selected]
    print('Non exécutés : '+(', '.join(not_run) if not_run else 'aucun'))
    return 1 if failed or missing else 0
if __name__=='__main__': raise SystemExit(main())
