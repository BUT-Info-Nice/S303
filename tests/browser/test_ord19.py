#!/usr/bin/env python3
"""Run ORD-19 alone using a disposable database."""
import sys

from test_card_isolated_db.support import run

raise SystemExit(run("ORD-19", sys.argv[1:]))
