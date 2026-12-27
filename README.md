<div align="center">

# SKILL — 个人 AI Agent 技能库

**按 8 大功能域分类、开箱即用的跨端 AI Agent Skills 精选集合（26 个技能）**

<sub>覆盖 Antigravity / T3 Code · AGY CLI · Claude Code · Codex CLI · `.agents` · 零依赖一键安装</sub>

<p>
  <strong>简体中文</strong>
  &nbsp;·&nbsp;
  <a href="./README.en.md">English</a>
  &nbsp;·&nbsp;
  <a href="./README.ja.md">日本語</a>
  &nbsp;·&nbsp;
  <a href="./README.fr.md">Français</a>
</p>

<p>
  <a href="#技能分类总览">分类总览</a>
  &nbsp;·&nbsp;
  <a href="#完整技能清单">完整清单</a>
  &nbsp;·&nbsp;
  <a href="#快速安装">快速安装</a>
  &nbsp;·&nbsp;
  <a href="#目录结构">目录结构</a>
  &nbsp;·&nbsp;
  <a href="#致谢与版权声明">版权声明</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Skills-26-1267b5?style=flat-square" alt="Skills: 26">
  <img src="https://img.shields.io/badge/Categories-8-10b981?style=flat-square" alt="Categories: 8">
  <img src="https://img.shields.io/badge/Clients-Antigravity%20%7C%20Claude%20%7C%20Codex-8b5cf6?style=flat-square" alt="Clients">
  <img src="https://img.shields.io/badge/Installer-Zero--Dep%20Node.js-2782d5?style=flat-square" alt="Zero-Dep Installer">
</p>

</div>

---

## 简介

本仓库收录并整理了日常在 **Antigravity / T3 Code、AGY CLI、Claude Code、Codex CLI 与 `.agents`** 中高频使用的 **26 个全局 Skill**，按实际工程场景划分为 **8 大功能域**，方便跨设备同步、按需安装与团队复用。

> [!NOTE]
> 本仓库仅收录实际在用的第三方与自研 Skill，不包含宿主工具自带的内置 Skill，并已清理嵌套 `.git` 与超大宣传视频素材以保持仓库轻量。

---

## 技能分类总览

| 功能域 | 目录 | 数量 | 核心用途 |
| :--- | :--- | :---: | :--- |
| **思维与规划** | [`skills/thinking-planning/`](./skills/thinking-planning/) | 5 | 需求对齐、方案拷问、思维框架蒸馏与哲学视角顾问 |
| **调研、笔记与记忆** | [`skills/research-memory/`](./skills/research-memory/) | 5 | 多 Agent 深度调研、单项目/跨项目长期记忆、课程笔记整理 |
| **前端与交互设计** | [`skills/frontend-design/`](./skills/frontend-design/) | 3 | 高质感网页构建、快速原型验证、UI/UX 设计智能检索 |
| **工程规范与质量治理** | [`skills/engineering-quality/`](./skills/engineering-quality/) | 6 | 完整交付契约、PR/发布门禁/范围/安全审查、Orca Worktree 协同 |
| **安全研究与代码审计** | [`skills/security-audit/`](./skills/security-audit/) | 1 | SRC 漏洞挖掘与大型开源项目白盒 0day 源码审计 |
| **桌面与系统自动化** | [`skills/automation/`](./skills/automation/) | 1 | 基于 Enhanced Windows-MCP 的零锁死 Windows 桌面自动化 |
| **系统管理与上下文流转** | [`skills/system-workflow/`](./skills/system-workflow/) | 4 | 上下文压缩锚点保护、跨会话交接、0-Token 本地 Skill 看板、工作区产物清理 |
| **3D 建模与创意制作** | [`skills/3d-creative/`](./skills/3d-creative/) | 1 | 真人 COS 摄影三维空景搭建、硬件光追 16 区实渲、300 PPI 分层与审片页交付 |

---

## 完整技能清单

### 思维与规划 · `thinking-planning`

