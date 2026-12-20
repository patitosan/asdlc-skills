#!/usr/bin/env python3
"""Replace a diagram's data region with the contents of a file.

    python3 -I set_data.py <diagram.html> <data-file>

<data-file> holds what goes between the two marker comments, without the
markers: the structures and the DIAGRAM script. Everything outside the region
is left as it is. Fails, and writes nothing, unless each marker appears
exactly once in the diagram and not at all in the data file.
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
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    diagram, source = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    text, data = diagram.read_text(encoding="utf-8"), source.read_text(encoding="utf-8")
    if START in data or END in data:
        sys.exit(f"{source}: holds a marker comment; it should hold only what goes between them")
    start, end = region(text, str(diagram))
    new = text[:start] + "\n" + data.strip("\n") + "\n" + text[end:]
    if new == text:
        print(f"{diagram}: the data region already matches {source}")
        return 0
    diagram.write_text(new, encoding="utf-8")
    print(f"{diagram}: data region replaced with {source} ({len(data.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
