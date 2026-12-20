#!/usr/bin/env python3
"""Scan staged changes or tracked files for secrets, local paths, and forbidden files."""
from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys

ALLOW_MARKER = "check-leaks: allow"
SELF_PATH = "scripts/check_leaks.py"

FORBIDDEN_FILENAMES = (
    re.compile(r"(^|/)\.DS_Store$"),
    re.compile(r"(^|/)\._[^/]+$"),
    re.compile(r"(^|/)Thumbs\.db$"),
    re.compile(r"(^|/)\.env(\.[^/]+)?$"),
    re.compile(r"\.(pem|key|p12|pfx|jks|keystore|kdbx)$", re.I),
    re.compile(r"(^|/)id_(rsa|ed25519|ecdsa|dsa)$"),
    re.compile(r"(^|/)\.(npmrc|pypirc|netrc)$"),
    re.compile(r"(^|/)[^/]*credentials[^/]*\.json$", re.I),
    re.compile(r"(^|/)[^/]*service-account[^/]*\.json$", re.I),
    re.compile(r"(^|/)[^/]+\.check/"),
    re.compile(r"(^|/)contact-sheet\.(html|png)$"),
    re.compile(r"(^|/)(scratch|tmp)/"),
)

ALLOWED_FILENAMES = (
    re.compile(r"(^|/)\.env\.(example|template|sample)$"),
)

CONTENT_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private key block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("AWS access key ID", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub classic token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("OpenAI API key", re.compile(r"\bsk-proj-[A-Za-z0-9_-]{20,}\b")),
    ("Stripe live key", re.compile(r"\b[rs]k_live_[0-9a-zA-Z]{16,}\b")),
    ("URL with embedded credentials", re.compile(r"https?://[^/\s:@\"'<>]+:[^/\s@\"'<>]+@")),
    ("macOS/Linux home path", re.compile(r"(?<![A-Za-z0-9_])/(Users|home)/[A-Za-z0-9._-]+/")),
    ("Windows user path", re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\")),
)


def find_repo_root() -> pathlib.Path:
    probe = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
    )
    if probe.returncode == 0 and probe.stdout.strip():
        return pathlib.Path(probe.stdout.strip())
    return pathlib.Path(__file__).resolve().parent.parent


def git_lines(root: pathlib.Path, *args: str) -> list[str]:
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True)
    return [line for line in proc.stdout.splitlines() if line]


def is_forbidden_path(rel_path: str) -> bool:
    if any(p.search(rel_path) for p in ALLOWED_FILENAMES):
        return False
    return any(p.search(rel_path) for p in FORBIDDEN_FILENAMES)


def scan_text(rel_path: str, text: str) -> list[str]:
    findings: list[str] = []
    if rel_path == SELF_PATH:
        return findings
    for lineno, line in enumerate(text.splitlines(), start=1):
        if ALLOW_MARKER in line:
            continue
        for label, pattern in CONTENT_RULES:
            if pattern.search(line):
                findings.append(f"{rel_path}:{lineno}: matched {label}")
    return findings


def staged_diff_added_lines(root: pathlib.Path, rel_path: str) -> list[tuple[int, str]]:
    proc = subprocess.run(
        ["git", "-C", str(root), "diff", "--cached", "-U0", "--", rel_path],
        capture_output=True,
        text=True,
        errors="replace",
        check=True,
    )
    results: list[tuple[int, str]] = []
    lineno = 0
    for raw in proc.stdout.splitlines():
        if raw.startswith("@@"):
            match = re.search(r"\+(\d+)", raw)
            lineno = int(match.group(1)) - 1 if match else 0
        elif raw.startswith("+") and not raw.startswith("+++"):
            lineno += 1
            results.append((lineno, raw[1:]))
    return results


def check_staged(root: pathlib.Path) -> list[str]:
    findings: list[str] = []
    staged = git_lines(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR")
    for rel_path in staged:
        if is_forbidden_path(rel_path):
            findings.append(f"{rel_path}: forbidden file type or path")
            continue
        if rel_path == SELF_PATH:
            continue
        for lineno, line in staged_diff_added_lines(root, rel_path):
            if ALLOW_MARKER in line:
                continue
            for label, pattern in CONTENT_RULES:
                if pattern.search(line):
                    findings.append(f"{rel_path}:{lineno}: matched {label}")
    return findings


def check_all(root: pathlib.Path) -> list[str]:
    findings: list[str] = []
    for rel_path in git_lines(root, "ls-files"):
        if is_forbidden_path(rel_path):
            findings.append(f"{rel_path}: forbidden file type or path")
            continue
        target = root / rel_path
        if not target.is_file():
            continue
        raw = target.read_bytes()
        if b"\x00" in raw:
            continue
        findings.extend(scan_text(rel_path, raw.decode("utf-8", errors="replace")))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true", help="Scan staged files and added diff lines")
    mode.add_argument("--all", action="store_true", help="Scan all git-tracked files")
    args = parser.parse_args()

    root = find_repo_root()
    findings = check_staged(root) if args.staged else check_all(root)
    if findings:
        print("Leak check failed:", file=sys.stderr)
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print("Leak check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
