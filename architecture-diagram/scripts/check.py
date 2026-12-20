#!/usr/bin/env python3
"""Check a diagram in a headless browser: its status, its problems, and a
screenshot of every view, every trace and every colour mode.

    python3 -I check.py <diagram.html> [--out DIR] [--only NAME,NAME] [--legend] [--size 1600x1000]

Prints the problems the page found once, then only the states that have a
problem of their own, then one closing line. Screenshots go to --out, by
default <diagram>.check/ beside the file; a nonempty directory gets a fresh run subfolder. Besides
one PNG per state, it writes contact-sheet.png: every view and colour mode
tiled in one image, for a single look. --only takes state names as printed,
such as view-next,trace-next-search, for a quick pass over one part.

Exit status: 0 ready, 1 problems or a failed render, 2 no browser found (set
CHROME to a Chrome, Edge or Chromium binary).
"""
from __future__ import annotations

import argparse
import html
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

BROWSERS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
    "microsoft-edge", "msedge", "chrome",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
)
SHEET_COLUMNS = 2
SHEET_TILE_WIDTH = 800


def find_browser() -> str | None:
    named = os.environ.get("CHROME")
    candidates = (named,) + BROWSERS if named else BROWSERS
    found = (shutil.which(c) or (c if os.path.isfile(c) else None) for c in candidates)
    return next((c for c in found if c), None)


def attr(dom: str, name: str) -> str:
    tag = re.search(r"<html\b[^>]*>", dom)
    value = re.search(rf'\bdata-{name}="([^"]*)"', tag.group(0)) if tag else None
    return html.unescape(value.group(1)) if value else ""


def problems(dom: str) -> list[str]:
    box = re.search(r'<div id="problems"([^>]*)>(.*?)</div>', dom, re.S)
    if not box or "hidden" in box.group(1):
        return []
    title = re.search(r"<b>(.*?)</b>", box.group(2), re.S)
    items = re.findall(r"<li>(.*?)</li>", box.group(2), re.S)
    return [html.unescape(t) for t in ([title.group(1)] if title else []) + items]


