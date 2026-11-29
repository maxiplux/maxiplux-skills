---
name: agent-memory-by-max
description: "Run with /agent-memory-by-max <mode>. Sets up and maintains committed, team-shared memory for coding agents in a repository or monorepo: a MEMORY.md index at the root and in each package, detail files in .memory/, wired into AGENTS.md and CLAUDE.md, with a linter. Use it to set up agent memory or a MEMORY.md template, add memory to a package, lint memory files, record a learning or decision, write a handoff, or curate and prune memory. Modes: init, add-package, check, remember, handoff, curate, help. Not for Claude's own account memory, and not for chat memory inside an application."
argument-hint: "[init|add-package|check|remember|handoff|curate|help] [arguments]"
metadata:
  author: max
  version: "1.0.0"
---

# Agent memory

Author: max

Coding agents start every session with an empty context. This skill gives a repository a memory
that is committed, reviewed in pull requests, and readable by every agent and teammate.

| Layer | File | Written by | Holds |
| --- | --- | --- | --- |
| Rules | `AGENTS.md` | People | Commands, conventions, boundaries. "Always / never." |
| Shim | `CLAUDE.md` | People | `@AGENTS.md` and `@MEMORY.md`, so Claude Code loads both |
| Learnings | `MEMORY.md` | Agents, reviewed by people | One-line index: decisions, gotchas, contracts, open questions |
| Detail | `.memory/` | Agents | Decision records, topic notes, an append-only log |

In a monorepo each package has its own `MEMORY.md`. The nearest file applies. Read
[references/framework.md](references/framework.md) before the first `init`, `remember` or `curate`
of a session: it holds the rules for what may be stored and how the files are wired.

## Command

```text
/agent-memory-by-max <mode> [arguments]
```

| Mode | Also accepted | What it does | Changes files? |
| --- | --- | --- | --- |
| `init` | `setup`, `install` | Scaffolds the memory files and wires `AGENTS.md` and `CLAUDE.md` | Creates files; appends to existing rule files |
| `add-package` | `add` | Adds a `MEMORY.md` to one or more package folders | Creates files |
| `check` | `lint` | Lints every memory file and explains the findings | Only when you ask it to fix them |
| `remember` | `record`, `note` | Records one learning or decision as an entry | One entry |
| `handoff` | | Appends the current state and next step to `.memory/log.md` | One log entry |
| `curate` | `prune`, `clean` | Verifies entries against the code, removes stale ones, promotes rules | Yes; shows the diff, does not commit |
| `help` | *(no mode)* | Shows the usage text | Never |

When the first word is not a mode, show the help text and stop. Do not guess a mode.

### Help text

```text
agent-memory-by-max · by max
Usage: /agent-memory-by-max <mode> [arguments]

  init [packages...] [wiki]   Set up memory in this repository
  add-package <path>...       Add a MEMORY.md to more packages
  check                       Lint the memory files
  remember <fact>             Record a learning or decision
  handoff [note]              Log where the work stopped
  curate                      Clean up: verify, prune, promote
  help                        Show this text

Examples
  /agent-memory-by-max init
  /agent-memory-by-max init apps/api apps/web packages/ui
  /agent-memory-by-max remember api and billing share a schema, so migrations are numbered per service
  /agent-memory-by-max curate
```

## Scripts

Both scripts are in the `scripts/` folder next to this file. They use only the Python standard
library. Call them by absolute path, built from the folder you are reading this file in:

```bash
python3 <skill-dir>/scripts/init_memory.py --help
python3 <skill-dir>/scripts/check_memory.py --help
```

Use `python` when `python3` is not found, as on most Windows machines. `init` copies
`check_memory.py` into the repository (`scripts/check_memory.py`), so teammates, hooks and CI can
lint without this skill. Prefer that copy when it exists.

## Init mode

1. **Find the packages.** When the user named none, run `init_memory.py --detect` and show the
   list. Ask which folders get their own memory, as one numbered question. A repository with a
   single application needs none.
2. **Show the plan.** Run `init_memory.py <packages> --dry-run`. Add `--wiki` only when the user
   asked for the knowledge wiki, and `--no-claude` only when the project does not use Claude Code.
3. **Ask once when the plan has `wire` lines.** Those append a short block to an existing
   `AGENTS.md`, `CLAUDE.md` or `.gitignore`. A plan with only `create` and `skip` lines needs no
   approval: the script never overwrites or deletes.