| Skill | 入口 | 核心用途与适用场景 |
| :--- | :---: | :--- |
| **align-first** | [`SKILL.md`](./skills/thinking-planning/align-first/SKILL.md) | 编码前的结构化需求对齐、方案强门禁审批、偏离诊断与个人偏好双轨演进（5 阶段闭环） |
| **grilling** | [`SKILL.md`](./skills/thinking-planning/grilling/SKILL.md) | 以「决策树」方式分轮次持续深度追问，打磨架构设计、产品方案或复杂决策 |
| **grill-me** | [`SKILL.md`](./skills/thinking-planning/grill-me/SKILL.md) | `grilling` 的显式快捷触发入口（`/grill-me`），仅由用户手动调用 |
| **huashu-nuwa** (`nuwa-skill`) | [`SKILL.md`](./skills/thinking-planning/nuwa-skill/SKILL.md) | 「女娲造人」：输入人名、主题或模糊需求，自动深度调研并提炼心智模型，生成可运行的人物思维 Skill |
| **nietzsche-perspective** | [`SKILL.md`](./skills/thinking-planning/nietzsche-perspective/SKILL.md) | 尼采思维操作系统：基于 5 个核心心智模型与 6 条决策启发式，以尼采视角审视问题与决策 |

### 调研、笔记与记忆 · `research-memory`

| Skill | 入口 | 核心用途与适用场景 |
| :--- | :---: | :--- |
| **deep-research** | [`SKILL.md`](./skills/research-memory/deep-research/SKILL.md) | 并行拉起多个子 Agent 进行多角度独立检索、交叉验证与综合报告撰写 |
| **mem** | [`SKILL.md`](./skills/research-memory/mem/SKILL.md) | 单项目轻量级长期记忆：维护根目录精简 `MEMORY.md`，按需读取，仅在显式调用 `/mem` 时写入 |
| **memory-distill** | [`SKILL.md`](./skills/research-memory/memory-distill/SKILL.md) | 配合 `Project_Memory`，以增量 JSON Patch（`memory_commit`）提炼跨对话持久记忆 |
| **memory-cross-project** | [`SKILL.md`](./skills/research-memory/memory-cross-project/SKILL.md) | 配合 `Project_Memory`，通过 `memory_link` 按需拉取关联仓库的局部记忆切片 |
| **note** | [`SKILL.md`](./skills/research-memory/note/SKILL.md) | 将网课字幕、手写笔记、课件整理为清晰易懂、结构分区的 Markdown 学习笔记 |

### 前端与交互设计 · `frontend-design`

| Skill | 入口 | 核心用途与适用场景 |
| :--- | :---: | :--- |
| **gemini-frontend-design** | [`SKILL.md`](./skills/frontend-design/gemini-frontend-design/SKILL.md) | 从视觉主张、首屏构图、字体排版、色彩层次、定制图像到动效编排，构建高完成度网站与 Web 应用 |
| **prototype** | [`SKILL.md`](./skills/frontend-design/prototype/SKILL.md) | 快速构建一次性轻量原型（Throwaway Prototype），验证状态模型、交互逻辑或界面方向 |
| **ui-ux-pro-max** | [`SKILL.md`](./skills/frontend-design/ui-ux-pro-max/SKILL.md) | 本地可检索 UI/UX 设计智能库：内置 79 种风格、192 套配色、74 组字体搭配、119 条 UX 指南、25 类图表与 22 套技术栈规范 |

### 工程规范与质量治理 · `engineering-quality`

| Skill | 入口 | 核心用途与适用场景 |
| :--- | :---: | :--- |
| **broken** | [`SKILL.md`](./skills/engineering-quality/broken/SKILL.md) | 常驻高完整度执行契约，压制输出降级、偷换问题与骨架省略，确保交付完整可执行成果 |
| **criterion-pr-craft** | [`SKILL.md`](./skills/engineering-quality/criterion-pr-craft/SKILL.md) | 配合 `Project_Criterion`，基于真实 Git diff 与验证证据生成高信噪比 PR / Push 说明 |
| **criterion-release-gate** | [`SKILL.md`](./skills/engineering-quality/criterion-release-gate/SKILL.md) | 发布阶段门禁检查：核验远端同步、构建测试、数据迁移与回滚预案 |
| **criterion-scope-review** | [`SKILL.md`](./skills/engineering-quality/criterion-scope-review/SKILL.md) | 改动爆炸半径超阈值时唤醒，快速分拣核心变更与范围漂移 |
| **criterion-security-audit** | [`SKILL.md`](./skills/engineering-quality/criterion-security-audit/SKILL.md) | 针对认证、SQL、加密、支付、CI、迁移等高风险路径变更执行定向省 Token 安全审查 |
| **orca-cli** | [`SKILL.md`](./skills/engineering-quality/orca-cli/SKILL.md) | 通过 `orca` CLI 操作 Orca 管理的 Worktree、终端、仓库、自动化任务、跨 Agent 通信与内置浏览器 |

