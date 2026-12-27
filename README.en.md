<div align="center">

# SKILL — Personal AI Agent Skills Collection

**A curated, functionally categorized collection of 26 ready-to-use cross-client AI Agent Skills**

<sub>Across Antigravity / T3 Code · AGY CLI · Claude Code · Codex CLI · `.agents` · Zero-dependency installer</sub>

<p>
  <a href="./README.md">简体中文</a>
  &nbsp;·&nbsp;
  <strong>English</strong>
  &nbsp;·&nbsp;
  <a href="./README.ja.md">日本語</a>
  &nbsp;·&nbsp;
  <a href="./README.fr.md">Français</a>
</p>

<p>
  <a href="#category-overview">Categories</a>
  &nbsp;·&nbsp;
  <a href="#full-skill-catalog">Full Catalog</a>
  &nbsp;·&nbsp;
  <a href="#quick-install">Quick Install</a>
  &nbsp;·&nbsp;
  <a href="#directory-layout">Layout</a>
  &nbsp;·&nbsp;
  <a href="#credits--licenses">Licenses</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Skills-26-1267b5?style=flat-square" alt="Skills: 26">
  <img src="https://img.shields.io/badge/Categories-8-10b981?style=flat-square" alt="Categories: 8">
  <img src="https://img.shields.io/badge/Clients-Antigravity%20%7C%20Claude%20%7C%20Codex-8b5cf6?style=flat-square" alt="Clients">
  <img src="https://img.shields.io/badge/Installer-Zero--Dep%20Node.js-2782d5?style=flat-square" alt="Zero-Dep Installer">
</p>

</div>

---

## Overview

**SKILL** organizes **26 actively used AI Agent Skills** across **8 functional domains** for **Antigravity / T3 Code, AGY CLI, Claude Code, Codex CLI, and `.agents`**. Each skill is self-contained inside `skills/<category>/<skill-name>/` with its own `SKILL.md` and supporting assets.

> [!NOTE]
> Only active custom and third-party skills are included. Host-builtin skills, nested `.git` metadata, and oversized promotional videos have been stripped to keep the repository lightweight.

---

## Category Overview

| Category | Directory | Count | Focus |
| :--- | :--- | :---: | :--- |
| **Thinking & Planning** | [`skills/thinking-planning/`](./skills/thinking-planning/) | 5 | Requirement alignment, design interrogation, cognitive-framework distillation |
| **Research, Notes & Memory** | [`skills/research-memory/`](./skills/research-memory/) | 5 | Multi-agent deep research, single/cross-project working memory, study notes |
| **Frontend & UI/UX Design** | [`skills/frontend-design/`](./skills/frontend-design/) | 3 | Polished web engineering, throwaway prototyping, searchable UI/UX design system |
| **Engineering & Quality** | [`skills/engineering-quality/`](./skills/engineering-quality/) | 6 | Full-delivery contract, PR/release/scope/security gates, Orca worktree CLI |
| **Security & Code Audit** | [`skills/security-audit/`](./skills/security-audit/) | 1 | SRC vulnerability research & white-box 0day source auditing |
| **Desktop Automation** | [`skills/automation/`](./skills/automation/) | 1 | Zero-lockout Windows GUI automation via Enhanced Windows-MCP v3.1 |
| **System & Workflow** | [`skills/system-workflow/`](./skills/system-workflow/) | 4 | Context compression anchors, cross-session handoff, 0-token skill catalog, artifact cleanup |
| **3D & Creative Production** | [`skills/3d-creative/`](./skills/3d-creative/) | 1 | Blender/UE5 COS photography backplate scenes, 16-region renders, 300 PPI layered delivery |

---

## Full Skill Catalog

### Thinking & Planning · `thinking-planning`

