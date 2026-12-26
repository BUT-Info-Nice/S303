#!/usr/bin/env python3
"""Run ORD-02 alone using a disposable database."""
import sys

from test_card_isolated_db.support import run

raise SystemExit(run("ORD-02", sys.argv[1:]))
