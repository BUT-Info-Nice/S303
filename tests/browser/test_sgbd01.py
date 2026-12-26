#!/usr/bin/env python3
"""Run SGBD-01 alone using a disposable database."""
import sys

from test_card_isolated_db.support import run

raise SystemExit(run("SGBD-01", sys.argv[1:]))