### 安全、自动化、系统流转与 3D 创意

| 功能域 | Skill | 入口 | 核心用途与适用场景 |
| :--- | :--- | :---: | :--- |
| `security-audit` | **clown-src** | [`SKILL.md`](./skills/security-audit/clown-src/SKILL.md) | SRC 漏洞挖掘与白盒 0day 审计全流程：JS 逆向、越权/注入/逻辑漏洞、WAF 绕过与主流框架源码审计 |
| `automation` | **windows-computer-use** | [`SKILL.md`](./skills/automation/windows-computer-use/SKILL.md) | 基于 Enhanced Windows-MCP v3.1 的零锁死 Windows 桌面操作手册，支持 UIA、词级中文 OCR 与批量动作 |
| `system-workflow` | **context-anchor** | [`SKILL.md`](./skills/system-workflow/context-anchor/SKILL.md) | 主动检视、筛选与裁剪关键上下文锚点，防止核心决策与约束在压缩后丢失 |
| `system-workflow` | **handoff** | [`SKILL.md`](./skills/system-workflow/handoff/SKILL.md) | 将当前会话压缩提炼为结构化交接文档写入系统临时目录，供新会话或另一位 Agent 无缝接力 |
| `system-workflow` | **mark** | [`SKILL.md`](./skills/system-workflow/mark/SKILL.md) | 极简工作区产物标记与清理（`/mark`、`/mark clear`），自动在文件夹折叠清单与反向用户白名单间平衡 |
| `system-workflow` | **skill-catalog** | [`SKILL.md`](./skills/system-workflow/skill-catalog/SKILL.md) | 纯本地 0-Token 全局 Skill 扫描与分类管理器，支持 `sk` 终端秒搜与本地 Web 看板（`127.0.0.1:47891`） |
| `3d-creative` | **cos-backplate-lab** | [`SKILL.md`](./skills/3d-creative/cos-backplate-lab/SKILL.md) | 一图造境 · COS Backplate Lab：为真人 COS 摄影制作可合成 Blender 三维空景、16 区实渲、300 PPI 分层与离线审片页 |

---

## 快速安装

### 方式一：内置零依赖安装脚本（推荐）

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

| Target | 安装路径 |
| :--- | :--- |
| `antigravity` | `~/.gemini/config/skills` |
| `agy-cli` | `~/.gemini/antigravity-cli/skills` |
| `claude` | `~/.claude/skills` |
| `codex` | `~/.codex/skills` |
| `agents` | `~/.agents/skills` |

### 方式二：手动复制单个 Skill

将任意 Skill 文件夹直接复制到对应客户端的 `skills/` 目录即可：

```bash
cp -r skills/research-memory/mem ~/.claude/skills/mem
```

---

## 目录结构

<details>
<summary><strong>展开完整目录树</strong></summary>

```text
SKILL/
├── README.md                              # 简体中文文档（主文档）
├── README.en.md                           # English Documentation
├── README.ja.md                           # 日本語ドキュメント
├── README.fr.md                           # Documentation française
├── scripts/
│   └── install.mjs                        # 零依赖跨端一键安装脚本
└── skills/
    ├── thinking-planning/                 # 思维与规划 (5)
    ├── research-memory/                   # 调研、笔记与记忆 (5)
    ├── frontend-design/                   # 前端与交互设计 (3)
    ├── engineering-quality/               # 工程规范与质量治理 (6)
    ├── security-audit/                    # 安全研究与代码审计 (1)
    ├── automation/                        # 桌面与系统自动化 (1)
    ├── system-workflow/                   # 系统管理与上下文流转 (4)
    └── 3d-creative/                       # 3D 建模与创意制作 (1)
```

</details>

---

## 致谢与版权声明

本仓库同时包含个人自研 Skill 与来自开源社区/官方发布的优秀 Skill（如 Google Gemini、`nuwa-skill`、`ui-ux-pro-max`、`cosplay-BLender-UE5-Skill` 等）。所有第三方 Skill 均保留其原有署名与 `LICENSE` 文件，版权归原作者所有。
