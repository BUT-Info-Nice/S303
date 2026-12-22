"""ANSI color helpers for the ORD test terminal output."""
from __future__ import annotations
import os
import sys
from typing import TextIO

RED = "\033[31m"
ORANGE = "\033[38;5;208m"
RESET = "\033[0m"


def color(text: str, code: str, stream: TextIO = sys.stdout) -> str:
    if os.getenv("NO_COLOR") is not None or os.getenv("TERM") == "dumb":
        return text
    try:
        enabled = stream.isatty()
    except (AttributeError, OSError):
        enabled = False
    return f"{code}{text}{RESET}" if enabled else text


def red(text: str, stream: TextIO = sys.stdout) -> str:
    return color(text, RED, stream)


def orange(text: str, stream: TextIO = sys.stdout) -> str:
    return color(text, ORANGE, stream)
