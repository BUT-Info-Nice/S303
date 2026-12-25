#!/usr/bin/env python3
"""Compatibility launcher for the isolated CLI dashboard test suite."""
from __future__ import annotations
import runpy
from pathlib import Path

if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "test_cli_isolated_db" / "run_suite.py"
    runpy.run_path(str(target), run_name="__main__")
