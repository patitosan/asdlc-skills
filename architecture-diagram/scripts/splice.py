#!/usr/bin/env python3
"""Move a diagram's data onto the skill's current engine.

    python3 -I splice.py <diagram.html> <template.html> <out.html>

Keeps everything between DATA START and DATA END in the diagram, and takes
everything else (the engine and the inlined renderer) from the template.
<out.html> may be the diagram itself. A diagram without the two markers was
not made by this skill: convert it by hand, as SKILL.md describes.
"""
from __future__ import annotations

import pathlib
import re
import sys

START = "<!-- ==================== DATA START ==================== -->"
END = "<!-- ==================== DATA END ==================== -->"
ENGINE = re.compile(r"Made with the architecture-diagram skill: (engine \d+, pele [\d.]+)")


def region(text: str, name: str) -> tuple[int, int]:
    start, end = text.find(START), text.find(END)
    if text.count(START) != 1 or text.count(END) != 1 or end < start:
        sys.exit(f"{name}: no DATA START ... DATA END region; was it made by the architecture-diagram skill?")
    return start, end + len(END)


def engine(text: str) -> str:
    found = ENGINE.search(text)
    return found.group(1) if found else "an unknown engine"


def main() -> int:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    diagram, template, out = (pathlib.Path(p) for p in sys.argv[1:])
    old, new = diagram.read_text(encoding="utf-8"), template.read_text(encoding="utf-8")
    a, b = region(old, str(diagram))
    c, d = region(new, str(template))
    out.write_text(new[:c] + old[a:b] + new[d:], encoding="utf-8")
    print(f"{out}: the data of {diagram} ({engine(old)}) on {engine(new)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
