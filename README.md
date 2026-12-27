<div align="center">

# 🧰 SKILL — 个人 AI Agent 技能库

**一套按功能分类、开箱即用的跨端 AI Agent Skill 集合**  
*A curated, categorized collection of personal AI Agent Skills across Antigravity / T3 Code, Claude Code, Codex CLI, and `.agents`.*

<p>
  <a href="#-技能分类总览"><strong>🇨🇳 简体中文（主文档）</strong></a>
  &nbsp;·&nbsp;
  <a href="#-english-documentation"><strong>🇺🇸 English Documentation</strong></a>
  &nbsp;·&nbsp;
  <a href="#-快速安装">⚡ 快速安装</a>
  &nbsp;·&nbsp;
  <a href="#-目录结构">📂 目录结构</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Skills-26-2563eb?style=flat-square" alt="Skills: 26" />
  <img src="https://img.shields.io/badge/Categories-8-10b981?style=flat-square" alt="Categories: 8" />
  <img src="https://img.shields.io/badge/Clients-Antigravity%20%7C%20Claude%20%7C%20Codex-8b5cf6?style=flat-square" alt="Clients" />
  <img src="https://img.shields.io/badge/Docs-%E4%B8%AD%E6%96%87%20%2F%20English-f59e0b?style=flat-square" alt="Bilingual Docs" />
</p>

</div>

---

## 📖 简介

本仓库收录并整理了我日常在 **Antigravity / T3 Code、AGY CLI、Claude Code、Codex CLI 与 `.agents`** 中高频使用的 **26 个全局 Skill**，按照实际使用场景划分为 **8 大功能域**，方便跨设备同步、快速检索与按需复用。

> 💡 说明：本仓库仅收录实际使用中的第三方与自研 Skill，不包含宿主工具自带的内置 Skill，也已清理嵌套 `.git` 与超大宣传视频素材以保持仓库轻量。

---

## 🗂️ 技能分类总览

| 分类 | 目录 | 数量 | 核心用途 |
| :--- | :--- | :---: | :--- |
| 🧠 **思维与规划** | [`skills/thinking-planning/`](skills/thinking-planning/) | 5 | 需求对齐、方案拷问、思维框架蒸馏与哲学视角顾问 |
| 🔬 **调研、笔记与记忆** | [`skills/research-memory/`](skills/research-memory/) | 5 | 多 Agent 深度调研、单项目/跨项目长期记忆、课程笔记整理 |
| 🎨 **前端与交互设计** | [`skills/frontend-design/`](skills/frontend-design/) | 3 | 高质感网页构建、快速原型验证、UI/UX 设计智能检索 |
| 🛠️ **工程规范与质量治理** | [`skills/engineering-quality/`](skills/engineering-quality/) | 6 | 完整交付契约、PR/发布门禁/范围审查/安全审查、Orca Worktree 协同 |
| 🛡️ **安全研究与代码审计** | [`skills/security-audit/`](skills/security-audit/) | 1 | SRC 漏洞挖掘与大型开源项目白盒 0day 源码审计 |
| 🤖 **桌面与系统自动化** | [`skills/automation/`](skills/automation/) | 1 | 基于 Enhanced Windows-MCP 的零锁死 Windows 桌面自动化 |
| ⚙️ **系统管理与上下文流转** | [`skills/system-workflow/`](skills/system-workflow/) | 4 | 上下文压缩锚点保护、跨会话交接文档、0-Token 本地 Skill 看板、工作区产物标记清理 |
| 🎬 **3D 建模与创意制作** | [`skills/3d-creative/`](skills/3d-creative/) | 1 | 真人 COS 摄影三维空景搭建、硬件光追与 16 区实渲精修、300 PPI 分层与离线审片页交付 |

---

## 🧠 思维与规划 · `thinking-planning`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **align-first** | [`SKILL.md`](skills/thinking-planning/align-first/SKILL.md) | 编码前的结构化需求对齐、方案强门禁审批、偏离诊断与个人偏好双轨演进（5 阶段闭环） |
| **grilling** | [`SKILL.md`](skills/thinking-planning/grilling/SKILL.md) | 以「决策树」方式分轮次持续深度追问，帮助打磨架构设计、产品方案或复杂决策 |
| **grill-me** | [`SKILL.md`](skills/thinking-planning/grill-me/SKILL.md) | `grilling` 的显式快捷触发入口（`/grill-me`），仅由用户手动调用 |
| **huashu-nuwa** (`nuwa-skill`) | [`SKILL.md`](skills/thinking-planning/nuwa-skill/SKILL.md) | 「女娲造人」：输入人名、主题或模糊需求，自动深度调研并提炼心智模型，生成可运行的人物思维 Skill |
| **nietzsche-perspective** | [`SKILL.md`](skills/thinking-planning/nietzsche-perspective/SKILL.md) | 尼采思维操作系统：基于 5 个核心心智模型与 6 条决策启发式，以尼采视角审视问题与决策 |

