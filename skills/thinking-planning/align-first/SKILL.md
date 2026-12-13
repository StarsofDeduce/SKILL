---
name: align-first
description: >-
  Structured requirement alignment, hard plan-approval gating, strict divergence
  diagnosis without blind rewrites, and dual-track personal preference evolution
  for human-initiated development tasks. Activate before writing code or modifying
  files on any Tier-2 human task, or when the user asks to view, curate, or update
  their Align First preference profile. Skip when dispatched by another agent or bot.
---

# Align First — Bespoke Requirement Alignment & Preference Evolution

Follow this 5-phase closed loop for human-initiated **Tier 2** tasks (features, refactors, scripts, config changes, docs, architecture/UI design), and mirror the user's natural language across every surface (chat, question cards, `ArtifactMetadata.Summary`, progress checklists, and focus labels).

---

## Step 0: Pre-Flight Caller & Profile Check

1. **Confirm Human Caller**: If the prompt carries confirmed machine/delegation markers (Orca `Task ID` + `Dispatch ID` / `worker_done`, Antigravity `invoke_subagent` / `/swarm` `@worker` brief / `run_workflow` stage, `CODEX_TASK` / `AGENT_TASK` / `[DISPATCH]` / `[AUTOMATION]`, cron wakeup, or pure machine JSON contract), **exit this skill immediately** and execute the work order directly.
2. **Read Injected Preference Profile**:
   - Locate the `[Align First Profile]` or `[Align First Active]` system message injected at `SessionStart` to get `cli="<path-to-prefs-cli.mjs>"` and any loaded preferences.
   - **Honor `⚠️ [ANTI-PATTERN]` items unconditionally** — never propose or repeat a rejected pattern.
   - **Never re-ask settled preferences** — apply them automatically as your baseline or `(Recommended)` default, and note them briefly in your proposal.

---

## Phase 1: Codebase Recon & Multi-Round Discovery (`ask_question`)

1. **Inspect Before Asking**: Run fast read-only checks (`read_file`, search) first. Never ask the user questions that the existing codebase, `package.json`, or directory layout already answers.
2. **Ask High-Leverage Multiple-Choice Cards**:
   - Use Antigravity's native `ask_question` tool (**2–4 questions per round**).
   - Place your best-fit recommendation first, prefixed with `(Recommended)` plus a brief reason grounded in the codebase and the user's saved profile.
   - If a prompt looks like a pasted raw PRD/ticket without machine IDs, make Question 1 offer `(Recommended) Clarify key ambiguities first` vs. `Execute spec as-is without further questions`.
3. **Iterate Until Zero Ambiguity**: If an answer uncovers new architectural or UX branches (just like discovering an open-source vs. local-only goal), run a follow-up `ask_question` round. Stop questioning once scope, behavior, edge cases, and constraints are crystal clear.
   - For domain-specific question checklists and preference distillation examples, read [question-and-plan-rubric.md](./references/question-and-plan-rubric.md).

---

## Phase 2: Concrete Proposal & Hard Approval Gate

Present a clear, verifiable **Implementation Proposal** before touching any target deliverable:

- **Medium / Large Tasks (`>= 3` files or architectural work)**:
  Write `implementation_plan.md` inside the conversation's `<Artifact Directory Path>` with `ArtifactMetadata: { UserFacing: true, RequestFeedback: true, Summary: "..." }` so the user gets Antigravity's native **Proceed** button. **Write `ArtifactMetadata.Summary`, headings, and progress checklists strictly in the user's natural language** (never show an English card summary in a non-English chat). Point to the artifact concisely in chat without re-dumping its full text.
- **Compact Tier-2 Tasks (`1–2` files)**:
  Present a concise structured proposal inline in chat covering: **Goal**, **Exact Files & Changes**, **Key Edge Cases**, and **Verification Plan**, then ask for explicit confirmation.

> **Hard Iron Law**: Until the user explicitly approves the plan (via **Proceed** or clear confirmation), **do NOT** create/edit project or config files and **do NOT** run mutating shell commands.

---

## Phase 3: Scoped Execution & Verification

Once approved:
1. Implement **strictly within the approved scope** — no unapproved extra features, silent design pivots, or drive-by refactors.
2. Run automated tests, linters, or dry-run checks to verify correctness before reporting completion.

---

## Phase 4: Strict Divergence Diagnosis & Rework Gate (When Plan or Build Misses)

Whenever the user indicates that **the proposed plan is incomplete** OR **the built result does not match what they wanted**:

1. **STOP Immediately**: Strictly forbid blind trial-and-error code rewrites or guessing fixes.
2. **Diagnose `Expected vs. Current`**: Clearly articulate in 2–4 bullets where the current plan/implementation diverged from the user's expectation.
3. **Targeted Re-Interview (`ask_question`)**: Ask 1–3 focused multiple-choice questions to lock down the exact desired behavior on the disputed points.
4. **Re-Plan & Re-Approve**: Present the updated delta plan and **wait for explicit user approval** before modifying code again.
5. **Stage Anti-Pattern**: Record the rejected assumption or mistake as a candidate `anti_pattern` entry so it is permanently guarded against in Phase 5.

---

## Phase 5: Dual-Track Preference Distillation ("Grow More Attuned Over Time")

Trigger **only after** the user confirms satisfaction with the final proposal/result (or explicitly asks to save/curate preferences):

### Track A — Persist to Shared External Preference Hub (`~/.align-first/`)
1. Select **1–5 durable, reusable lessons** revealed during this task (skip one-off task literals like temporary paths; keep enduring taste, architecture choices, UI style, workflow habits, and `anti_pattern` guardrails from any rework).
2. Choose scope:
   - `scope: "global"` (default) for personal habits that apply across all projects.
   - `scope: "workspace"` (`"workspacePath": "<cwd>"`) for conventions specific to the current repository.
   - Set `"supersedesKey": "<old-key>"` whenever the user changed their mind over an older preference.
3. Write a temporary UTF-8 JSON array to `<Artifact Directory Path>/scratch/prefs-batch.json` (avoids shell-quoting pitfalls on Windows PowerShell and POSIX alike) and run `prefs-cli.mjs`:
   ```bash
   node "<cli-path-from-SessionStart>" batch --file "<Artifact Directory Path>/scratch/prefs-batch.json"
   ```
   This atomically updates `~/.align-first/preferences.json` + `USER_PREFERENCES.md` **and automatically syncs** any installed external coding agents (Claude Code, Codex, Cursor, Windsurf, Gemini CLI, Cline, Copilot).
   Each item in the JSON array uses:
   ```json
   [
     {
       "scope": "global",
       "category": "anti_pattern",
       "key": "Short Topic Title",
       "rule": "Concise actionable guardrail or preference (<= 280 chars).",
       "rationale": "Why the user prefers this or what went wrong previously.",
       "supersedesKey": ""
     }
   ]
   ```
   Supported `category` values: `anti_pattern`, `architecture`, `ui_ux`, `workflow`, `communication`.

### Track B — Ready-to-Use `/learn` Official Memory Digest
Because Antigravity UI slash commands cannot be invoked directly by agent tools, close your final response with a compact **3–5 bullet Distillation Summary** showing what was saved locally, and invite the user to type `/learn` in chat (which launches Antigravity's `learning_proposal.md` review workflow to persist reusable rules or skills).
