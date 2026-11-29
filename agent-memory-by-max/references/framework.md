# The memory framework

## Contents

- [Three layers, three jobs](#three-layers-three-jobs)
- [Layout in a monorepo](#layout-in-a-monorepo)
- [Wiring](#wiring)
- [Entry format](#entry-format)
- [What earns a line](#what-earns-a-line)
- [Budgets](#budgets)
- [How tools load these files](#how-tools-load-these-files)
- [Sources](#sources)

## Three layers, three jobs

| File | Written by | Tone | Holds | Loaded |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | People | Prescriptive | Commands, conventions, boundaries, for every tool | Every session; the nearest file applies |
| `CLAUDE.md` | People | A thin shim | `@AGENTS.md` and `@MEMORY.md` | Every Claude Code session |
| `MEMORY.md` | Agents; people review it in pull requests | Descriptive | Decisions and their reasons, gotchas, contracts, open questions | The index always; `.memory/` files on demand |

`AGENTS.md` says "do X". `MEMORY.md` says "we learned Y". When a learning hardens into a rule that
everyone must follow, move it to `AGENTS.md` and delete it from memory.

This is not a tool's private memory. Claude Code's auto memory, for example, lives on one machine
under `~/.claude/projects/` and is not committed. Use private memory for personal preferences and
this framework for project knowledge.

## Layout in a monorepo

```text
repo/
├── AGENTS.md                  rules for the whole repository
├── CLAUDE.md                  @AGENTS.md + @MEMORY.md
├── MEMORY.md                  root index, repo-wide learnings only
├── .memory/
│   ├── decisions/             one file per decision
│   ├── topics/                deeper notes behind an index line
│   └── log.md                 append-only handoffs and incidents
├── .claude/rules/memory-files.md   loads only when an agent edits memory files
├── scripts/check_memory.py    the linter, for people, hooks and CI
└── apps/api/
    ├── AGENTS.md              optional: only rules that differ from the root
    ├── CLAUDE.md              @AGENTS.md (when present) + @MEMORY.md
    └── MEMORY.md              learnings about this package only
```

Keep two levels: the root and one per top-level package. When a third level seems needed, move the
knowledge up instead.

## Wiring

- **Claude Code reads `CLAUDE.md`, not `AGENTS.md`.** Every `CLAUDE.md` therefore imports
  `@AGENTS.md`. An import path is relative to the file that contains it, so a package's
  `CLAUDE.md` imports that package's own files.
- **Other tools do not expand `@` imports.** The root `AGENTS.md` has a "Memory" section that tells
  them, in plain words, to read `MEMORY.md` at the root and in each package they touch. The paths
  there are in backticks on purpose: Claude Code does not treat a backticked path as an import, so
  it does not load the file twice.
- **Package files load late.** Claude Code loads the root files at launch and a package's
  `CLAUDE.md`, with its imports, when it first reads a file in that folder. A package's memory
  costs no context until the agent works there.
- **Imports do not save context.** Everything the root `CLAUDE.md` imports loads at launch. That
  is why the root index has a hard budget and the detail lives in `.memory/`, which is read only
  when an index line points to it.
- A `CLAUDE.md` that is a symlink to `AGENTS.md` is left alone. The "Memory" section in
  `AGENTS.md` then covers Claude Code too.

## Entry format

```text
- [YYYY-MM-DD][source][scope] fact → evidence
```

| Part | Values |
| --- | --- |
| `source` | `human` (a person said it) · `agent` (an agent observed and verified it) · `incident` (learned from a failure) |
| `scope` | `repo` · `pkg:<name>` · `cross:<a>↔<b>`. Required in the root index, optional in a package index |
| `evidence` | A path, PR, commit, command or `.memory/` file that proves the fact |

One line per entry. A superseded decision is struck through and linked to its replacement:
`- ~~[2026-01-10][human][repo] Old decision~~ superseded by 2026-03-02-new-decision`.

## What earns a line

Add an entry only when **all four** are true:

1. A future session would otherwise rediscover it the hard way: a failure, a wasted hour, a
   reverted pull request.
2. It **cannot be derived** from the code, the Git log, the manifests or the README.
3. It is **not already** in `AGENTS.md`.
4. It is **verifiable**: it points to a file, a PR, a command or an incident.

| Entry | Verdict |
| --- | --- |
| "`api` and `billing` share a schema; Flyway V12 collided, so migrations are numbered per service → incident note" | Good: non-obvious, and it cost something |
| "The project uses Spring Boot" | No: the build file says so |
| "Be careful with migrations" | No: vague, nothing to verify |
| "Fixed the login bug today" | No: session chatter; the Git log has it |
| "Always run the formatter before committing" | No: a rule; it belongs in `AGENTS.md` |

Never store secrets, tokens, URLs with credentials or customer data. Memory files are committed.

## Budgets

| File | Budget | Why |
| --- | --- | --- |
| Root `MEMORY.md` | 150 lines | It loads in every session. Long instruction files are followed less reliably |
| Package `MEMORY.md` | 80 lines | It loads whenever the agent works in the package |
| `.memory/topics/*.md` | 100 lines | Split a longer note |
| `.memory/log.md` | 300 lines, entries under 90 days | It is a journal, not an archive |

The linter fails over budget and warns at 80%. When a file is near its budget, curate: merge
entries, move detail into `.memory/`, promote rules. Do not shave single lines.

Memory is context, not enforcement. Something that must never happen belongs in a hook, a
permission rule or CI, not in a Markdown file. The three checks, from weakest to strongest: the
path-scoped rule (loads when memory files are edited), the linter (fails a commit or a build), and
code review (a person rejects an entry without evidence).

## How tools load these files

| Tool | Reads | Notes |
| --- | --- | --- |
| Claude Code | `CLAUDE.md` up the folder tree at launch; nested ones on demand; `@` imports up to five levels deep | Strips block-level HTML comments, so the comments in the templates cost no context. `/memory` lists the loaded files. After `/compact` the root `CLAUDE.md` is read again from disk; a package's files come back when the agent next reads that package |
| Codex, Antigravity, Cursor, Copilot and others | `AGENTS.md`; the nearest one to the edited file applies | No `@` imports: the "Memory" section tells them to read `MEMORY.md` |
| Claude Code subagents | `CLAUDE.md`, and so this memory | They do not share the main session's auto memory |

In a large monorepo, another team's `CLAUDE.md` files can be skipped in Claude Code with the
`claudeMdExcludes` setting in `.claude/settings.local.json`.

## Sources

- [How Claude remembers your project](https://code.claude.com/docs/en/memory) — `CLAUDE.md` loading, imports, rules, auto memory
- [AGENTS.md](https://agents.md/) — the cross-tool format and the nearest-file convention
- [LLM Wiki](https://gist.github.com/maxiplux/d13f509f4a26c0edf73b00d2c8805f59) — the pattern behind the optional wiki layer; see [wiki.md](wiki.md)