---

## 🔬 调研、笔记与记忆 · `research-memory`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **deep-research** | [`SKILL.md`](skills/research-memory/deep-research/SKILL.md) | 并行拉起多个子 Agent 进行多角度独立检索、交叉验证与综合报告撰写，适合复杂主题深度调研 |
| **mem** | [`SKILL.md`](skills/research-memory/mem/SKILL.md) | 单项目轻量级长期记忆：在项目根目录维护精简 `MEMORY.md`，按需读取，严格仅在显式调用 `/mem` 时写入 |
| **memory-distill** | [`SKILL.md`](skills/research-memory/memory-distill/SKILL.md) | 配合 `Project_Memory`，以增量 JSON Patch（`memory_commit`）提炼跨对话持久记忆，避免重写整份文件 |
| **memory-cross-project** | [`SKILL.md`](skills/research-memory/memory-cross-project/SKILL.md) | 配合 `Project_Memory`，通过 `memory_link` 按需拉取关联仓库的局部记忆切片，用于跨项目契约对齐 |
| **note** | [`SKILL.md`](skills/research-memory/note/SKILL.md) | 将网课字幕、手写笔记、课件整理为清晰易懂、结构分区的 Markdown 学习笔记 |

---

## 🎨 前端与交互设计 · `frontend-design`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **gemini-frontend-design** | [`SKILL.md`](skills/frontend-design/gemini-frontend-design/SKILL.md) | 从视觉主张、首屏构图、字体排版、色彩层次、定制图像到动效编排，构建高完成度网站与 Web 应用 |
| **prototype** | [`SKILL.md`](skills/frontend-design/prototype/SKILL.md) | 快速构建一次性轻量原型（Throwaway Prototype），用于验证状态模型、交互逻辑或界面方向 |
| **ui-ux-pro-max** | [`SKILL.md`](skills/frontend-design/ui-ux-pro-max/SKILL.md) | 本地可检索 UI/UX 设计智能库：内置 79 种风格、192 套配色、74 组字体搭配、119 条 UX 指南、25 类图表与 22 套技术栈规范 |

---

## 🛠️ 工程规范与质量治理 · `engineering-quality`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **broken** | [`SKILL.md`](skills/engineering-quality/broken/SKILL.md) | 常驻高完整度执行契约，用于压制输出降级、偷换问题、只给骨架或多余免责声明，确保交付完整可执行成果 |
| **criterion-pr-craft** | [`SKILL.md`](skills/engineering-quality/criterion-pr-craft/SKILL.md) | 配合 `Project_Criterion`，严格基于真实 Git diff 与验证证据生成高信噪比 PR / Push 说明 |
| **criterion-release-gate** | [`SKILL.md`](skills/engineering-quality/criterion-release-gate/SKILL.md) | 发布阶段门禁检查：核验远端同步、构建测试、数据迁移与回滚预案 |
| **criterion-scope-review** | [`SKILL.md`](skills/engineering-quality/criterion-scope-review/SKILL.md) | 当改动爆炸半径超出阈值时唤醒，快速分拣核心变更与范围漂移，防止非预期大规模重构混入提交 |
| **criterion-security-audit** | [`SKILL.md`](skills/engineering-quality/criterion-security-audit/SKILL.md) | 针对认证、SQL、加密、支付、CI、迁移等高风险路径变更执行定向、省 Token 的安全审查 |
| **orca-cli** | [`SKILL.md`](skills/engineering-quality/orca-cli/SKILL.md) | 通过 `orca` CLI 操作 Orca 管理的 Worktree、终端、仓库、自动化任务、跨 Agent 通信与内置浏览器 |

---

## 🛡️ 安全研究与代码审计 · `security-audit`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **clown-src** | [`SKILL.md`](skills/security-audit/clown-src/SKILL.md) | SRC 漏洞挖掘与白盒 0day 审计全流程技能包，涵盖 JS 逆向接口发现、越权/注入/逻辑漏洞、WAF 绕过、主流框架源码审计与中文报告编写 |

---

## 🤖 桌面与系统自动化 · `automation`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **windows-computer-use** | [`SKILL.md`](skills/automation/windows-computer-use/SKILL.md) | 基于 Enhanced Windows-MCP v3.1 的高精度零锁死 Windows 桌面操作手册，支持 UIA、词级中文 OCR 与批量动作 |

