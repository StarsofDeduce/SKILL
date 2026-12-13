---
name: mem
description: >-
  Single-project MEMORY.md at the project root for lightweight long-term work.
  READ on demand at session start or via /mem load to resume work (skip completely
  if /memoff is present). WRITE or CREATE MEMORY.md strictly ONLY when the user
  explicitly invokes /mem (or $mem) — never auto-write or infer a write implicitly.
argument-hint: "[focus note | load | off | track]"
---

Maintain a single concise `MEMORY.md` at the current project root for lightweight long-term work.

## Trigger Boundaries

- **Write strictly on `/mem` (or `$mem`)**: NEVER create or modify `MEMORY.md` automatically at turn end, during routine tasks, or from indirect hints like "remember this".
- **Read on demand**: Read `<root>/MEMORY.md` when explicitly invoked with `/mem load` / `/mem read`, or once at the start of a project session to resume work when `MEMORY.md` already exists.
- **`/memoff` / `/mem off`**: If `/memoff` or `/mem off` appears in the prompt, skip reading `MEMORY.md` completely for this conversation. (If invoked as `/mem off`, confirm read is suppressed and stop.)

## Project Root & Git Exclude

- In a Git repo, `<root>` is `git rev-parse --show-toplevel`; otherwise use the current workspace root. Never create `MEMORY.md` in generic OS directories (`~`, `/`, `C:\`, `Desktop`, `Downloads`, `%TEMP%`, `/tmp`) unless explicitly targeted.
- **Git exclude (default)**: When creating `MEMORY.md` in a Git repo (unless `track` is passed), check from `<root>`: if neither `git check-ignore -q MEMORY.md` nor `git ls-files --error-unmatch MEMORY.md` succeeds, resolve `<common>` via `git rev-parse --git-common-dir` and append `/MEMORY.md` to `<common>/info/exclude` so `git status` stays clean.
- If `track` is passed (`/mem track`), remove any standalone `MEMORY.md` or `/MEMORY.md` line from `<common>/info/exclude` before writing.

## Read Mode (`/mem load` / `/mem read` / session start)

1. Abort immediately if `/memoff` or `/mem off` is present.
2. Check `<root>/MEMORY.md`. If missing during explicit `/mem load`, report that no `MEMORY.md` exists yet without creating it.
3. Read `<root>/MEMORY.md` and verify claims about branches, files, or state against the live workspace before acting. On explicit `/mem load`, summarize Focus, Blockers, and Next in a few lines.

## Write Mode (`/mem` or `/mem <note>`)

1. Read `<root>/MEMORY.md` first if it exists so durable context is preserved and merged rather than lost.
2. Treat any passed note (excluding mode flags `load`/`read`/`off`/`track`) as priority focus or explicit update instructions. If `MEMORY.md` already exists and no new work happened in this chat, verify/refresh only what changed or ask what to record instead of overwriting good memory.
3. Merge updates **in place**, keeping `MEMORY.md` concise (**roughly <= 60–80 lines total**) and written in the conversation's language:
   - Start with the current date/time and active branch, noting that claims were true then and may have moved on (verify live state before acting).
   - **Do not duplicate** content already captured in specs, plans, ADRs, issues, commits, or diffs — reference them by relative path or commit SHA instead.
   - **Redact secrets**: never store API keys, tokens, passwords, private credentials, or PII.
   - Overwrite `Focus`, prune completed items in `Next`, merge/replace superseded bullets in `Decisions & Pitfalls`, refresh `Map` only when layout meaningfully changes (3–8 compact lines, ignoring build/vendor dirs), and cap `Recent` to the latest 3–5 one-line entries.
   - Keep project facts strictly inside `<root>/MEMORY.md`; never mirror them into client global user memory.
4. Reply briefly with the updated file path and 1–3 bullets summarizing what changed.

## `MEMORY.md` Template

```markdown
# Project Memory — <project-name>

> Updated: YYYY-MM-DD HH:MM (branch: <branch or local>) — Claims were true then and may have moved on; verify live files and git state before acting.

## Focus
- Goal, current state, and blockers (1–3 lines)

## Map
- Key entrypoints & directory roles (3–8 compact lines; omit vendor/build dirs)

## Decisions & Pitfalls
- Durable architecture choices, constraints, and non-obvious gotchas

## Next
- [ ] Concrete next step (1–5 items)

## Recent
- `YYYY-MM-DD`: One-line session summary (`key/files`)
```