4. **Run it** without `--dry-run`.
5. **Resolve every line under "Needs attention".**
   - A new `AGENTS.md`: replace each `<placeholder>` with a fact you checked in the manifests, the
     CI configuration or the README. Delete the lines you cannot check. Never invent a command.
   - `CLAUDE.md` does not import `AGENTS.md`: compare the two. Add `@AGENTS.md` unless they repeat
     each other; when they do, tell the user and let them choose which to keep.
   - An existing memory file (`memory.md`, or a `MEMORY.md` in another format): show how each
     entry would be rewritten, and which entries would be dropped as derivable from the code. Wait
     for approval, then migrate. Entries a person wrote get the `human` source.
6. **Do not invent entries.** Leave a section empty when nothing is known. Add an entry only for a
   fact the user states, or a non-obvious fact you verified in the repository.
7. **Check.** Run the linter. Report what was created, what was wired, and what still needs the
   user.

`add-package` is the same script with only the package folders: the root files are skipped.

## Check mode

Run `check_memory.py` from the repository. Group the output by file and say what each finding
means. Errors: `E1` over budget, `E2` bad entry or log header, `E3` possible secret. Warnings:
`W1` dangling link, `W2` placeholder left, `W3` log needs curation, `W4` near budget, `W5` orphan
detail file, `W6` wiki page missing from its index (`--wiki DIR`).

Fix findings only when asked. For `E3`, removing the line is not enough: tell the user to rotate
the credential, because the value is already in the working tree and maybe in Git history.

## Remember mode

1. Apply the four tests in [references/framework.md](references/framework.md#what-earns-a-line).
   When the fact fails one, say which and do not write it, unless the user still wants it stored.
2. Choose the file: the package's `MEMORY.md` when the fact is about one package, the root
   `MEMORY.md` otherwise. Choose the section that fits.
3. Find the evidence: a path, a PR, a commit or a command. Use the `human` source for what the
   user tells you, `agent` for what you verified yourself, `incident` for a failure.
4. Edit an existing line when one covers the same subject. Otherwise add one line. When it needs
   more than a line, create a file from `.memory/decisions/_TEMPLATE.md` or
   `.memory/topics/_TEMPLATE.md` and link it from the entry.
5. Run the linter.

## Handoff mode

Append one entry to `.memory/log.md`, newest last:

```markdown
## [YYYY-MM-DD] handoff | pkg:api | Short title
- State: what is done, and what is half done
- Next: the next concrete step
- Risk: anything the next session must not miss
```

Promote a durable fact to a `MEMORY.md` entry in the same change. The log is not loaded at session
start; the index is.

## Curate mode

Follow [references/curate.md](references/curate.md). It verifies each entry against the code,
removes what is stale or derivable, promotes rules to `AGENTS.md`, trims the log, and reports
what needs a person. It leaves the result in the working tree for review.

## Rules that hold in every mode

- **Never overwrite or delete the user's files without approval.** The scripts only create and
  append. Rewriting an existing memory file, or deleting a `[human]` entry, needs a clear yes.
- **Never commit or push** unless the user asks.
- **The code wins.** When memory and code disagree, the entry is wrong.
- **No secrets, and nothing invented.** An entry without evidence is a guess.
- **Stay in scope.** This skill manages the committed memory files. It does not edit a tool's
  private memory, and it does not summarize the codebase into memory.
- **Sign reports.** End a check, curate or init report with `— agent-memory-by-max · by max`.

## Files in this skill

| File | Use it when |
| --- | --- |
| [references/framework.md](references/framework.md) | Before `init`, `remember` or `curate`: layers, wiring, what earns a line, budgets, tool behavior |
| [references/curate.md](references/curate.md) | Running `curate` |
| [references/wiki.md](references/wiki.md) | The user wants the optional knowledge wiki (`init wiki`), or asks how memory differs from an LLM wiki |
| [scripts/init_memory.py](scripts/init_memory.py) | `init` and `add-package`. Flags: `--detect`, `--dry-run`, `--wiki [DIR]`, `--package-agents`, `--no-claude`, `--no-linter`, `--scripts-dir`, `--update-linter` |
| [scripts/check_memory.py](scripts/check_memory.py) | `check`. Flags: `--root`, `--wiki DIR`, `--strict`, `--quiet` |
| `assets/` | Templates the scripts render. Read `assets/root/MEMORY.md.tmpl` to see the target format |
