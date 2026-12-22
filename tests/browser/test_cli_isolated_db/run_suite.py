"""Run CLI-01..CLI-17 one at a time and report real child exit codes."""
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
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--from", "--start-at", dest="start_at", metavar="CLI-NN")
    selection.add_argument("--tests", "--only", nargs="+", metavar="CLI-NN", help="Lancer une ou plusieurs sélections précises, ex. --tests CLI-02 CLI-05 CLI-08")
    args = parser.parse_args()

    def parse_case(value: str) -> int:
        try:
            number = int(value.upper().removeprefix("CLI-"))
            if 1 <= number <= 17:
                return number
        except ValueError:
            pass
        parser.error(f"cas CLI invalide : {value}; valeurs acceptées CLI-01 à CLI-17")
        raise AssertionError("argparse.error doit terminer le programme")

    if args.tests:
        selected = list(dict.fromkeys(parse_case(value) for value in args.tests))
    elif args.start_at:
        selected = list(range(parse_case(args.start_at), 18))
    else:
        selected = list(range(1, 18))

    passed: list[str] = []
    failed: list[tuple[str, int]] = []
    unimplemented: list[str] = []
    for number in selected:
        case = f"CLI-{number:02d}"
        print(f"\n===== {case} =====", flush=True)
        try:
            result = subprocess.run(
                [sys.executable, str(HERE / f"test_cli{number:02d}.py")],
                cwd=HERE, check=False,
            )
        except KeyboardInterrupt:
            print(f"\nSuite interrompue pendant {case}; les cas restants ne sont pas exécutés.", file=sys.stderr)
            return 130
        if result.returncode == 130:
            print(f"Suite interrompue pendant {case}; les cas suivants ne sont pas exécutés.", file=sys.stderr)
            return 130
        if result.returncode == 3:
            unimplemented.append(case)
        elif result.returncode:
            failed.append((case, result.returncode))
        else:
            passed.append(case)
    print("\nRéussis : " + (", ".join(passed) if passed else "aucun"))
    failure_summary = "ÉCHECS : " + (", ".join(f"{case} (code {code})" for case, code in failed) if failed else "aucun")
    implementation_summary = "NON IMPLÉMENTÉS / NON LIVRÉS : " + (", ".join(unimplemented) if unimplemented else "aucun")
    print(red(failure_summary, sys.stdout) if failed else failure_summary)
    print(orange(implementation_summary, sys.stdout) if unimplemented else implementation_summary)
    not_run = [f"CLI-{n:02d}" for n in range(1, 18) if n not in selected]
    print("Non exécutés : " + (", ".join(not_run) if not_run else "aucun"))
    return 1 if failed or unimplemented else 0


if __name__ == "__main__":
    raise SystemExit(main())