| Skill | Entry | Purpose & Use Case |
| :--- | :---: | :--- |
| **align-first** | [`SKILL.md`](./skills/thinking-planning/align-first/SKILL.md) | Structured requirement alignment, hard plan-approval gating, divergence diagnosis & dual-track preference evolution |
| **grilling** | [`SKILL.md`](./skills/thinking-planning/grilling/SKILL.md) | Relentless multi-round design-tree interview to stress-test architectures, plans, or decisions |
| **grill-me** | [`SKILL.md`](./skills/thinking-planning/grill-me/SKILL.md) | Explicit manual slash-command entrypoint (`/grill-me`) invoking `grilling` |
| **huashu-nuwa** (`nuwa-skill`) | [`SKILL.md`](./skills/thinking-planning/nuwa-skill/SKILL.md) | Deep-research distillation workflow extracting a thinker's mental models and heuristics into a runnable persona Skill |
| **nietzsche-perspective** | [`SKILL.md`](./skills/thinking-planning/nietzsche-perspective/SKILL.md) | Friedrich Nietzsche cognitive operating system (5 mental models & 6 decision heuristics) for critical advisory feedback |

### Research, Notes & Memory · `research-memory`

| Skill | Entry | Purpose & Use Case |
| :--- | :---: | :--- |
| **deep-research** | [`SKILL.md`](./skills/research-memory/deep-research/SKILL.md) | Orchestrates parallel subagents for independent multi-angle retrieval, cross-checking & synthesis reports |
| **mem** | [`SKILL.md`](./skills/research-memory/mem/SKILL.md) | Lightweight single-project `MEMORY.md` at repo root: read on demand, written strictly on explicit `/mem` |
| **memory-distill** | [`SKILL.md`](./skills/research-memory/memory-distill/SKILL.md) | Token-efficient incremental JSON patch commits (`memory_commit`) for `Project_Memory` |
| **memory-cross-project** | [`SKILL.md`](./skills/research-memory/memory-cross-project/SKILL.md) | Progressive section slicing (`memory_link`) fetching targeted context from linked repos without reading full files |
| **note** | [`SKILL.md`](./skills/research-memory/note/SKILL.md) | Transforms lecture transcripts, handwritten notes, and slides into structured Markdown study notes |

### Frontend & UI/UX Design · `frontend-design`

| Skill | Entry | Purpose & Use Case |
| :--- | :---: | :--- |
| **gemini-frontend-design** | [`SKILL.md`](./skills/frontend-design/gemini-frontend-design/SKILL.md) | End-to-end web design craftsmanship covering visual direction, typography, color hierarchy, imagery, and motion |
| **prototype** | [`SKILL.md`](./skills/frontend-design/prototype/SKILL.md) | Fast throwaway prototyping to validate state models, interaction flows, or UI directions |
| **ui-ux-pro-max** | [`SKILL.md`](./skills/frontend-design/ui-ux-pro-max/SKILL.md) | Local searchable UI/UX intelligence database (79 styles, 192 palettes, 74 font pairings, 119 UX guidelines, 25 charts, 22 stacks) |

### Engineering & Quality · `engineering-quality`

| Skill | Entry | Purpose & Use Case |
| :--- | :---: | :--- |
| **broken** | [`SKILL.md`](./skills/engineering-quality/broken/SKILL.md) | Persistent delivery-completeness contract suppressing downgrading, skeletal omissions, and unnecessary hedging |
| **criterion-pr-craft** | [`SKILL.md`](./skills/engineering-quality/criterion-pr-craft/SKILL.md) | High-signal PR & push summaries grounded strictly in actual Git diffs and verification evidence |
| **criterion-release-gate** | [`SKILL.md`](./skills/engineering-quality/criterion-release-gate/SKILL.md) | Pre-release gate checking remote sync, builds/tests, migrations, and rollback readiness |
| **criterion-scope-review** | [`SKILL.md`](./skills/engineering-quality/criterion-scope-review/SKILL.md) | Blast-radius triage when change sets exceed scope-drift thresholds to keep commits focused |
| **criterion-security-audit** | [`SKILL.md`](./skills/engineering-quality/criterion-security-audit/SKILL.md) | Targeted, token-efficient security review triggered on auth, SQL, crypto, payments, CI & migration paths |
| **orca-cli** | [`SKILL.md`](./skills/engineering-quality/orca-cli/SKILL.md) | Operates Orca worktrees, terminals, repos, automations, inter-agent messaging & embedded browser via `orca` CLI |

