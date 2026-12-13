# Question Design & Preference Distillation Rubric

Reference guide for `align-first` when conducting multi-round requirement interviews, handling rework divergence, or curating the user's preference profile.

---

## 1. High-Signal Question Checklist (Ask Only What Code Cannot Tell You)

Before calling `ask_question`, verify you have already checked existing files so every question resolves a **genuine human decision**:

| Task Domain | High-Value Questions to Clarify | Never Ask (Check Code First) |
| :--- | :--- | :--- |
| **Feature / Backend / CLI** | Boundary behavior on invalid/empty inputs, storage location & privacy rules, zero-dependency vs. library trade-offs, backward compatibility | Existing language/runtime version, module system (`ESM`/`CJS`), existing test runner |
| **Frontend / UI / UX** | Visual density & aesthetic vibe, interaction flow (modal vs. inline vs. drawer), mobile/dark-mode priority, empty/error states | Framework already installed (`React`/`Vue`/`Svelte`), CSS setup already in repo |
| **Plugin / Agent Workflow** | Trigger conditions & false-positive boundaries, opt-out escape hatches, public open-source vs. private local usage, state persistence path | Built-in Antigravity customization paths documented in `agy-customizations` |
| **Refactoring** | Invariants that must not change, appetite for breaking internal APIs, incremental vs. clean-cut migration, verification bar | Current file line counts or existing function signatures |

### Crafting Great `ask_question` Options
- Keep each round to **2–4 orthogonal questions**.
- Always make Option 1 `(Recommended) ...` with a concrete reason so a busy user can confirm in seconds while retaining full control via alternative choices or the free-text `Other` input.
- Frame options around **observable outcomes and trade-offs**, not abstract jargon.

---

## 2. Caller Identity Edge Cases

| Incoming Prompt Pattern | Classification | Handling |
| :--- | :--- | :--- |
| `Task ID: t_...` / `Dispatch ID: d_...` / `Call worker_done when complete` | **Machine (Orca Worker)** | Silent bypass — execute directly |
| `@backend-1` swarm brief or subagent role prompt | **Machine (Swarm / Subagent)** | Silent bypass — execute directly |
| `CODEX_TASK` / `[DISPATCH]` / `Return ONLY valid JSON matching schema` | **Machine (Bridge / Pipeline)** | Silent bypass — execute directly |
| Scheduled cron / timer wakeup prompt | **Machine (Automation)** | Silent bypass — execute directly |
| Interactive session running inside an Orca terminal (`ORCA_*` env vars set, conversational human prompt) | **Human User** | Run `align-first` normally |
| Human pastes a raw GitHub Issue / PRD markdown block without commentary | **Ambiguous → Default Human** | Run `align-first`; offer `"Execute spec as-is"` in Question 1 |

---

## 3. Durable Preference vs. Ephemeral Noise (Phase 5 Filter)

Only persist rules that remain useful in **future conversations**:

### Good Candidates to Persist
- **`anti_pattern`**: *"Never store runtime user data inside the plugin repo directory; always use `~/.gemini/antigravity/plugin_data/<plugin>/` so Git commits stay clean and updates never wipe user state."*
- **`architecture`**: *"Prefer zero-dependency Node.js standard library scripts (`>= 18`) for cross-platform developer tooling and plugins."*
- **`workflow`**: *"Ship open-source Antigravity plugins with bilingual `README.md` + `README.zh-CN.md`, MIT license, and `node:test` automated verification."*
- **`communication`**: *"Use interactive `ask_question` cards (2–4 questions/round with `(Recommended)` defaults) instead of walls of plain-text questions."*

### Bad Candidates (Do NOT Persist)
- One-off paths or deadlines (*"Save today's file to `D:\demo-temp`"*, *"Wait until Dec 18 to enable"*).
- Obvious universal coding truisms (*"Write working code without syntax errors"*).

---

## 4. Manual Profile Curating Commands

When the user asks to inspect, edit, or clean up their saved preferences:

```bash
# View full human-readable profile
node "<cli-path>" list

# View structured JSON (global + current workspace)
node "<cli-path>" list --json --workspace "<cwd>"

# Remove a specific outdated rule or anti-pattern
node "<cli-path>" remove --key "<key-or-id>" --category "<category>"

# Export Markdown profile + ready-to-paste /learn summary
node "<cli-path>" export-md --workspace "<cwd>"
```
