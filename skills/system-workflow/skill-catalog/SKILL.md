---
name: skill-catalog
description: >-
  扫描、分类、搜索和管理本机所有全局 Skill（Antigravity/T3 Code、AGY 插件、AGY CLI、Claude Code、Codex、.agents 及内置 Skill），
  支持 0-Token 纯本地秒开 Web 管理器（sk 命令 / 127.0.0.1:47891）、终端快速检索和自定义分类/标签/置顶。
  触发词：「skill分类」「查看skill」「找skill」「有哪些skill」「skill看板」「给skill分类」「skill目录」「classify skills」。
---

# Skill Catalog（纯本地 0-Token Skill 分类管理器）

> 优先推荐用户直接使用纯本地快捷方式（**0 Token、0.2 秒秒开**）：
> - `Win + R` 输入 `sk` 回车，或在终端输入 `sk` → 打开本地交互管理器 `http://127.0.0.1:47891`
> - 终端输入 `sk <关键词>` → 0.05 秒直接搜索

## 在对话中被调用时的快速流程（尽量省步数、省时间）

1. 如果用户只是要「查看/打开看板」：
   - 直接执行 `node "$env:USERPROFILE\.agents\skills\skill-catalog\scripts\launch.mjs"` 唤起本地浏览器看板（`http://127.0.0.1:47891`），一并输出精简分类结果。
2. 如果用户要「按关键词找 skill」：
   - 执行 `sk <关键词>` 直接返回结果。
3. 如果用户要「修改分类/标签/置顶」：
   - 执行 `sk tag <skill名> --category <分类> --tags "a,b" --pin`（持久化到 `~/.agents/skill-catalog.json`）。
