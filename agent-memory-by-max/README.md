# Agent memory

Author: max

A skill that gives a repository a **memory for coding agents**: committed to Git, reviewed in pull
requests, and readable by every agent and teammate. It is built for monorepos and works next to the
`AGENTS.md` and `CLAUDE.md` files you already have. It works in **Claude Code**, **Codex** and
**Google Antigravity**.

| File | Written by | Holds |
| --- | --- | --- |
| `AGENTS.md` | People | Rules: commands, conventions, boundaries |
| `CLAUDE.md` | People | Two import lines, so Claude Code loads the rules and the memory |
| `MEMORY.md` | Agents; people review it | Learnings, one line each: decisions, gotchas, contracts, open questions |
| `.memory/` | Agents | Decision records, topic notes and a log |

**On this page:** [Quick start](#quick-start) · [Install](#install) · [Commands](#commands) ·
[What init does](#what-init-does) · [Cookbook](#cookbook-ready-to-copy-commands) ·
[Day to day](#day-to-day) · [The linter](#the-linter) · [Optional wiki](#optional-knowledge-wiki) ·
[Troubleshooting](#troubleshooting) · [Questions](#questions)

## Quick start

**1. Install.** Run one line **inside your repository**. You do not need to clone this one.

| Agent | Install command |
| --- | --- |
| Claude Code | `npx skills add maxiplux/maxiplux-skills --skill agent-memory-by-max --agent claude-code --copy --yes` |
| Codex | `npx skills add maxiplux/maxiplux-skills --skill agent-memory-by-max --agent codex --copy --yes` |
| Antigravity | `npx skills add maxiplux/maxiplux-skills --skill agent-memory-by-max --agent antigravity --copy --yes` |

**2. Start a new agent session** in the repository, so it sees the skill.

**3. Set up the memory.** In Claude Code and Antigravity:

```text
/agent-memory-by-max init
```

In Codex, start it with `$` instead of `/`:

```text
$agent-memory-by-max init
```

The agent lists the folders that look like packages, asks which ones get their own memory, shows
the plan, and creates the files. Nothing that exists is overwritten.

**4. Review and commit** the new files like any other change.

## Install

### What you need

| Need | Why | Required? |
| --- | --- | --- |
| Claude Code, Codex or Antigravity | The agent that runs the skill | Yes |
| Python 3.8 or newer | The two scripts: scaffold and lint. Standard library only | Yes |
| Node.js **or** `curl` and `bash` | To install with one line, without cloning | For the one-line install |

### Option A. One line, without cloning (recommended)

Run it **inside your repository**. It needs Node.js and works the same in a macOS or Linux
terminal, Git Bash and Windows PowerShell.

```bash
npx skills add maxiplux/maxiplux-skills --skill agent-memory-by-max --agent claude-code --copy --yes
```

Change `--agent` to `codex` or `antigravity` for those agents. Add `--global` to install for every
repository on this computer.

**No Node.js?** This line does the same with `curl` and `bash` (macOS, Linux, Git Bash). Change
`--agent` as needed:

```bash
curl -fsSL https://codeload.github.com/maxiplux/maxiplux-skills/tar.gz/refs/heads/main | tar -xz -C /tmp && bash /tmp/maxiplux-skills-main/install.sh --project . --skill agent-memory-by-max --agent claude
```

### Option B. From a clone of this repository

```bash
git clone https://github.com/maxiplux/maxiplux-skills.git
cd maxiplux-skills
```

**macOS, Linux, or Git Bash on Windows**

```bash
bash ./install.sh --project /path/to/my-repo --skill agent-memory-by-max
bash ./install.sh --project /path/to/my-repo --skill agent-memory-by-max --agent codex
bash ./install.sh --personal --skill agent-memory-by-max
```

**Windows PowerShell**

```powershell
.\install.ps1 -Project "C:\code\my-repo" -Skill agent-memory-by-max
.\install.ps1 -Project "C:\code\my-repo" -Skill agent-memory-by-max -Agent codex
.\install.ps1 -Personal -Skill agent-memory-by-max
```

`--skill agent-memory-by-max` is required: without it the installers copy the two Spring Boot
skills. Add `--force` (`-Force` in PowerShell) to replace an installed copy without being asked.

### Option C. Scaffold without installing the skill

The scripts run on their own. Use this to try the framework, or in a repository where no agent
skill is installed. Run it **inside your repository**:

```bash
curl -fsSL https://codeload.github.com/maxiplux/maxiplux-skills/tar.gz/refs/heads/main | tar -xz -C /tmp
python3 /tmp/maxiplux-skills-main/agent-memory-by-max/scripts/init_memory.py apps/api apps/web --dry-run
```

Remove `--dry-run` to write the files. You then fill in the placeholders yourself; with the skill
installed, the agent does that for you.

### Where each agent looks for skills

| Agent | One repository | All your repositories |
| --- | --- | --- |
| Claude Code | `<repo>/.claude/skills/` | `~/.claude/skills/` |
| Codex | `<repo>/.agents/skills/` | `~/.agents/skills/` |
| Antigravity | `<repo>/.agents/skills/` | `~/.gemini/config/skills/` |

### Check that it worked

Start a **new** agent session and run `/agent-memory-by-max help` (in Codex:
`$agent-memory-by-max help`). You should see the usage text. `help` never changes anything.

### Update or remove

**Update:** run the same install line again, or `git pull` and run the installer with `--force`.
To refresh the linter copy in a repository, ask the agent to run `init` with `--update-linter`.

**Remove the skill:** `npx skills remove agent-memory-by-max --yes`, or delete the installed
folder. The memory files in your repository are plain Markdown and keep working without it.

## Commands

```text
/agent-memory-by-max <mode> [arguments]
```

| Mode | What it does | Changes files? |
| --- | --- | --- |
| `init [packages...] [wiki]` | Scaffolds the memory files and wires `AGENTS.md` and `CLAUDE.md` | Creates files; appends to existing rule files after you approve |
| `add-package <path>...` | Adds a `MEMORY.md` to more packages | Creates files |
| `check` | Lints every memory file and explains the findings | Only when you ask it to fix them |
| `remember <fact>` | Records one learning or decision as an entry | One entry |
| `handoff [note]` | Logs where the work stopped and the next step | One log entry |
| `curate` | Verifies entries against the code, removes stale ones, promotes rules to `AGENTS.md` | Yes; shows the diff, does not commit |
| `help` | Shows the usage text | Never |

A plain request also starts the skill, for example "set up agent memory in this repo" or "curate
the memory files". Use the command to be sure which mode runs.

## What init does

For a repository with packages `apps/api` and `apps/web`:

```text
repo/
├── AGENTS.md                         created, or a "Memory" section is appended
├── CLAUDE.md                         created (@AGENTS.md + @MEMORY.md), or "@MEMORY.md" is appended
├── MEMORY.md                         the root index
├── .memory/
│   ├── decisions/_TEMPLATE.md
│   ├── decisions/<today>-adopt-layered-agent-memory.md
│   ├── topics/_TEMPLATE.md
│   └── log.md
├── .claude/rules/memory-files.md     entry rules; loads only when an agent edits memory files
├── scripts/check_memory.py           the linter
├── .gitignore                        two lines appended for personal agent files
└── apps/api/  and  apps/web/
    ├── CLAUDE.md                     created, or "@MEMORY.md" is appended
    └── MEMORY.md                     the package index
```

**Your existing files are safe.** The script never overwrites or deletes.

| You already have | What happens |
| --- | --- |
| `AGENTS.md` | A five-line "Memory" section is appended, unless the file already mentions `MEMORY.md` |
| `CLAUDE.md` | The line `@MEMORY.md` is appended, unless it is already imported. When it does not import `AGENTS.md`, the agent tells you: Claude Code reads `CLAUDE.md`, not `AGENTS.md` |
| `CLAUDE.md` as a symlink | Left alone, and reported |
| `MEMORY.md` or `memory.md` | Left alone. The agent shows how it would move your entries to the entry format and waits for your approval |
| `scripts/check_memory.py` | Left alone; reported when it differs from the skill's version |

Run `init` again at any time: it only adds what is missing.

## Cookbook: ready-to-copy commands

The examples use the `/` form. In Codex, replace the first `/` with `$`.

Set up a single-application repository:

```text
/agent-memory-by-max init
```

Set up a monorepo and name the packages:

```text
/agent-memory-by-max init apps/api apps/web packages/ui
```

Set up a repository that does not use Claude Code:

```text
/agent-memory-by-max init apps/api. We only use Codex, so skip the CLAUDE.md files.
```

Add a package later:

```text
/agent-memory-by-max add-package services/billing
```

Record something you just learned:

```text
/agent-memory-by-max remember api and billing share a database schema, so Flyway migrations are numbered per service. PR #412 collided.
```

Record a decision with its reasons:

```text
/agent-memory-by-max remember we chose RabbitMQ over Kafka for the worker queue: the team already runs it and volume is low. Write a decision record.
```

Stop for the day in the middle of a task:

```text
/agent-memory-by-max handoff
```

Lint, then fix the format errors:

```text
/agent-memory-by-max check
```

```text
/agent-memory-by-max check and fix the E2 findings
```

Monthly clean-up:

```text
/agent-memory-by-max curate
```

## Day to day

You rarely type a command. After `init`, the wiring does the work:

1. **A session starts.** The agent loads the root `AGENTS.md` and `MEMORY.md`. When it opens a
   file in a package, it loads that package's memory too.
2. **The agent works.** An index line points it to a `.memory/` file when it needs the detail.
3. **The agent finishes.** When it learned something non-obvious, it adds one line:

   ```text
   - [2026-11-28][incident][pkg:billing] Flyway V12 collided with api: both use the `public` schema; number migrations per service → `.memory/topics/migrations.md`
   ```

4. **You review** the memory change in the pull request, like code. Reject an entry that has no
   evidence or that only repeats the code.
5. **Once a month** you run `curate`.

An entry earns its line only when a future session would otherwise learn it the hard way, the code
cannot tell you, `AGENTS.md` does not already say it, and it points to evidence. The
[framework reference](./references/framework.md#what-earns-a-line) has examples.

## The linter

`init` copies `scripts/check_memory.py` into your repository. It needs Python 3 and nothing else.

```bash
python3 scripts/check_memory.py
```

```text
ERROR  E2 MEMORY.md:65: root entry needs a [scope] tag: - [2026-11-03][agent] missing scope tag
ERROR  E3 MEMORY.md:68: possible secret. Remove it and rotate the credential.
WARN   W5 .memory/topics/orphan-topic.md: orphan. Link it from a MEMORY.md entry or delete it.

check-memory: 9 files, 2 error(s), 1 warning(s) - FAILED
```

| Code | Meaning |
| --- | --- |
| `E1` | A file is over its budget: root index 150 lines, package index 80, topic note 100 |
| `E2` | An entry or a log header has the wrong format |
| `E3` | Something looks like a secret |
| `W1` | An entry points to a file that does not exist |
| `W2` | A template placeholder was left in |
| `W3` | The log has entries older than 90 days, or is over 300 lines |
| `W4` | An index is at 80% of its budget |
| `W5` | A `.memory/` file that no entry mentions |
| `W6` | A wiki page that is missing from the wiki index (with `--wiki DIR`) |

| Option | What it does |
| --- | --- |
| `--root PATH` | Lints another repository. Default: the Git repository of the current folder |
| `--wiki DIR` | Also checks the wiki in `DIR` against its `index.md` |
| `--strict` | Warnings also fail |
| `--quiet` | Prints errors only |

Exit status: `0` passed, `1` failed, `2` wrong usage.

**As a Git pre-commit hook** (`.git/hooks/pre-commit`), it runs only when memory files change:

```bash
#!/usr/bin/env bash
if git diff --cached --name-only | grep -qE '(^|/)MEMORY\.md$|(^|/)\.memory/'; then
  python3 scripts/check_memory.py --quiet || exit 1
fi
```

It blocks the commit on errors; warnings pass.

**In GitHub Actions:**

```yaml
- name: Lint agent memory
  run: python3 scripts/check_memory.py
```

## Optional knowledge wiki

Memory holds what an agent must know to change the code. For knowledge **outside** the code
(domain rules, vendor APIs, regulations, research) add the wiki layer:

```text
/agent-memory-by-max init wiki
```

It creates `docs/wiki/` with its own schema, index, log and a `raw/` folder for sources, and adds
one pointer line to the root `MEMORY.md`. The agent reads the wiki on demand, never at session
start. Do not put summaries of your code in it: code changes daily and the summary goes stale.
The [wiki reference](./references/wiki.md) explains when to use which.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The command is not in the `/` menu | Start a **new** agent session. Check that `SKILL.md` is in the folder for your agent ([table](#where-each-agent-looks-for-skills)) |
| `Skipping …: no such skill` | The name after `--skill` must be exactly `agent-memory-by-max` |
| The installer copied the Spring Boot skills | `--skill agent-memory-by-max` was left out. Run the command again with it |
| `python3: command not found` on Windows | Use `python` instead, or install Python 3 from python.org |
| Claude Code does not follow `AGENTS.md` | Claude Code reads `CLAUDE.md`. Make sure your `CLAUDE.md` has the line `@AGENTS.md`. Run `/memory` to see which files are loaded |
| The agent does not read a package's memory | The package needs a `CLAUDE.md` with `@MEMORY.md` (Claude Code), and the root `AGENTS.md` needs the "Memory" section (other agents). Run `init` again: it adds what is missing |
| `init` did not touch my old `memory.md` | On purpose. Rename it with `git mv memory.md MEMORY.md` and ask the agent to migrate the entries |
| The linter reports nothing to lint | Run it from inside the repository, or pass `--root` |
| `E3 possible secret` on something harmless | Reword the entry. Memory files are committed, so the check is strict |
| The index keeps hitting its budget | Run `curate`. Entries that are rules move to `AGENTS.md`; detail moves to `.memory/topics/` |

## Questions

**Is this the same as Claude Code's auto memory?** No. Auto memory is private to one machine and is
not committed. This memory is in Git, so other agents and teammates read it too. Use both: auto
memory for your preferences, this one for project knowledge.

**Why not one big `CLAUDE.md`?** Long instruction files are followed less reliably, and one root
file loads every package's context in every session. Small files close to the code load only when
they are needed.

**Why does a person have to review memory?** An agent can record a wrong conclusion with full
confidence. Review in the pull request is the check that keeps a wrong entry from being trusted in
every later session.

**Does the skill have to stay installed?** No. The files are Markdown and the linter is a copy in
your repository. The skill adds the `init`, `remember`, `handoff` and `curate` commands.

**Can I change the budgets or sections?** Yes. The section names are free. The budgets are
constants at the top of `scripts/check_memory.py`.
