#!/usr/bin/env python3
"""Print a diagram's data region: everything between its two marker comments.

    python3 -I get_data.py <diagram.html>

Read the region this way instead of opening the file: the renderer below the
engine is one 680 KB line. Fails unless each marker appears exactly once.
"""
from __future__ import annotations

import pathlib
import sys

START = "<!-- ==================== DATA START ==================== -->"
END = "<!-- ==================== DATA END ==================== -->"


def region(text: str, name: str) -> tuple[int, int]:
    """The offsets just after START and just before END."""
    starts, ends = text.count(START), text.count(END)
    if starts != 1 or ends != 1:
        sys.exit(f"{name}: expected one start marker and one end marker, found {starts} and {ends}")
    start, end = text.index(START) + len(START), text.index(END)
    if end < start:
        sys.exit(f"{name}: the end marker comes before the start marker")
    return start, end


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    diagram = pathlib.Path(sys.argv[1])
    text = diagram.read_text(encoding="utf-8")
    start, end = region(text, str(diagram))
    sys.stdout.write(text[start:end].strip("\n") + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
