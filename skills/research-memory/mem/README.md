# mem — 单项目轻量级长期记忆 Skill

参考 `Project_Memory` 的核心思路与 `handoff` Skill 的极简格式，剥离复杂的 Hook / MCP / 跨项目架构，专注于**单项目、轻便、触发边界严格可控**的长期工作记忆。

## 触发边界设计

| 场景 | 行为 | 说明 |
| :--- | :--- | :--- |
| `/mem` 或 `/mem <重点备注>` | **创建 / 增量更新 `<项目根>/MEMORY.md`** | **写入严格仅在显式调用 `/mem` 时触发**，对话结束不自动写、普通对话不误触发 |
| `/mem load` 或 `/mem read` | **读取 `MEMORY.md` 并简述状态** | 核对分支与文件现状后给出当前焦点与下一步 |
| 新对话继续项目工作 | **允许按需读取 `MEMORY.md`** | 当项目根目录已有 `MEMORY.md` 时按需加载 |
| 任意消息含 `/memoff` 或 `/mem off` | **完全跳过读取 `MEMORY.md`** | 当前对话 0 记忆读取，不受历史上下文干扰 |
| `/mem track` | **取消本地 exclude 并写入** | 若希望 `MEMORY.md` 随 Git 仓库提交共享时使用 |

## `MEMORY.md` 特点

- **默认 Git 零污染**：在 Git 仓库首次创建时自动把 `/MEMORY.md` 写入 `.git/info/exclude`（兼容 Git worktree），不污染 `git status` 与团队提交。
- **精简控长（~60–80 行内）**：只保留 `Focus`、`Map`、`Decisions & Pitfalls`、`Next`、`Recent`（最近 3–5 条），就地合并与淘汰过期条目，引用路径/Commit 而不复制正文，自动脱敏密钥。
- **新鲜度提示**：开头记录更新时间与分支，提醒每次行动前先核对实时代码与 Git 状态。

## 安装与同步到本机全客户端

运行一次即可将 `SKILL.md` 与 `agents/openai.yaml` 以真实文件（避免 Windows Junction 问题）同步到 `.agents`、Claude Code、Codex、Antigravity 与 T3 Code：

```bash
node install.mjs
```

检查安装状态：

```bash
node install.mjs --check
```
