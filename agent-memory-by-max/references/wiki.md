# The optional knowledge wiki

`init --wiki` adds a second, separate layer: a Markdown wiki that the agent writes and maintains
from source documents that people curate. It follows the
[LLM Wiki pattern](https://gist.github.com/maxiplux/d13f509f4a26c0edf73b00d2c8805f59).

## Memory or wiki?

| | `MEMORY.md` and `.memory/` | The wiki |
| --- | --- | --- |
| Job | What an agent must know to change this code safely | What the team has read and worked out about the domain |
| Source of truth | The code. Memory holds only what the code cannot tell you | The wiki pages, built from sources that do not change |
| Size | Budgeted and pruned | Grows with every source |
| Loaded | The index, in every session | On demand: `index.md` first, then the pages that matter |
| Good for | Decisions, gotchas, contracts between packages | Domain rules, vendor APIs, regulations, research, specs |

**Do not put summaries of this repository's code in the wiki.** The pattern assumes sources that
do not change. Code changes daily, so a page that describes it goes stale, and an agent then trusts
the page over the code. Facts about the code go in `MEMORY.md`, one line each, with evidence.

## What `init --wiki` creates

```text
docs/wiki/            another folder: --wiki path/to/wiki
├── AGENTS.md         the schema: layout, page format, ingest / query / lint
├── CLAUDE.md         @AGENTS.md
├── index.md          the catalog; read it first
├── log.md            append-only record of ingests, queries and lint passes
└── raw/              source documents; read, never edit
```

The schema is the wiki's own `AGENTS.md`, so it applies only while an agent works in that folder
and costs no context elsewhere. The root `MEMORY.md` gets one line under "External references"
that points to `index.md`.

## Working with it

| You want to | Ask the agent |
| --- | --- |
| Add a source | "Ingest `docs/wiki/raw/vendor-api-v3.md` into the wiki." |
| Use the knowledge | "Check the wiki: what are the retention rules for invoices?" |
| Keep it healthy | "Lint the wiki." Then run `check_memory.py --wiki docs/wiki` to list pages that are missing from the index |

One ingest can change many pages. Review it as one pull request per source, so a wrong synthesis
is easy to revert. Every claim on a page names its source; an agent-written summary without one is
a guess.
