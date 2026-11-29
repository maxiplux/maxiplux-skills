#!/usr/bin/env python3
"""Lint agent memory files (MEMORY.md and .memory/) in a repository.

Part of the agent-memory-by-max skill. Standard library only; Python 3.8+.

Usage:
  python3 check_memory.py                    # lint the repository that contains the current folder
  python3 check_memory.py --root PATH        # lint another repository
  python3 check_memory.py --wiki docs/wiki   # also check that every wiki page is in its index
  python3 check_memory.py --strict           # warnings also fail
  python3 check_memory.py --quiet            # print errors only

Errors (exit status 1)
  E1  over budget: root MEMORY.md 150 lines, package MEMORY.md 80, .memory/topics/*.md 100
  E2  bad format: an index entry must be  - [YYYY-MM-DD][human|agent|incident][scope] fact
      (the scope tag is required in the root index); a log header must be
      ## [YYYY-MM-DD] handoff|incident|curate|note | scope | title
  E3  possible secret: token, private key, or credentials inside a URL

Warnings (exit status 0, or 1 with --strict)
  W1  dangling link: a path after "→" or "->", or a relative Markdown link, that does not exist
  W2  placeholder left: YYYY-MM-DD, {{NAME}} or <text> outside _TEMPLATE.md files
  W3  log needs curation: entries older than 90 days, or .memory/log.md over 300 lines
  W4  index near its budget (80% or more)
  W5  orphan: a .memory/ detail file that no other memory file mentions
  W6  wiki: a page that is missing from the wiki's index.md (only with --wiki)

Exit status: 0 passed, 1 failed, 2 wrong usage.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "target", "build", "dist", "out", ".next", ".nuxt",
    ".venv", "venv", "__pycache__", ".gradle", ".idea", ".vscode", ".claude", ".agents", ".gemini",
    "_site", "_public-site", "vendor", "Pods", ".dart_tool",
}
BUDGET_ROOT, BUDGET_PKG, BUDGET_TOPIC, BUDGET_LOG = 150, 80, 100, 300
LOG_MAX_AGE_DAYS = 90

# A bullet that is trying to be an entry: starts with a date, the date placeholder, or two tags.
ENTRY_START_RE = re.compile(r"^- (?:~~)?\[(?:\d{4}-\d{2}-\d{2}\]|YYYY-MM-DD\]|[^\]]*\]\[)")
ENTRY_RE = re.compile(r"^- (?:~~)?\[(\d{4}-\d{2}-\d{2})\]\[(human|agent|incident)\](\[[^\]]+\])?\s+\S")
LOG_HEAD_RE = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\] (handoff|incident|curate|note) \| [^|]+ \| \S")
SECRET_RES = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"://[^/\s:@`]+:[^/\s@`]+@"),
    re.compile(r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{8,}"),
]
ARROW_LINK_RE = re.compile(r"(?:→|->)\s*`([^`]+)`")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE_SPAN_RE = re.compile(r"`[^`]*`")
PLACEHOLDER_RE = re.compile(r"YYYY-MM-DD|\{\{[A-Z_]+\}\}|(?<![\w>])<[A-Za-z][A-Za-z0-9 |/_.,:-]{2,}>")
EXTERNAL_RE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.I)


def find_root(start: Path) -> Path:
    start = start.resolve()
    for candidate in [start, *start.parents]:
        if (candidate / ".git").exists():
            return candidate
    return start


def walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            yield Path(dirpath) / name


def kind_of(rel: Path, root_index: Path, path: Path) -> str | None:
    """index-root | index-pkg | log | topic | decision | detail, or None when not a memory file."""
    if path.name == "MEMORY.md" and ".memory" not in rel.parts:
        return "index-root" if path == root_index else "index-pkg"
    if ".memory" not in rel.parts or path.suffix != ".md":
        return None
    inner = rel.parts[rel.parts.index(".memory") + 1:]
    if inner == ("log.md",):
        return "log"
    if "topics" in inner[:-1]:
        return "topic"
    if "decisions" in inner[:-1]:
        return "decision"
    return "detail"


def parse_date(value: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def link_exists(target: str, base: Path, root: Path) -> bool:
    target = target.split("#")[0].split("?")[0].strip()
    if not target:
        return True
    return (base / target).exists() or (root / target.lstrip("/")).exists()


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint agent memory files (MEMORY.md and .memory/).")
    parser.add_argument("--root", help="repository root (default: the Git repository of the current folder)")
    parser.add_argument("--wiki", metavar="DIR", help="wiki folder to check against its index.md, for example docs/wiki")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--quiet", action="store_true", help="print errors only")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    root = Path(args.root).resolve() if args.root else find_root(Path.cwd())
    if not root.is_dir():
        print(f"check-memory: not a folder: {root}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    today = dt.date.today()
    root_index = root / "MEMORY.md"
    memory_files: dict[Path, tuple[str, str]] = {}  # path -> (kind, text)

    for path in walk(root):
        rel = path.relative_to(root)
        kind = kind_of(rel, root_index, path)
        if kind:
            memory_files[path] = (kind, path.read_text(encoding="utf-8", errors="replace"))

    if not memory_files:
        print(f"check-memory: no MEMORY.md or .memory/ files under {root}")
        print("Run the agent-memory-by-max skill's init mode first.")
        return 0

    for path, (kind, text) in memory_files.items():
        rel = path.relative_to(root).as_posix()
        is_template = path.name == "_TEMPLATE.md"
        lines = text.splitlines()
        count = len(lines)

        budget = {"index-root": BUDGET_ROOT, "index-pkg": BUDGET_PKG, "topic": BUDGET_TOPIC}.get(kind)
        if budget and not is_template:
            if count > budget:
                errors.append(f"E1 {rel}: {count} lines, budget {budget}. Move detail to .memory/ or curate.")
            elif count >= 0.8 * budget:
                warnings.append(f"W4 {rel}: {count} of {budget} lines. Curate soon.")
        if kind == "log" and count > BUDGET_LOG:
            warnings.append(f"W3 {rel}: {count} lines, over {BUDGET_LOG}. Promote durable facts and remove old entries.")

        in_comment = in_fence = False
        stale = []
        for number, line in enumerate(lines, 1):
            if any(pattern.search(line) for pattern in SECRET_RES):
                errors.append(f"E3 {rel}:{number}: possible secret. Remove it and rotate the credential.")
            # Comments and code fences hold examples, not entries.
            if in_comment:
                in_comment = "-->" not in line
                continue
            if "<!--" in line:
                in_comment = "-->" not in line.split("<!--", 1)[1]
                continue
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or is_template:
                continue

            if kind.startswith("index") and ENTRY_START_RE.match(line) and "YYYY-MM-DD" not in line:
                match = ENTRY_RE.match(line)
                if not match or not parse_date(match.group(1)):
                    errors.append(f"E2 {rel}:{number}: bad entry format: {line[:80]}")
                elif kind == "index-root" and not match.group(3):
                    errors.append(f"E2 {rel}:{number}: root entry needs a [scope] tag: {line[:80]}")
            if kind == "log" and line.startswith("## "):
                match = LOG_HEAD_RE.match(line)
                date = parse_date(match.group(1)) if match else None
                if not date:
                    errors.append(f"E2 {rel}:{number}: bad log header: {line[:80]}")
                elif (today - date).days > LOG_MAX_AGE_DAYS:
                    stale.append(date)

            targets = ARROW_LINK_RE.findall(line) + [t for t in MD_LINK_RE.findall(line) if not EXTERNAL_RE.match(t)]
            for target in targets:
                if EXTERNAL_RE.match(target) or PLACEHOLDER_RE.search(target) or " " in target.strip():
                    continue  # a URL, a command, or a placeholder; not a path
                if "/" not in target and "." not in target:
                    continue  # a commit hash, a PR number or a bare word; not a path
                if not link_exists(target, path.parent, root):
                    warnings.append(f"W1 {rel}:{number}: link target not found: {target}")

            if PLACEHOLDER_RE.search(CODE_SPAN_RE.sub("", line)):
                warnings.append(f"W2 {rel}:{number}: placeholder left: {line.strip()[:70]}")

        if stale:
            warnings.append(
                f"W3 {rel}: {len(stale)} log {'entry' if len(stale) == 1 else 'entries'} older than {LOG_MAX_AGE_DAYS} days "
                f"(oldest {min(stale).isoformat()}). Promote durable facts, then remove them."
            )

    # W5 orphans: a detail file nobody mentions.
    for path, (kind, _) in memory_files.items():
        if kind in ("index-root", "index-pkg", "log") or path.name == "_TEMPLATE.md":
            continue
        mentioned = any(
            path.name in text or path.stem in text
            for other, (_, text) in memory_files.items() if other != path
        )
        if not mentioned:
            warnings.append(
                f"W5 {path.relative_to(root).as_posix()}: orphan. Link it from a MEMORY.md entry or delete it."
            )

    # W6 wiki pages missing from the wiki index.
    if args.wiki:
        wiki = (root / args.wiki).resolve()
        index = wiki / "index.md"
        if not index.is_file():
            warnings.append(f"W6 {args.wiki}: no index.md found.")
        else:
            index_text = index.read_text(encoding="utf-8", errors="replace")
            for page in walk(wiki):
                inner = page.relative_to(wiki)
                if page.suffix != ".md" or inner.parts[0] == "raw":
                    continue
                if page.name in ("index.md", "log.md", "AGENTS.md", "CLAUDE.md", "README.md"):
                    continue
                if inner.as_posix() not in index_text and page.name not in index_text:
                    warnings.append(f"W6 {page.relative_to(root).as_posix()}: not listed in the wiki index.md.")

    for message in errors:
        print("ERROR ", message)
    if not args.quiet:
        for message in warnings:
            print("WARN  ", message)
    failed = bool(errors) or (args.strict and bool(warnings))
    print(
        f"\ncheck-memory: {len(memory_files)} files, {len(errors)} error(s), {len(warnings)} warning(s)"
        f" - {'FAILED' if failed else 'passed'}"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