---

## ⚙️ 系统管理与上下文流转 · `system-workflow`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **context-anchor** | [`SKILL.md`](skills/system-workflow/context-anchor/SKILL.md) | 主动检视、筛选、合并与裁剪关键上下文锚点，确保核心决策、约束与状态在上下文压缩后不丢失 |
| **handoff** | [`SKILL.md`](skills/system-workflow/handoff/SKILL.md) | 将当前会话压缩提炼为结构化交接文档并写入系统临时目录，供新会话或另一位 Agent 无缝接力 |
| **mark** | [`SKILL.md`](skills/system-workflow/mark/SKILL.md) | 极简工作区产物标记与清理（`/mark`、`/mark clear`）：自动在文件夹折叠清单与反向用户白名单间平衡，省 Token 低内存，无 `MARK.md` 时先列候选目录询问确认 |
| **skill-catalog** | [`SKILL.md`](skills/system-workflow/skill-catalog/SKILL.md) | 纯本地 0-Token 全局 Skill 扫描与分类管理器，支持 `sk` 终端秒搜与本地 Web 看板（`127.0.0.1:47891`） |

---

## 🎬 3D 建模与创意制作 · `3d-creative`

| Skill | 文档入口 | 核心用途与适用场景 |
| :--- | :--- | :--- |
| **cos-backplate-lab** | [`SKILL.md`](skills/3d-creative/cos-backplate-lab/SKILL.md) | 一图造境 · COS Backplate Lab：为真人 COS 摄影制作可合成 Blender 三维空景，支持独立盲审、16 区实渲、300 PPI 分层/PSD/EXR、离线交互审片页与可选 UE5 复拍（上游：`1350480356-ops/cosplay-BLender-UE5-Skill`） |

---

## 📂 目录结构

```text
SKILL/
├── README.md                              # 中英双语总览文档（中文优先）
├── scripts/
│   └── install.mjs                        # 零依赖跨端一键安装脚本
└── skills/
    ├── thinking-planning/                 # 🧠 思维与规划 (5)
    │   ├── align-first/
    │   ├── grill-me/
    │   ├── grilling/
    │   ├── nietzsche-perspective/
    │   └── nuwa-skill/
    ├── research-memory/                   # 🔬 调研、笔记与记忆 (5)
    │   ├── deep-research/
    │   ├── mem/
    │   ├── memory-cross-project/
    │   ├── memory-distill/
    │   └── note/
    ├── frontend-design/                   # 🎨 前端与交互设计 (3)
    │   ├── gemini-frontend-design/
    │   ├── prototype/
    │   └── ui-ux-pro-max/
    ├── engineering-quality/               # 🛠️ 工程规范与质量治理 (6)
    │   ├── broken/
    │   ├── criterion-pr-craft/
    │   ├── criterion-release-gate/
    │   ├── criterion-scope-review/
    │   ├── criterion-security-audit/
    │   └── orca-cli/
    ├── security-audit/                    # 🛡️ 安全研究与代码审计 (1)
    │   └── clown-src/
    ├── automation/                        # 🤖 桌面与系统自动化 (1)
    │   └── windows-computer-use/
    ├── system-workflow/                   # ⚙️ 系统管理与上下文流转 (4)
    │   ├── context-anchor/
    │   ├── handoff/
    │   ├── mark/
    │   └── skill-catalog/
    └── 3d-creative/                       # 🎬 3D 建模与创意制作 (1)
        └── cos-backplate-lab/
```

---

## ⚡ 快速安装

### 方式一：使用内置零依赖安装脚本（推荐）

```bash
git clone https://github.com/StarsofDeduce/SKILL.git
cd SKILL

# 查看全部可安装的 Skill
node scripts/install.mjs --list

# 安装指定 Skill 到多个客户端
node scripts/install.mjs mem skill-catalog handoff --target antigravity,claude,codex,agents

# 一键安装全部 26 个 Skill 到 .agents 目录
node scripts/install.mjs --all --target agents
```

支持的 `--target` 目标目录：

| Target | 安装路径 |
| :--- | :--- |
| `antigravity` | `~/.gemini/config/skills` |
| `agy-cli` | `~/.gemini/antigravity-cli/skills` |
| `claude` | `~/.claude/skills` |
| `codex` | `~/.codex/skills` |
| `agents` | `~/.agents/skills` |

### 方式二：手动复制单个 Skill

将任意 Skill 文件夹直接复制到对应客户端的 `skills/` 目录即可，例如：

```bash
cp -r skills/research-memory/mem ~/.claude/skills/mem
```

---

## 📜 致谢与版权声明

