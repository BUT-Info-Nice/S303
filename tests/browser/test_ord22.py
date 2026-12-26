#!/usr/bin/env python3
"""Run ORD-22 alone using a disposable database."""
import sys

from test_card_isolated_db.support import run

raise SystemExit(run("ORD-22", sys.argv[1:]))