def contact_sheet(tiles: list[tuple[str, pathlib.Path]], out: pathlib.Path, width: int, height: int) -> str:
    """Write an HTML page that tiles the screenshots with their names, and return
    the window size that fits it; the browser then screenshots the page."""
    tile_height = round(SHEET_TILE_WIDTH * height / width)
    cells = "".join(
        f'<figure><img src="{html.escape(path.name)}"><figcaption>{html.escape(name)}</figcaption></figure>'
        for name, path in tiles)
    (out / "contact-sheet.html").write_text(
        "<!DOCTYPE html><meta charset=utf-8><style>"
        "body{margin:0;padding:8px;background:#e9ecf1;font:14px system-ui,sans-serif;"
        f"display:grid;grid-template-columns:repeat({SHEET_COLUMNS},{SHEET_TILE_WIDTH}px);gap:8px}}"
        f"figure{{margin:0;background:#fff}}img{{display:block;width:{SHEET_TILE_WIDTH}px;height:{tile_height}px}}"
        "figcaption{padding:4px 8px;color:#333}"
        f"</style>{cells}", encoding="utf-8")
    rows = -(-len(tiles) // SHEET_COLUMNS)
    sheet_width = SHEET_COLUMNS * SHEET_TILE_WIDTH + (SHEET_COLUMNS + 1) * 8
    sheet_height = rows * (tile_height + 34) + (rows + 1) * 8
    return f"{sheet_width}x{sheet_height}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("diagram")
    parser.add_argument("--out", "--shots", dest="out",
                        help="folder for the screenshots (default: <diagram>.check/ beside the file)")
    parser.add_argument("--only", help="comma-separated state names to check, as printed")
    parser.add_argument("--legend", action="store_true", help="keep the legend open in the screenshots")
    parser.add_argument("--size", default="1600x1000", help="window size, WIDTHxHEIGHT")
    args = parser.parse_args()

    browser = find_browser()
    if not browser:
        print("No headless browser found. Set CHROME to a Chrome, Edge or Chromium binary, "
              "or open the file yourself and look for the banner under the header.")
        return 2
    page = pathlib.Path(args.diagram).resolve()
    out = pathlib.Path(args.out).resolve() if args.out else page.with_name(page.stem + ".check")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        out = pathlib.Path(tempfile.mkdtemp(prefix="run-", dir=out))
    with tempfile.TemporaryDirectory(prefix="diagram-check-profile-") as profile:
        return check(args, browser, page, out, profile)


def check(args, browser, page, out, profile) -> int:
    width, height = (int(n) for n in args.size.split("x"))

    def run(target: str, *flags: str, size: str = args.size) -> str:
        done = subprocess.run(
            [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
             f"--user-data-dir={profile}", f"--window-size={size.replace('x', ',')}",
             "--virtual-time-budget=5000", *flags, target],
            capture_output=True, text=True, timeout=90)
        if done.returncode:
            sys.exit(f"Browser failed with exit status {done.returncode}")
        for flag in flags:
            if flag.startswith("--screenshot="):
                shot = pathlib.Path(flag.partition("=")[2])
                if not shot.is_file() or shot.stat().st_size == 0:
                    sys.exit(f"No screenshot produced for {shot.name}")
        return done.stdout

    def at(fragment: str) -> str:
        return page.as_uri() + (f"#{fragment}" if fragment else "")

    first = run(at(""), "--dump-dom")
    status = attr(first, "diagram") or "no status: the engine never ran"
    found = problems(first)
    print(f"page: {page}\nstatus: {status}")
    for line in found:
        print(f"problem: {line}")

    views = attr(first, "views").split()
    if not views or status != "ready" or found:
        return 1
    traces = attr(first, "traces").split()
    if any(t.count("/") != 1 for t in traces):
        sys.exit("Invalid trace identifier")
    states = (
        [(f"view-{v}", f"view={v}") for v in views]
        + [(f"trace-{t.replace('/', '-')}", f"view={t.split('/')[0]}&trace={t.split('/')[1]}") for t in attr(first, "traces").split()]
        + [(f"colour-{c}", f"view={views[0]}&colour={c}") for c in attr(first, "colours").split() if views]
    )
    names = [name for name, _ in states]
    if len(set(names)) != len(names) or any(not re.fullmatch(r"[A-Za-z0-9_.-]+", n) for n in names):
        sys.exit("Invalid or ambiguous screenshot names")
    if args.only:
        wanted = {name.strip() for name in args.only.split(",")}
        unknown = wanted - {name for name, _ in states}
        if unknown:
            sys.exit(f"problem: --only names no such state: {', '.join(sorted(unknown))}")
        states = [s for s in states if s[0] in wanted]
    hide = "" if args.legend else "&legend=hidden"

    failed, tiles = [], []
    for name, fragment in states:
        dom = run(at(fragment), "--dump-dom")
        state = attr(dom, "diagram")
        own = [p for p in problems(dom) if p not in found]
        if state != "ready":
            failed.append(name)
            print(f"  {name}: failed: {'; '.join(own) or 'the render failed'}")
        elif own:
            failed.append(name)
            print(f"  {name}: {'; '.join(own)}")
        shot = out / f"{name}.png"
        run(at(fragment + hide), f"--screenshot={shot}")
        if not name.startswith("trace-"):
            tiles.append((name, shot))

    if tiles:
        size = contact_sheet(tiles, out, width, height)
        run((out / "contact-sheet.html").as_uri(), f"--screenshot={out / 'contact-sheet.png'}", size=size)


    ready = len(states) - len(failed)
    print(f"{ready} of {len(states)} states ready" + (f"; with problems: {', '.join(failed)}" if failed else ""))
    print(f"screenshots: {out}" + (f" (one look: {out / 'contact-sheet.png'})" if tiles else ""))
    return 0 if status == "ready" and not failed and not found else 1


if __name__ == "__main__":
    sys.exit(main())