本仓库中同时包含个人自研 Skill 与来自开源社区/官方发布的优秀 Skill（如 Google Gemini、`nuwa-skill`、`ui-ux-pro-max` 等）。第三方 Skill 均保留其原有声明或 `LICENSE` 文件，版权归原作者所有。

---

<br />

---

# 🇺🇸 English Documentation

> Looking for the primary Chinese documentation? Scroll back to [🇨🇳 简体中文](#-技能分类总览).

## Overview

**SKILL** is a curated, functionally categorized collection of **26 active AI Agent Skills** used across **Antigravity / T3 Code, AGY CLI, Claude Code, Codex CLI, and `.agents`**. Each skill is self-contained inside `skills/<category>/<skill-name>/` with its own `SKILL.md` and supporting assets.

### Category Overview

| Category | Directory | Count | Focus |
| :--- | :--- | :---: | :--- |
| 🧠 **Thinking & Planning** | [`skills/thinking-planning/`](skills/thinking-planning/) | 5 | Requirement alignment, design interrogation, cognitive-framework distillation |
| 🔬 **Research, Notes & Memory** | [`skills/research-memory/`](skills/research-memory/) | 5 | Multi-agent deep research, single/cross-project working memory, course notes |
| 🎨 **Frontend & UI/UX Design** | [`skills/frontend-design/`](skills/frontend-design/) | 3 | Polished web engineering, throwaway prototyping, searchable UI/UX design system |
| 🛠️ **Engineering & Quality** | [`skills/engineering-quality/`](skills/engineering-quality/) | 6 | Full-delivery execution contract, PR/release/scope/security gates, Orca CLI |
| 🛡️ **Security & Code Audit** | [`skills/security-audit/`](skills/security-audit/) | 1 | SRC vulnerability research & white-box 0day source auditing |
| 🤖 **Desktop Automation** | [`skills/automation/`](skills/automation/) | 1 | Zero-lockout Windows GUI automation via Enhanced Windows-MCP v3.1 |
| ⚙️ **System & Workflow** | [`skills/system-workflow/`](skills/system-workflow/) | 4 | Context compression anchoring, cross-session handoff, 0-token local skill catalog, workspace artifact tracking & cleanup |
| 🎬 **3D & Creative Production** | [`skills/3d-creative/`](skills/3d-creative/) | 1 | Blender/UE5 COS photography backplate scenes, ray-tracing, 16-region review, 300 PPI layered delivery & offline review page |

---

### Full Skill Catalog (English)

#### 🧠 Thinking & Planning (`skills/thinking-planning/`)
- **[`align-first`](skills/thinking-planning/align-first/SKILL.md)** — Structured requirement alignment, hard plan-approval gating, divergence diagnosis without blind rewrites, and dual-track personal preference evolution.
- **[`grilling`](skills/thinking-planning/grilling/SKILL.md)** — Relentless design-tree interview conducted in rounds to stress-test architecture, plans, or decisions.
- **[`grill-me`](skills/thinking-planning/grill-me/SKILL.md)** — Explicit manual slash-command entrypoint (`/grill-me`) invoking `grilling`.
- **[`huashu-nuwa` (`nuwa-skill`)](skills/thinking-planning/nuwa-skill/SKILL.md)** — Deep-research distillation workflow that extracts a thinker's mental models, heuristics, and voice into a runnable persona Skill.
- **[`nietzsche-perspective`](skills/thinking-planning/nietzsche-perspective/SKILL.md)** — Friedrich Nietzsche cognitive operating system (5 core mental models, 6 decision heuristics, and expressive DNA) for critical advisory feedback.

#### 🔬 Research, Notes & Memory (`skills/research-memory/`)
- **[`deep-research`](skills/research-memory/deep-research/SKILL.md)** — Lead-researcher workflow orchestrating parallel subagents for multi-angle investigation and grounded synthesis reports.
- **[`mem`](skills/research-memory/mem/SKILL.md)** — Lightweight single-project `MEMORY.md` at the repo root: read on demand at session start, written strictly on explicit `/mem` invocation.
- **[`memory-distill`](skills/research-memory/memory-distill/SKILL.md)** — Token-efficient incremental JSON patch commits (`memory_commit`) for durable cross-conversation memory in `Project_Memory`.
- **[`memory-cross-project`](skills/research-memory/memory-cross-project/SKILL.md)** — Progressive section slicing (`memory_link`) to fetch targeted context from linked repositories without loading entire `MEMORY.md` files.
- **[`note`](skills/research-memory/note/SKILL.md)** — Transforms lecture transcripts, handwritten notes, and slides into clear, well-structured Markdown study notes.

#### 🎨 Frontend & UI/UX Design (`skills/frontend-design/`)
- **[`gemini-frontend-design`](skills/frontend-design/gemini-frontend-design/SKILL.md)** — End-to-end craftsmanship for websites and web apps covering visual direction, typography, color, imagery, and motion.
- **[`prototype`](skills/frontend-design/prototype/SKILL.md)** — Builds fast throwaway prototypes to validate state models, interaction logic, or visual directions.
- **[`ui-ux-pro-max`](skills/frontend-design/ui-ux-pro-max/SKILL.md)** — Searchable local UI/UX intelligence database with 79 styles, 192 product palettes, 74 font pairings, 119 UX guidelines, 25 chart types, and 22 stack guides.

#### 🛠️ Engineering & Quality (`skills/engineering-quality/`)
- **[`broken`](skills/engineering-quality/broken/SKILL.md)** — Persistent delivery-completeness contract that suppresses downgrading, question substitution, skeletal omissions, and unnecessary hedging.
- **[`criterion-pr-craft`](skills/engineering-quality/criterion-pr-craft/SKILL.md)** — Produces concise, high-signal PR and push descriptions grounded in actual diffs and verification evidence.
- **[`criterion-release-gate`](skills/engineering-quality/criterion-release-gate/SKILL.md)** — Pre-release readiness gate checking remote sync, build/tests, migrations, and rollback preparedness.
- **[`criterion-scope-review`](skills/engineering-quality/criterion-scope-review/SKILL.md)** — Blast-radius triage when change sets exceed scope-drift thresholds to keep commits focused.
- **[`criterion-security-audit`](skills/engineering-quality/criterion-security-audit/SKILL.md)** — Targeted, token-efficient security review triggered on high-risk paths (auth, SQL, crypto, payments, CI, migrations).
- **[`orca-cli`](skills/engineering-quality/orca-cli/SKILL.md)** — Operates Orca-managed worktrees, terminals, repos, automations, inter-agent messaging, and Orca's embedded browser via `orca` CLI.

#### 🛡️ Security & Code Audit (`skills/security-audit/`)
- **[`clown-src`](skills/security-audit/clown-src/SKILL.md)** — Full-workflow SRC vulnerability hunting and white-box 0day auditing toolkit (JS reverse engineering, IDOR/injection/logic testing, WAF bypass, framework code auditing, and reporting).

#### 🤖 Desktop Automation (`skills/automation/`)
- **[`windows-computer-use`](skills/automation/windows-computer-use/SKILL.md)** — High-precision, zero-lockout Windows desktop automation playbook built for Enhanced Windows-MCP v3.1 (UIA, word-level OCR, and batch actions).

#### ⚙️ System & Workflow (`skills/system-workflow/`)
- **[`context-anchor`](skills/system-workflow/context-anchor/SKILL.md)** — Actively inspects, curates, consolidates, and prunes critical context anchors so decisions and constraints survive context compression.
- **[`handoff`](skills/system-workflow/handoff/SKILL.md)** — Compacts the current conversation into a timestamped handoff brief stored in the OS temp directory for seamless continuation by another agent.
- **[`mark`](skills/system-workflow/mark/SKILL.md)** — Ultra-lightweight `MARK.md` workspace tracker & cleaner (`/mark`, `/mark clear`): balances collapsed generated folders with inverted user whitelisting to save tokens and memory, listing candidates for confirmation when no `MARK.md` exists yet.
- **[`skill-catalog`](skills/system-workflow/skill-catalog/SKILL.md)** — Zero-token local skill scanner and manager with instant CLI search (`sk`) and a local Web dashboard (`127.0.0.1:47891`).

#### 🎬 3D & Creative Production (`skills/3d-creative/`)
- **[`cos-backplate-lab`](skills/3d-creative/cos-backplate-lab/SKILL.md)** — COS Backplate Lab: builds editable Blender 3D backplate scenes for real-person cosplay photography with independent blind review, 16-region renders, 300 PPI layered PNG/PSD/EXR delivery, offline interactive review pages, and optional UE5 recasting (upstream: `1350480356-ops/cosplay-BLender-UE5-Skill`).

---

### Quick Install

```bash
git clone https://github.com/StarsofDeduce/SKILL.git
cd SKILL

# List all available skills
node scripts/install.mjs --list

# Install specific skills to one or more targets
node scripts/install.mjs mem skill-catalog handoff --target antigravity,claude,codex,agents

# Install all 26 skills to ~/.agents/skills
node scripts/install.mjs --all --target agents
```

### Credits & Licenses

This repository aggregates both personal custom skills and third-party open-source skills. All third-party skills retain their original authorship notices and license files.
