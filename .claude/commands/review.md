# roc-bot Code Review

You are reviewing the roc-bot Discord bot codebase. Read CLAUDE.md and SPEC.md first to understand the architecture and known issues, then conduct a structured review of the changed files.

## Review scope

$ARGUMENTS controls what to review:
- No argument: review the diff of the current branch against master (`git diff master...HEAD`)
- A file path: review that specific file
- `full`: review the entire codebase

## Step 1: Gather context

Run these commands to understand what has changed:

```bash
git diff master...HEAD --name-only
git diff master...HEAD
uv run ruff check . 2>&1
```

Also read SPEC.md §6 (Known Issues) to avoid flagging already-documented problems as new findings.

## Step 2: Review each changed file

For each file, check the following dimensions in order of priority:

### A. Correctness bugs (P0 — must fix before merge)
- Does the function do what its name and callers expect?
- Are there undefined variable references? (Like the `rank` variable in the duplicate `embed_apex_rank_list` in `res/apex.py`.)
- Are there off-by-one errors, wrong dict keys, wrong SQL columns?
- Could any code path raise an unhandled exception visible to Discord users?
- Does any fuzzy match result go un-checked before being used? (`process.extractOne` returns `None` on empty lists.)

### B. User experience issues (P1 — fix before merge if user-facing)
- Does every command have a sensible error message when given no input or bad input?
- Are large-output commands properly restricted to appropriate channels?
- Does pagination work correctly for long lists (> 2000 chars)?
- Are embed titles, footers, and descriptions consistent with the standard in CLAUDE.md §Embed structure?

### C. Security issues (P1)
- Is any secret or credential being logged or embedded in a response?
- Is raw user input ever interpolated into a SQL query string (should use `?` params)?
- Is any new command missing a guild-only or owner-only guard where appropriate?

### D. Code quality (P2 — flag but do not block merge)
- Is `print()` used where `logger.debug()` should be used?
- Are channel IDs hardcoded as magic numbers instead of using the central list from `settings.py`?
- Is there duplicate or commented-out dead code?
- Are there type errors or missing type hints that obscure intent?
- Does any new function have no error path when the database returns no rows?

### E. Architecture fit (P2)
- Does new SQL query logic belong in `res/sqlite_util.py`, not inline in a cog?
- Is data that could be pre-loaded at startup being queried per-command instead?
- Does a new cog follow the `setup(client)` convention?

## Step 3: Output format

Report findings grouped by file, then by priority. For each finding:

```
[P0|P1|P2] <file>:<line> — <one-line description>
  Why: <what breaks or what user-visible effect>
  Fix: <specific change to make>
```

After all findings, give a **summary** of:
1. Whether the branch is safe to merge (any P0 or P1 blockers?)
2. The top 3 most impactful improvements
3. Any patterns that appear in multiple files (systematic issues)

If no findings exist for a priority level, skip that section.

## Step 4: Ruff lint gate

If `uv run ruff check .` reports any errors, list them as P1 issues. Format warnings are P2.
