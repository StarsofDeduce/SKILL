---
name: mark
description: >-
  Ultra-lightweight workspace tracker (`MARK.md`) for agent-generated files.
  Automatically balances between listing generated items (collapsed folders) and
  inverted user-file whitelisting to minimize tokens and memory. WRITE strictly on
  explicit `/mark` (or `$mark`), CLEAR strictly on explicit `/mark clear`.
argument-hint: "[clear [-y] [--keep-md] | status | note]"
---

Track agent-generated files in a single minimal `<root>/MARK.md` so the workspace can be wiped clean later with minimal token and memory cost.

## Trigger Boundaries

- **Strictly explicit**: NEVER create, modify, or delete `MARK.md` or workspace files automatically during normal tasks.
- **`/mark` (or `$mark`)**: Record/update `<root>/MARK.md` (optional natural-language note overrides, e.g. `/mark keep output/final.png`).
- **`/mark clear`**: Preview and safely delete agent-generated files recorded by `MARK.md`.
- **`/mark status`**: Show compact workspace + `MARK.md` status without modifying anything.
- **No recursive raw dumps**: Always delegate scanning/collapsing/clearing to [scripts/mark.mjs](./scripts/mark.mjs) via a single Node command instead of listing large directory trees into context.

## Balanced Storage Rules (`MARK.md`)

- **Folder collapsing**: If an entire folder is agent-generated (or user-owned), record `dir/` as one line — never expand files inside single-owner folders.
- **Auto mode balance** (fewest lines / tokens wins; ties & small sets favor safer `mark`):
  - `mode: mark` (default when `drop <= 15` or `drop <= keep`): list generated paths under `## Drop` (optional `## Keep` for rare exceptions).
  - `mode: keep` (inverted when `drop > 15` and `keep < drop`, or on an initial clean baseline): list user-owned paths under `## Keep` (optional `## Drop` for rare exceptions).
- **Longest-prefix match** resolves nested rules (`output/` dropped + `output/final.png` kept = delete everything in `output/` except `final.png`).
- **Zero-clutter Git exclude**: In a Git repo, `mark.mjs` automatically adds `/MARK.md` to `<git-common-dir>/info/exclude` (and removes it when `MARK.md` is removed by `clear`).

## Workflow

Use the script located alongside this `SKILL.md`:
`<script>` = `<skill-dir>/scripts/mark.mjs` (fallback to reading/writing `MARK.md` directly only if `node` is unavailable).

### 1. `/mark` (or `/mark <note>`)

1. Gather what the agent created in this conversation (comma-separated relative paths). In a Git repo, also pass `--git-untracked` so untracked files/folders are included cleanly (already collapsed by Git).
2. Map any user note to explicit `--keep <paths>` or `--drop <paths>` overrides (and `--mode mark|keep` only if requested).
3. Run once:
   ```bash
   node "<script>" write [--git-untracked] [--drop a,b/] [--keep c,d/] [--mode auto|mark|keep]
   ```
   - If the workspace has no generated items yet and no `MARK.md` exists, `write` (with no `--drop`) records the current top-level user entries as a `mode: keep` baseline.
   - If `MARK.md` already exists, `write` merges updates and prunes deleted paths automatically.
   - **Never guess user ownership** in a non-Git folder with ambiguous pre-existing files — ask briefly before marking uncertain items as `drop`.
4. Reply in 2–4 lines with the `MARK.md` path, chosen mode (`mark`/`keep`), and collapsed entry count.

### 2. `/mark clear`

1. Check if `MARK.md` exists (or just run dry-run first):
   - **If `MARK.md` exists**:
     ```bash
     node "<script>" clear [--keep-md]
     ```
   - **If no `MARK.md` exists yet** (user ran `/mark clear` without running `/mark` first):
     Gather candidate generated paths from this conversation (`--drop a,b/`) and add `--git-untracked` in a Git repo, then run dry-run:
     ```bash
     node "<script>" clear [--git-untracked] [--drop a,b/]
     ```
     **Always** list the candidate folders/files returned and ask the user to confirm before deleting (even if `-y` was typed). If no candidates can be inferred, show the listed top-level entries and ask which folders/files to clear.
2. Check the compact preview output for:
   - `[TRACKED]` (Git-tracked files — skipped by default unless user explicitly asks `--force-tracked`).
   - `[NEWER]` (items modified after `MARK.md` was written — double-check with user in `mode: keep`).
3. Present the short target list and ask confirmation before deleting (skip asking only when `MARK.md` existed and user explicitly passed `-y` / `--yes`).
4. On confirmation, execute:
   ```bash
   node "<script>" clear --yes [--keep-md] [--force-tracked] [--drop a,b/] [--git-untracked]
   ```
   (Pass the confirmed `--drop` list when clearing without a prior `MARK.md`.)
   By default this also deletes `MARK.md` (if present) and cleans `/MARK.md` from `.git/info/exclude` for zero residue.
5. Reply with the single-line cleanup summary.

### 3. `/mark status`

Run `node "<script>" status` and summarize in 1–3 lines.

## Safety Rules

- Protected always: `.git/` and `MARK.md` (removed only at the end of `clear` unless `--keep-md`).
- Blocked roots: generic OS directories (`~`, `/`, drive roots, `Desktop`, `Downloads`, `Documents`, temp dirs).
- Never follow symlinks/junctions when recursing or deleting, and reject any path escaping `<root>`.
- Never dump `Get-ChildItem -Recurse` / `find` / `ls -R` raw outputs into chat context.
