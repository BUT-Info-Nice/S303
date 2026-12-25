#!/usr/bin/env python3
"""Compatibility launcher for ADMIN browser scenarios."""
from pathlib import Path
import runpy

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).resolve().parent / 'test_admin_isolated_ui' / 'run_suite.py'), run_name='__main__')
