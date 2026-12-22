#!/usr/bin/env python3
"""Run DOM-02 using the disposable database harness and an isolated domain row."""
from __future__ import annotations

import sys

from test_cat07_isolated_db import main

if __name__ == "__main__":
    sys.argv = [sys.argv[0], "--scenario", "dom02", *sys.argv[1:]]
    raise SystemExit(main())
