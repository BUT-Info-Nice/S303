#!/usr/bin/env python3
"""Run DOM-11 in disposable database/user; no shared DB writes."""
import sys
from test_cat07_isolated_db import main

sys.argv = [sys.argv[0], "--scenario", "dom11", *sys.argv[1:]]
raise SystemExit(main())
