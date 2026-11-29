# Curating memory

Run this monthly, or when the linter warns that an index is near its budget (`W4`) or the log
needs attention (`W3`). Work through every `MEMORY.md` and every file under `.memory/`. Leave the
result in the working tree for review. Do not commit.

## Steps

1. **Take stock.** Run `check_memory.py`. Note every error and warning; they are the first things
   to fix.

2. **Verify each index entry against the code.** Open the evidence the entry points to.

   | What you find | Do this |
   | --- | --- |
   | The code contradicts the entry | Delete it, or correct it when the fact is still useful |
   | The fact is now obvious from the code, the manifests or the README | Delete it |
   | `AGENTS.md` or another entry says the same | Merge or delete |
   | The entry runs over one line | Move the detail to a `.memory/` file; keep one line with a link |
   | The evidence is gone (`W1`) | Find the new location, or delete the entry when the fact cannot be verified |
   | The entry has the `human` source | Do not delete it. List it in the report with your reason |

3. **Promote rules.** An entry that has become "always" or "never" for everyone belongs in the
   matching `AGENTS.md`. Move it there and delete it from memory. Show the user the wording.

4. **Check the decisions.** For each file in `.memory/decisions/`, compare `status` and
   `superseded_by` with the index. Strike through a superseded index line and link the newer
   decision. Do not rewrite an old decision's text.

5. **Remove orphans.** A detail file that no entry mentions (`W5`) is either linked from a new
   one-line entry, when it is still true and useful, or deleted.

6. **Trim the log.** For each `.memory/log.md` entry older than 90 days: promote anything durable
   to an index line, then delete the entry. Append one entry for this pass:
   `## [YYYY-MM-DD] curate | repo | <counts>`.

7. **Answer the open questions.** When the code or a decision file now answers one, move the
   answer to Decisions. Otherwise keep it and list it in the report.

8. **Update the header.** Set `Last curated` in each index you changed.

9. **Run the linter again** until it passes.

## Report

Give the report in the conversation, in this order:

1. Counts: entries deleted, merged, promoted and moved; log entries removed.
2. `human` entries you would delete, each with the reason. Number them.
3. Open questions that need an answer. Number them, so the user can answer `1a, 2b`.
4. The linter's final line.

End with `— agent-memory-by-max · by max`.
