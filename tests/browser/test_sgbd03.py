#!/usr/bin/env python3
"""Run SGBD-03 alone using a disposable database."""
import sys

from test_card_isolated_db.support import run

raise SystemExit(run("SGBD-03", sys.argv[1:]))
