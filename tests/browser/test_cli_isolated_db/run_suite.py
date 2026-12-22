"""Run CLI-01..CLI-08 one at a time and report real child exit codes."""
from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BROWSER = HERE.parent
if str(BROWSER) not in sys.path:
    sys.path.insert(0, str(BROWSER))
from test_card_isolated_db.terminal import red


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", "--start-at", dest="start_at", default="CLI-01")
    args = parser.parse_args()
    try:
        first = int(args.start_at.upper().removeprefix("CLI-"))
        if first < 1 or first > 8:
            raise ValueError
    except ValueError:
        parser.error("--from doit être compris entre CLI-01 et CLI-08")

    passed: list[str] = []
    failed: list[tuple[str, int]] = []
    for number in range(first, 9):
        case = f"CLI-{number:02d}"
        print(f"\n===== {case} =====", flush=True)
        result = subprocess.run(
            [sys.executable, str(HERE / f"test_cli{number:02d}.py")],
            cwd=HERE, check=False,
        )
        if result.returncode == 130:
            print(f"Suite interrompue pendant {case}; les cas suivants ne sont pas exécutés.", file=sys.stderr)
            return 130
        (failed if result.returncode else passed).append((case, result.returncode) if result.returncode else case)
    print("\nRéussis : " + (", ".join(passed) if passed else "aucun"))
    summary = "Échecs : " + (", ".join(f"{case} (code {code})" for case, code in failed) if failed else "aucun")
    print(red(summary, sys.stdout) if failed else summary)
    skipped = [f"CLI-{n:02d}" for n in range(1, first)]
    print("Non exécutés : " + (", ".join(skipped) if skipped else "aucun"))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
