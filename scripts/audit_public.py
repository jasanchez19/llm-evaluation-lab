#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Iterable, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".git", ".venv", ".pytest_cache", ".ruff_cache", "__pycache__"}
SKIP_FILES = {Path("scripts/audit_public.py")}
TEXT_SUFFIXES = {
    "",
    ".html",
    ".json",
    ".md",
    ".py",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}

RULES = {
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "openai-key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "github-token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "aws-access-key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "absolute-user-path": re.compile(r"/(?:Users|home)/[^/\s]+/"),
    "private-ipv4": re.compile(
        r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"
    ),
    "out-of-scope-esports": re.compile(r"\besports?\b", re.IGNORECASE),
    "out-of-scope-robotics": re.compile(r"\brobotics?\b|UNCC_ME_PRINT", re.IGNORECASE),
    "private-project-name": re.compile(
        r"Outlier AI|Waldorf Women(?:'|’)s Care|CaribCall|Jhūma|PokeFindHQ|Pok[eé]mon",
        re.IGNORECASE,
    ),
}


def text_files() -> Iterable[Path]:
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.parts):
            continue
        if path.relative_to(ROOT) in SKIP_FILES:
            continue
        if path.suffix.lower() in TEXT_SUFFIXES:
            yield path


def scan() -> List[Tuple[Path, int, str]]:
    findings = []
    for path in text_files():
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for line_number, line in enumerate(lines, start=1):
            for rule_name, pattern in RULES.items():
                if pattern.search(line):
                    findings.append((path.relative_to(ROOT), line_number, rule_name))
    return findings


def main() -> int:
    findings = scan()
    if findings:
        print("Public audit failed. Matching content is not printed to avoid leaking a secret.")
        for path, line_number, rule_name in findings:
            print(f"{path}:{line_number}: {rule_name}")
        return 1
    print(f"Public audit passed across {sum(1 for _ in text_files())} text files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
