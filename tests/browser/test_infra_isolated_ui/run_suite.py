#!/usr/bin/env python3
"""Run the existing read-only SAE server diagnostics for INFRA selections."""
from __future__ import annotations
import argparse,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;BROWSER=HERE.parent
if str(BROWSER) not in sys.path:sys.path.insert(0,str(BROWSER))
from test_infra_isolated_ui.support import run_selected

def main()->int:
 parser=argparse.ArgumentParser(description=__doc__)
 group=parser.add_mutually_exclusive_group()
 group.add_argument('--from','--start-at',dest='start_at',metavar='INFRA-NN')
 group.add_argument('--tests','--only',nargs='+',metavar='INFRA-NN',help='Ex. --tests INFRA-02 INFRA-07 INFRA-20')
 args=parser.parse_args()
 def parse(value:str)->int:
  try:n=int(value.upper().removeprefix('INFRA-'))
  except ValueError:n=0
  if not 1<=n<=20:parser.error(f'cas invalide : {value}; valeurs INFRA-01 à INFRA-20')
  return n
 selected=list(dict.fromkeys(parse(v) for v in args.tests)) if args.tests else list(range(parse(args.start_at),21)) if args.start_at else list(range(1,21))
 cases=[f'INFRA-{n:02d}' for n in selected]
 print('Sélection demandée : '+', '.join(cases))
 print('Le dépôt fournit une suite serveur Bash indivisible et non destructive; elle est exécutée une seule fois pour ne pas répéter les contrôles système.')
 result=run_selected(cases)
 unrun=[f'INFRA-{n:02d}' for n in range(1,21) if n not in selected]
 print('Non sélectionnés : '+(', '.join(unrun) if unrun else 'aucun'))
 return result
if __name__=='__main__':raise SystemExit(main())
