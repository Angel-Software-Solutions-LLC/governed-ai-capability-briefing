#!/usr/bin/env python3
"""Fail closed if this deliberately tiny public repository gains extra content."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "presentations" / "governed-ai-discovery"
LANDING = ROOT / "site" / "index.html"

# A public repository needs a smaller boundary than its Pages artifact: every
# committed file is public. Keeping this exact allowlist makes an unintended
# source file a failed check rather than an unreviewed addition.
ALLOWED_PATHS = frozenset(
    {
        ".github/workflows/publish-public-briefing.yml",
        ".gitignore",
        "README.md",
        "presentations/governed-ai-discovery/README.md",
        "presentations/governed-ai-discovery/index.html",
        "scripts/verify_public_deck.py",
        "site/index.html",
    }
)
GENERATED_DIRECTORIES = frozenset({".git", ".qa-deck", "__pycache__"})

# These are broad hygiene tripwires, not a semantic classifier or a substitute
# for a human public-release review. Build sensitive-looking strings from
# fragments so the checker can inspect its own source without self-matching.
PROHIBITED_PATTERNS = {
    "credential-like material": re.compile(
        r"\b(?:g" + r"hp_|github" + r"_pat_|AK" + r"IA[0-9A-Z]{16})\S*",
        re.IGNORECASE,
    ),
    "private key material": re.compile(
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----", re.IGNORECASE
    ),
    "local filesystem path": re.compile(
        r"(?<![A-Za-z0-9])" + r"(?:[A-Z]:" + r"(?:\\|/)" + r"|/" + r"Users/)",
        re.IGNORECASE,
    ),
}


def fail(message: str) -> None:
    print(f"PUBLIC-DECK-CHECK failed: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_text(path: Path) -> str:
    if path.is_symlink():
        fail(f"symlink not allowed: {path.relative_to(ROOT)}")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        fail(f"not UTF-8 text: {path.relative_to(ROOT)} ({exc})")


def public_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        relative_parts = path.relative_to(ROOT).parts
        if GENERATED_DIRECTORIES.intersection(relative_parts):
            continue
        if path.is_symlink():
            fail(f"symlink not allowed: {path.relative_to(ROOT)}")
        if path.is_file():
            files.append(path)
    return files


def check_no_tracked_generated_files() -> None:
    try:
        raw_paths = subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT, text=False
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        fail(f"cannot inspect the repository index: {exc}")

    tracked_generated = []
    for raw_path in raw_paths.split(b"\0"):
        if not raw_path:
            continue
        path = Path(raw_path.decode("utf-8"))
        if GENERATED_DIRECTORIES.intersection(path.parts):
            tracked_generated.append(path.as_posix())
    if tracked_generated:
        fail(f"generated paths must not be tracked: {sorted(tracked_generated)}")


def check_text(path: Path, text: str) -> None:
    for label, pattern in PROHIBITED_PATTERNS.items():
        if pattern.search(text):
            fail(f"{label} tripwire matched in {path.relative_to(ROOT)}")


def main() -> None:
    if not DECK.is_dir():
        fail("allowlisted deck directory is missing")
    if not LANDING.is_file():
        fail("allowlisted landing page is missing")

    check_no_tracked_generated_files()
    files = public_files()
    names = {path.relative_to(ROOT).as_posix() for path in files}
    unexpected = sorted(names - ALLOWED_PATHS)
    missing = sorted(ALLOWED_PATHS - names)
    if unexpected or missing:
        fail(f"repository allowlist mismatch: unexpected={unexpected}; missing={missing}")

    deck_html = DECK / "index.html"
    html = read_text(deck_html)
    if "<main" not in html.lower() or "<section" not in html.lower():
        fail("deck must retain semantic main and section landmarks")
    if re.search(r"<script[^>]+\bsrc\s*=", html, re.IGNORECASE):
        fail("external scripts are not allowed")
    if re.search(r"<(?:iframe|object|embed)\b", html, re.IGNORECASE):
        fail("embedded remote content is not allowed")
    if re.search(r"(?:href|src)=[\"']/(?!/)", html, re.IGNORECASE):
        fail("root-absolute asset paths break project Pages hosting")

    for path in files:
        check_text(path, read_text(path))

    print("PUBLIC-DECK-CHECK passed: repository allowlisted and Pages artifact self-contained")


if __name__ == "__main__":
    main()
