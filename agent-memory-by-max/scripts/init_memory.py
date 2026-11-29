#!/usr/bin/env python3
"""Scaffold layered agent memory (AGENTS.md -> CLAUDE.md -> MEMORY.md) into a repository.

Part of the agent-memory-by-max skill. Standard library only; Python 3.8+.
It never overwrites or deletes a file. Existing AGENTS.md and CLAUDE.md files are wired by
appending a short block; everything else that exists is skipped and reported.

Usage:
  python3 init_memory.py                              # root files only, in the current repository
  python3 init_memory.py apps/api apps/web            # root files plus a MEMORY.md for each package
  python3 init_memory.py --detect                     # list folders that look like packages, change nothing
  python3 init_memory.py apps/api --dry-run           # show what would happen, change nothing
  python3 init_memory.py --wiki                       # also scaffold a knowledge wiki in docs/wiki
  python3 init_memory.py --root /path/to/repo apps/api

Options:
  --root PATH          repository root (default: the Git repository of the current folder)
  --detect             print candidate package folders and exit
  --dry-run            print the plan without writing
  --wiki [DIR]         scaffold the optional knowledge wiki (default folder: docs/wiki)
  --package-agents     also create an AGENTS.md stub in each package
  --no-claude          skip CLAUDE.md files and the .claude/rules file (repositories that do not use Claude Code)
  --no-linter          do not copy check_memory.py into the repository
  --scripts-dir DIR    where to copy the linter (default: scripts)
  --update-linter      replace an existing copy of the linter with this skill's version
  --repo-name NAME     name used in headings (default: the root folder's name)

Exit status: 0 done, 2 wrong usage.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"
SKIP_DIRS = {
    ".git", "node_modules", "target", "build", "dist", "out", ".next", ".venv", "venv", "__pycache__",
    ".gradle", ".idea", ".vscode", ".claude", ".agents", ".gemini", "vendor", "Pods", ".dart_tool",
}
MANIFESTS = (
    "package.json", "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml", "Cargo.toml",
    "go.mod", "pubspec.yaml", "composer.json", "Gemfile",
)
MEMORY_IMPORT_RE = re.compile(r"(?<![\w`])@(?:\./)?MEMORY\.md\b")
AGENTS_IMPORT_RE = re.compile(r"(?<![\w`])@(?:\./)?AGENTS\.md\b")


def write_text(path: Path, text: str) -> None:
    # Path.write_text() only accepts newline= from Python 3.10.
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


class Plan:
    def __init__(self, root: Path, dry_run: bool):
        self.root, self.dry_run = root, dry_run
        self.notes: list[str] = []
        self.created: set[Path] = set()

    def say(self, action: str, path: Path, detail: str = "") -> None:
        rel = path.relative_to(self.root).as_posix()
        print(f"{action:<7}{rel}{'  (' + detail + ')' if detail else ''}")

    def note(self, text: str) -> None:
        self.notes.append(text)

    def write(self, path: Path, text: str) -> None:
        self.created.add(path)
        if self.dry_run:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, text)

    def create(self, path: Path, text: str, report_skip: bool = True) -> bool:
        """Create the file when it does not exist. Returns True when it was (or would be) created."""
        if path.exists() or path.is_symlink():
            if report_skip:
                self.say("skip", path, "exists")
            return False
        self.write(path, text)
        self.say("create", path)
        return True

    def append(self, path: Path, block: str, detail: str) -> None:
        if not self.dry_run:
            current = path.read_text(encoding="utf-8", errors="replace")
            separator = "" if current.endswith("\n\n") else ("\n" if current.endswith("\n") else "\n\n")
            write_text(path, current + separator + block.rstrip("\n") + "\n")
        self.say("wire", path, detail)


def find_root(start: Path) -> Path:
    start = start.resolve()
    for candidate in [start, *start.parents]:
        if (candidate / ".git").exists():
            return candidate
    return start


def render(template: str, values: dict[str, str]) -> str:
    text = (ASSETS / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    # A placeholder that rendered to nothing leaves an empty line pair behind; collapse it.
    return re.sub(r"\n{3,}", "\n\n", text)


def case_variant(folder: Path, name: str) -> str | None:
    """Return a differently-cased sibling such as memory.md, when one exists."""
    try:
        entries = os.listdir(folder)
    except OSError:
        return None
    if name in entries:
        return None
    return next((entry for entry in entries if entry.lower() == name.lower()), None)


def detect_packages(root: Path, max_depth: int = 3) -> list[str]:
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        depth = len(current.relative_to(root).parts)
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        if depth >= max_depth:
            dirnames[:] = []
        if depth == 0:
            continue
        if any(name in filenames for name in MANIFESTS) or any(name.endswith(".csproj") for name in filenames):
            found.append(current.relative_to(root).as_posix())
            dirnames[:] = []  # a package's own subfolders are not separate packages
    return found


def wire_agents(plan: Plan, path: Path, new_text: str, memory_section: str) -> None:
    if plan.create(path, new_text, report_skip=False):
        plan.note(f"{path.relative_to(plan.root).as_posix()} is new: replace its <placeholders> with facts checked in the repository.")
        return
    if "MEMORY.md" in path.read_text(encoding="utf-8", errors="replace"):
        plan.say("skip", path, "already mentions MEMORY.md")
    else:
        plan.append(path, memory_section, "added the Memory section")


def wire_claude(plan: Plan, path: Path, new_text: str, agents_exists: bool) -> None:
    rel = path.relative_to(plan.root).as_posix()
    if path.is_symlink():
        plan.say("skip", path, "symlink")
        plan.note(f"{rel} is a symlink. It was left alone; make sure its target mentions MEMORY.md.")
        return
    if plan.create(path, new_text, report_skip=False):
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    if MEMORY_IMPORT_RE.search(text):
        plan.say("skip", path, "already imports MEMORY.md")
    else:
        plan.append(path, "@MEMORY.md", "added the @MEMORY.md import")
    if agents_exists and not AGENTS_IMPORT_RE.search(text):
        plan.note(
            f"{rel} does not import AGENTS.md. Claude Code reads CLAUDE.md, not AGENTS.md. "
            "Add a line `@AGENTS.md` to it, unless the two files repeat each other."
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold layered agent memory into a repository. Never overwrites a file.",
        epilog="Example: python3 init_memory.py apps/api apps/web packages/ui",
    )
    parser.add_argument("packages", nargs="*", help="package folders, relative to the repository root")
    parser.add_argument("--root")
    parser.add_argument("--detect", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--wiki", nargs="?", const="docs/wiki", metavar="DIR")
    parser.add_argument("--package-agents", action="store_true")
    parser.add_argument("--no-claude", action="store_true")
    parser.add_argument("--no-linter", action="store_true")
    parser.add_argument("--scripts-dir", default="scripts", metavar="DIR")
    parser.add_argument("--update-linter", action="store_true")
    parser.add_argument("--repo-name")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    root = Path(args.root).resolve() if args.root else find_root(Path.cwd())
    if not root.is_dir():
        print(f"init-memory: not a folder: {root}", file=sys.stderr)
        return 2

    if args.detect:
        candidates = detect_packages(root)
        print(f"Folders under {root} that look like packages:")
        for candidate in candidates:
            marker = "  (has MEMORY.md)" if (root / candidate / "MEMORY.md").exists() else ""
            print(f"  {candidate}{marker}")
        if not candidates:
            print("  none found. Pass the package folders yourself, or use the root files only.")
        return 0

    packages: list[Path] = []
    for raw in args.packages:
        package = (root / raw).resolve()
        if package == root or root not in package.parents:
            print(f"init-memory: package must be a folder inside the repository: {raw}", file=sys.stderr)
            return 2
        if not package.is_dir():
            print(f"init-memory: no such package folder: {raw}", file=sys.stderr)
            return 2
        packages.append(package)

    scripts_dir = args.scripts_dir.strip("/\\").replace("\\", "/") or "scripts"
    wiki_dir = args.wiki.strip("/\\").replace("\\", "/") if args.wiki else None
    check_cmd = (
        "the `check` mode of the agent-memory-by-max skill" if args.no_linter
        else f"`python3 {scripts_dir}/check_memory.py`"
    )
    values = {
        "REPO_NAME": args.repo_name or root.name,
        "TODAY": dt.date.today().isoformat(),
        "CHECK_CMD_CODE": check_cmd,
        "WIKI_DIR": wiki_dir or "",
        "WIKI_LINE": (
            f"- Domain wiki: `{wiki_dir}/index.md` — read it on demand for domain and reference knowledge, never for facts about the code"
            if wiki_dir else ""
        ),
    }
    values["MEMORY_SECTION"] = render("snippets/agents-memory-section.md.tmpl", values).rstrip("\n")
    today = values["TODAY"]

    plan = Plan(root, args.dry_run)
    print(f"{'Plan for' if args.dry_run else 'Scaffolding'} {root}\n")

    # Root rules and shim.
    wire_agents(plan, root / "AGENTS.md", render("root/AGENTS.md.tmpl", values), values["MEMORY_SECTION"])
    if not args.no_claude:
        wire_claude(plan, root / "CLAUDE.md", render("root/CLAUDE.md.tmpl", values), agents_exists=True)

    # Root memory index and detail files.
    variant = case_variant(root, "MEMORY.md")
    if variant:
        plan.note(f"Found {variant}. The framework expects the name MEMORY.md: rename it with `git mv {variant} MEMORY.md`.")
    new_index = False
    if not variant:
        new_index = plan.create(root / "MEMORY.md", render("root/MEMORY.md.tmpl", values))
    existing_index = ""
    if not new_index:
        current = root / (variant or "MEMORY.md")
        existing_index = current.read_text(encoding="utf-8", errors="replace") if current.is_file() else ""
        if "## Agent protocol" not in existing_index:  # not written by this framework yet
            plan.note(
                "The existing root memory file was not changed. Move its entries into the format shown in "
                f"{(ASSETS / 'root/MEMORY.md.tmpl').as_posix()}, then run the linter."
            )
    memory = root / ".memory"
    plan.create(memory / "decisions" / "_TEMPLATE.md", render("memory/decisions/_TEMPLATE.md.tmpl", {}))
    plan.create(memory / "topics" / "_TEMPLATE.md", render("memory/topics/_TEMPLATE.md.tmpl", {}))
    plan.create(memory / "log.md", render("memory/log.md.tmpl", values))
    if new_index:  # the new index links to this decision, so it is never an orphan
        plan.create(
            memory / "decisions" / f"{today}-adopt-layered-agent-memory.md",
            render("memory/decisions/adopt-layered-agent-memory.md.tmpl", values),
        )

    # Claude Code path-scoped rule, linter, .gitignore.
    if not args.no_claude:
        plan.create(root / ".claude" / "rules" / "memory-files.md", render("rules/memory-files.md.tmpl", values))
    if not args.no_linter:
        source = (SKILL_DIR / "scripts" / "check_memory.py").read_text(encoding="utf-8")
        target = root / scripts_dir / "check_memory.py"
        if not plan.create(target, source):
            if target.read_text(encoding="utf-8", errors="replace") != source:
                if args.update_linter:
                    plan.write(target, source)
                    plan.say("update", target)
                else:
                    plan.note(f"{scripts_dir}/check_memory.py differs from this skill's version. Add --update-linter to replace it.")
    if not args.no_claude:
        gitignore = root / ".gitignore"
        snippet = (ASSETS / "snippets" / "gitignore.snippet").read_text(encoding="utf-8")
        if not gitignore.exists():
            plan.create(gitignore, snippet)
        elif "CLAUDE.local.md" in gitignore.read_text(encoding="utf-8", errors="replace"):
            plan.say("skip", gitignore, "already ignores local agent files")
        else:
            plan.append(gitignore, snippet, "ignored local agent files")

    # Packages.
    for package in packages:
        name = package.name
        package_values = dict(values, PACKAGE_NAME=name)
        variant = case_variant(package, "MEMORY.md")
        if variant:
            plan.note(f"Found {package.relative_to(root).as_posix()}/{variant}: rename it to MEMORY.md with `git mv`.")
        else:
            plan.create(package / "MEMORY.md", render("package/MEMORY.md.tmpl", package_values))
        agents = package / "AGENTS.md"
        if args.package_agents and plan.create(agents, render("package/AGENTS.md.tmpl", package_values)):
            plan.note(f"{agents.relative_to(root).as_posix()} is new: fill its <placeholders> or delete it when nothing differs from the root.")
        if not args.no_claude:
            has_agents = agents.exists() or agents in plan.created
            shim = ("@AGENTS.md\n" if has_agents else "") + "@MEMORY.md\n"
            wire_claude(plan, package / "CLAUDE.md", shim, agents_exists=has_agents)

    # Optional knowledge wiki.
    if wiki_dir:
        wiki = root / wiki_dir
        plan.create(wiki / "AGENTS.md", render("wiki/AGENTS.md.tmpl", values))
        if not args.no_claude:
            plan.create(wiki / "CLAUDE.md", "@AGENTS.md\n")
        plan.create(wiki / "index.md", render("wiki/index.md.tmpl", values))
        plan.create(wiki / "log.md", render("wiki/log.md.tmpl", values))
        plan.create(wiki / "raw" / "README.md", render("wiki/raw/README.md.tmpl", values))
        if not new_index and f"{wiki_dir}/index.md" not in existing_index:
            plan.note(f"Add a line to the root MEMORY.md under External references that points to `{wiki_dir}/index.md`.")

    print()
    if plan.notes:
        print("Needs attention:")
        for number, note in enumerate(plan.notes, 1):
            print(f"  {number}. {note}")
        print()
    if args.dry_run:
        print("Dry run: nothing was written.")
    else:
        lint = "the skill's check mode" if args.no_linter else f"python3 {scripts_dir}/check_memory.py"
        print(f"Done. Next: fill in what is listed above, run {lint}, and review the changes with `git diff` and `git status`.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
