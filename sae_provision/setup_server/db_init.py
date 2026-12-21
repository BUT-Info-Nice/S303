from __future__ import annotations

import sys

from .database import initialize_database


def main() -> int:
    try:
        initialize_database()
        return 0
    except Exception as exc:
        print(f"[sae-init-db][ERREUR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
