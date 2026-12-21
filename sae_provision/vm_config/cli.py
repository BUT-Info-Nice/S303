from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from .config import VMConfig
from .transport import VMTransport
from .workflows import configure_client, configure_server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Configure les VM SAE après leur installation.")
    parser.add_argument("targets", nargs="*", choices=("server", "client", "all"),
                        help="Cibles à configurer; défaut : server client")
    args = parser.parse_args(argv)
    try:
        root = Path(__file__).resolve().parents[2]
        config = VMConfig.from_env(root)
        transport = VMTransport(config)
        for target in dict.fromkeys(args.targets or ["server", "client"]):
            roles = ("server", "client") if target == "all" else (target,)
            for role in roles:
                (configure_server if role == "server" else configure_client)(config, transport)
        return 0
    except (OSError, ValueError, RuntimeError, TimeoutError, subprocess.CalledProcessError) as exc:
        print(f"[config][ERREUR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