### Security, Automation, System Workflow & 3D Creative

| Domain | Skill | Entry | Purpose & Use Case |
| :--- | :--- | :---: | :--- |
| `security-audit` | **clown-src** | [`SKILL.md`](./skills/security-audit/clown-src/SKILL.md) | Full-workflow SRC vulnerability hunting & white-box 0day auditing (JS reverse engineering, IDOR/SQLi/logic flaws, WAF bypass) |
| `automation` | **windows-computer-use** | [`SKILL.md`](./skills/automation/windows-computer-use/SKILL.md) | Zero-lockout Windows desktop automation playbook built for Enhanced Windows-MCP v3.1 (UIA, word-level OCR, batch actions) |
| `system-workflow` | **context-anchor** | [`SKILL.md`](./skills/system-workflow/context-anchor/SKILL.md) | Actively curates, merges, and prunes critical context anchors so decisions survive context compression |
| `system-workflow` | **handoff** | [`SKILL.md`](./skills/system-workflow/handoff/SKILL.md) | Compacts the active session into a timestamped handoff brief in the OS temp directory for seamless continuation |
| `system-workflow` | **mark** | [`SKILL.md`](./skills/system-workflow/mark/SKILL.md) | Lightweight `MARK.md` workspace tracker & cleaner (`/mark`, `/mark clear`) balancing collapsed folders with user whitelisting |
| `system-workflow` | **skill-catalog** | [`SKILL.md`](./skills/system-workflow/skill-catalog/SKILL.md) | 0-token local global skill scanner with instant CLI search (`sk`) and local Web dashboard (`127.0.0.1:47891`) |
| `3d-creative` | **cos-backplate-lab** | [`SKILL.md`](./skills/3d-creative/cos-backplate-lab/SKILL.md) | Builds editable Blender 3D backplate scenes for cosplay photography with 16-region renders, 300 PPI layered delivery & offline review page |

---

## Quick Install

### Option 1: Built-In Zero-Dependency Installer (Recommended)

```bash
git clone https://github.com/StarsofDeduce/SKILL.git
cd SKILL

# List all available skills
node scripts/install.mjs --list

# Install specific skills to multiple clients
node scripts/install.mjs mem skill-catalog handoff --target antigravity,claude,codex,agents

# Install all 26 skills to ~/.agents/skills
node scripts/install.mjs --all --target agents
```

| Target | Install Path |
| :--- | :--- |
| `antigravity` | `~/.gemini/config/skills` |
| `agy-cli` | `~/.gemini/antigravity-cli/skills` |
| `claude` | `~/.claude/skills` |
| `codex` | `~/.codex/skills` |
| `agents` | `~/.agents/skills` |

### Option 2: Copy a Single Skill Manually

```bash
cp -r skills/research-memory/mem ~/.claude/skills/mem
```

---

## Directory Layout

<details>
<summary><strong>Expand directory tree</strong></summary>

```text
SKILL/
├── README.md                              # Simplified Chinese (primary)
├── README.en.md                           # English
├── README.ja.md                           # Japanese
├── README.fr.md                           # French
├── scripts/
│   └── install.mjs                        # Zero-dependency cross-client installer
└── skills/
    ├── thinking-planning/                 # Thinking & Planning (5)
    ├── research-memory/                   # Research, Notes & Memory (5)
    ├── frontend-design/                   # Frontend & UI/UX Design (3)
    ├── engineering-quality/               # Engineering & Quality (6)
    ├── security-audit/                    # Security & Code Audit (1)
    ├── automation/                        # Desktop Automation (1)
    ├── system-workflow/                   # System & Workflow (4)
    └── 3d-creative/                       # 3D & Creative Production (1)
```

</details>

---

## Credits & Licenses

This repository aggregates both personal custom skills and open-source / official community skills (including Google Gemini, `nuwa-skill`, `ui-ux-pro-max`, `cosplay-BLender-UE5-Skill`, etc.). All third-party skills retain their original authorship notices and `LICENSE` files.
