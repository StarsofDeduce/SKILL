#!/usr/bin/env node
/**
 * Skill Catalog - Multi-agent global skill scanner, classifier, and interactive dashboard generator.
 * Zero external dependencies. Works on Windows, macOS, and Linux with Node 18+.
 */
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { pathToFileURL } from 'node:url';

const HOME = os.homedir();
export const CONFIG_PATH = path.join(HOME, '.agents', 'skill-catalog.json');
const DEFAULT_HTML_OUT = path.join(HOME, '.agents', 'skill-catalog.html');

const DEFAULT_CATEGORIES = [
  { id: 'thinking', label: '思维与规划', color: '--chart-1', fallback: '#3b82f6', desc: '方案拷问、思维框架、决策梳理' },
  { id: 'research', label: '调研与知识', color: '--chart-2', fallback: '#10b981', desc: '深度调研、笔记记忆、文档索引' },
  { id: 'frontend', label: '前端与交互', color: '--chart-3', fallback: '#f59e0b', desc: '网页/UI 设计、交互组件、MCP Apps' },
  { id: 'engineering', label: '工程与质量', color: '--chart-4', fallback: '#8b5cf6', desc: 'PR 审查、发布门禁、Git/Worktree 工程流' },
  { id: 'security', label: '安全与渗透', color: '--chart-5', fallback: '#ef4444', desc: 'SRC 挖掘、代码审计、漏洞测试' },
  { id: 'automation', label: '自动化与编排', color: '--chart-6', fallback: '#06b6d4', desc: '定时任务、多 Agent 工作流、蜂群协作' },
  { id: 'system', label: '配置与系统', color: '--info', fallback: '#6366f1', desc: '定制系统、插件管理、配置迁移、Skill 分类' },
  { id: 'uncategorized', label: '未分类', color: '--muted-foreground', fallback: '#71717a', desc: '待归类的新安装 Skill' },
];

const BUILTIN_RULES = {
  // Exact name -> { category, tags, summary }
  'grill-me': { category: 'thinking', tags: ['面试拷问', '设计审查', '决策树'], summary: '显式触发严格多轮拷问，理清需求与设计盲区（调用 grilling）' },
  'grilling': { category: 'thinking', tags: ['决策树', '需求梳理', '压力测试'], summary: '按决策树前沿分轮追问，给出推荐答案，把方案打磨到无盲区' },
  'huashu-nuwa': { category: 'thinking', tags: ['人物蒸馏', '思维顾问', '造Skill'], summary: '女娲造人：深度调研人物/领域，提炼心智模型并生成人物视角 Skill' },
  'nietzsche-perspective': { category: 'thinking', tags: ['哲学视角', '思维顾问'], summary: '用尼采的 5 个核心心智模型和表达风格分析问题与审视决策' },

  'deep-research': { category: 'research', tags: ['多Agent调研', '报告汇总'], summary: '并发派出多个子代理独立检索、交叉分析并输出深度调研报告' },
  'memory-cross-project': { category: 'research', tags: ['跨项目记忆', '上下文'], summary: '跨项目检索与复用历史工作记忆' },
  'memory-distill': { category: 'research', tags: ['记忆提炼', '总结'], summary: '从长会话中提炼可复用的结构化项目记忆' },
  'note': { category: 'research', tags: ['笔记'], summary: '记录与整理个人笔记' },
  'antigravity-guide': { category: 'research', tags: ['官方文档', '使用手册'], summary: 'Antigravity 全平台（App/IDE/CLI/SDK）速查指南与文档索引' },

  'gemini-frontend-design': { category: 'frontend', tags: ['网页设计', 'UI/UX', '视觉'], summary: '高完成度网站与 Web 应用设计实现（布局、配色、字体、动效）' },
  'ui-ux-pro-max': { category: 'frontend', tags: ['UI/UX', '设计系统'], summary: '专业级 UI/UX 设计与交互规范增强' },
  'generative_ui': { category: 'frontend', tags: ['可视化', 'HTML组件'], summary: '在对话内渲染交互式 HTML 图表、流程图与原型组件' },
  'mcp-app-development': { category: 'frontend', tags: ['MCP Apps', '侧边栏UI'], summary: '开发、打包与调试带交互界面的 Antigravity MCP Apps' },
  'ui-plugin-navigation': { category: 'frontend', tags: ['插件面板', '导航'], summary: '在对话中提供一键打开相关 UI 插件侧边栏的入口' },

  'criterion-pr-craft': { category: 'engineering', tags: ['PR', '代码审查'], summary: '打磨高质量 Pull Request（标题、描述、拆分与变更规范）' },
  'criterion-release-gate': { category: 'engineering', tags: ['发布门禁', 'QA'], summary: '发布前检查门禁与上线质量验证' },
  'criterion-scope-review': { category: 'engineering', tags: ['范围评审', '防蔓延'], summary: '审查改动范围是否聚焦需求，防止无关修改' },
  'criterion-security-audit': { category: 'engineering', tags: ['安全审计', '代码评审'], summary: '面向工程代码变更的安全审查护栏' },
  'orca-cli': { category: 'engineering', tags: ['Worktree', '多Agent', '浏览器'], summary: '通过 orca CLI 操作 worktree、终端、自动化、内置浏览器与跨 Agent 交接' },
  'permissioned-github': { category: 'engineering', tags: ['GitHub', '权限'], summary: 'GitHub 命令权限受限时的授权引导规范' },
  'broken': { category: 'engineering', tags: ['执行契约', '完整交付'], summary: '压制降级、省略与敷衍，要求输出完整可运行实现与精确步骤' },

  'clown-src': { category: 'security', tags: ['SRC', '0day', '渗透', '白盒审计'], summary: 'SRC 漏洞挖掘与白盒代码审计全流程（JS 逆向、越权/注入、WAF 绕过、报告）' },
  'clown-src-6k-skill': { category: 'security', tags: ['SRC', '渗透', 'Claude'], summary: 'SRC 漏洞挖掘与安全测试精简实战版（Claude）' },

  'automation': { category: 'automation', tags: ['定时任务', 'Cron'], summary: '交互式设计和创建后台周期性/定时自动化任务' },
  'run-workflow': { category: 'automation', tags: ['Python编排', '多Agent'], summary: '用 Python 编写多阶段/并发扇出动态 Agent 工作流脚本' },
  'swarm': { category: 'automation', tags: ['蜂群', '多Agent协作'], summary: '启动多 Agent 蜂群通过共享留言板并行攻克大型任务' },
  'swarm_monitor': { category: 'automation', tags: ['蜂群监控', '内部'], summary: '蜂群内部监控员：定时检测停滞并唤醒对应成员' },
  'swarm_narrator': { category: 'automation', tags: ['蜂群播报', '内部'], summary: '蜂群内部播报员：维护总览面板实时状态数据' },
  'swarm_pane': { category: 'automation', tags: ['蜂群UI', '内部'], summary: '蜂群协调者 UI 面板维护规范' },
  'conversations': { category: 'automation', tags: ['会话API', '脚本控制'], summary: '通过 HTTP+JSON 编程化管理本地 Antigravity 会话' },

  'skill-catalog': { category: 'system', tags: ['Skill分类', '检索', '看板'], summary: '扫描本机全平台 Skill，提供分类检索、自定义标签与交互式看板' },
  'agy-customizations': { category: 'system', tags: ['Rules', 'Hooks', 'Plugins', 'MCP'], summary: 'Antigravity 定制系统完整参考（Rules/Skills/Plugins/Hooks/MCP）' },
  'plugin': { category: 'system', tags: ['插件打包', '市场'], summary: '创建、打包与启停 Antigravity 插件套件' },
  'migrate-agent-settings': { category: 'system', tags: ['配置迁移'], summary: '从 Claude/Codex/Cursor/Gemini CLI 一键迁移配置到 Antigravity' },
  'migrate-workflows': { category: 'system', tags: ['迁移', 'Workflow'], summary: '将旧版 Workflow 自动迁移并归档转换为现代 Skill' },
  'align-first': { category: 'thinking', tags: ['计划对齐', '防返工', '插件'], summary: '编码前多轮交互确认需求与计划，避免盲目重写并沉淀跨工具偏好' },
  'compact': { category: 'system', tags: ['上下文压缩', '插件'], summary: '配合 context-anchor 在上下文逼近上限时引导安全压缩交接' },
  'context-anchor': { category: 'system', tags: ['关键锚点', '防遗忘', '插件'], summary: '钉住关键上下文锚点，压缩后自动恢复防丢失' },
  'windows-computer-use': { category: 'automation', tags: ['桌面自动化', 'UIA', '插件'], summary: '基于 Windows-MCP 的高精度桌面窗口操作与 UIA/OCR 自动化流程' },
};

const KEYWORD_HEURISTICS = [
  { category: 'security', regex: /\b(src|pentest|vuln|0day|exploit|waf|xss|sqli|cve|security|audit)\b|漏洞|渗透|越权|审计|安全/i },
  { category: 'frontend', regex: /\b(frontend|ui|ux|css|html|react|vue|tailwind|design|figma|widget|web app)\b|前端|界面|网页|动效|可视化|设计/i },
  { category: 'thinking', regex: /\b(grill|brainstorm|plan|decision|mentor|thinking|framework|interview)\b|思维|决策|拷问|规划|顾问/i },
  { category: 'research', regex: /\b(research|survey|memory|note|docs|guide|wiki|knowledge|summarize)\b|调研|记忆|笔记|文档|指南/i },
  { category: 'automation', regex: /\b(swarm|workflow|cron|schedule|automate|automation|pipeline|batch|daemon)\b|定时|自动化|蜂群|工作流|编排/i },
  { category: 'engineering', regex: /\b(git|pr|pull request|release|test|lint|review|ci|cd|deploy|worktree|docker|k8s|refactor)\b|发布|审查|仓库|工程/i },
  { category: 'system', regex: /\b(plugin|config|migrate|customiz|catalog|mcp|hook|setting)\b|插件|配置|迁移|定制|分类/i },
];

export function loadConfig() {
  if (!fs.existsSync(CONFIG_PATH)) {
    return { version: 1, categories: DEFAULT_CATEGORIES, overrides: {} };
  }
  try {
    const raw = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));
    return {
      version: raw.version || 1,
      categories: Array.isArray(raw.categories) && raw.categories.length ? raw.categories : DEFAULT_CATEGORIES,
      overrides: raw.overrides && typeof raw.overrides === 'object' ? raw.overrides : {},
    };
  } catch {
    return { version: 1, categories: DEFAULT_CATEGORIES, overrides: {} };
  }
}

export function saveConfig(cfg) {
  fs.mkdirSync(path.dirname(CONFIG_PATH), { recursive: true });
  fs.writeFileSync(CONFIG_PATH, JSON.stringify(cfg, null, 2) + '\n', 'utf8');
}

function parseFrontmatter(content) {
  const result = { name: '', description: '', tags: [], category: '', disableModelInvocation: false };
  const match = content.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) return result;
  const yaml = match[1];

  const nameMatch = yaml.match(/^name:\s*(.+)$/m);
  if (nameMatch) result.name = nameMatch[1].trim().replace(/^['"]|['"]$/g, '');

  const catMatch = yaml.match(/^category:\s*(.+)$/m);
  if (catMatch) result.category = catMatch[1].trim().replace(/^['"]|['"]$/g, '');

  const dmiMatch = yaml.match(/^disable-model-invocation:\s*(true|false)/mi);
  if (dmiMatch) result.disableModelInvocation = dmiMatch[1].toLowerCase() === 'true';

  const tagsMatch = yaml.match(/^tags:\s*\[([^\]]*)\]/m);
  if (tagsMatch) {
    result.tags = tagsMatch[1].split(',').map(s => s.trim().replace(/^['"]|['"]$/g, '')).filter(Boolean);
  }

  // Multi-line or single-line description
  const lines = yaml.split(/\r?\n/);
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const m = line.match(/^description:\s*(.*)$/);
    if (m) {
      const rest = m[1].trim();
      if (rest === '>' || rest === '>-' || rest === '|' || rest === '|-') {
        const block = [];
        for (let j = i + 1; j < lines.length; j++) {
          if (/^\s+/.test(lines[j])) block.push(lines[j].trim());
          else if (lines[j].trim() === '') block.push('');
          else break;
        }
        result.description = block.join(' ').replace(/\s+/g, ' ').trim();
      } else {
        const block = [rest.replace(/^['"]|['"]$/g, '')];
        for (let j = i + 1; j < lines.length; j++) {
          if (/^\s+/.test(lines[j])) block.push(lines[j].trim());
          else break;
        }
        result.description = block.join(' ').replace(/\s+/g, ' ').trim();
      }
      break;
    }
  }
  return result;
}

function getScanRoots(cwd) {
  const roots = [
    { id: 'antigravity', label: 'Antigravity/T3', dir: path.join(HOME, '.gemini', 'config', 'skills'), builtin: false, warnJunction: true },
    { id: 'agy-cli', label: 'AGY CLI', dir: path.join(HOME, '.gemini', 'antigravity-cli', 'skills'), builtin: false },
    { id: 'claude', label: 'Claude', dir: path.join(HOME, '.claude', 'skills'), builtin: false },
    { id: 'codex', label: 'Codex', dir: path.join(HOME, '.codex', 'skills'), builtin: false },
    { id: 'agents', label: '.agents', dir: path.join(HOME, '.agents', 'skills'), builtin: false },
  ];

  // Scan Antigravity plugin-bundled skills (~/.gemini/config/plugins/*/skills)
  const agyPluginsRoot = path.join(HOME, '.gemini', 'config', 'plugins');
  if (fs.existsSync(agyPluginsRoot)) {
    try {
      const plugins = fs.readdirSync(agyPluginsRoot, { withFileTypes: true }).filter(d => d.isDirectory());
      for (const pl of plugins) {
        const ps = path.join(agyPluginsRoot, pl.name, 'skills');
        if (fs.existsSync(ps)) {
          roots.push({ id: 'agy-plugin', label: 'AGY 插件', dir: ps, builtin: false });
        }
      }
    } catch { /* ignore */ }
  }

  // Find one Antigravity builtin skills dir under T3 userdata
  const t3AgyRoot = path.join(HOME, '.t3', 'userdata', 'providers', 'antigravity');
  if (fs.existsSync(t3AgyRoot)) {
    try {
      const instances = fs.readdirSync(t3AgyRoot, { withFileTypes: true }).filter(d => d.isDirectory());
      for (const inst of instances) {
        const bi = path.join(t3AgyRoot, inst.name, 'antigravity-acp', 'builtin', 'skills');
        if (fs.existsSync(bi)) {
          roots.push({ id: 'builtin', label: 'AGY 内置', dir: bi, builtin: true });
          break;
        }
      }
    } catch { /* ignore */ }
  }

  if (cwd) {
    for (const rel of ['.gemini/skills', '.agents/skills', '.agent/skills']) {
      const p = path.join(cwd, rel);
      if (fs.existsSync(p)) {
        roots.push({ id: 'workspace', label: '当前项目', dir: p, builtin: false });
      }
    }
  }
  return roots;
}

function classifySkill(name, folder, description, fm, config) {
  const override = config.overrides[name] || config.overrides[folder] || {};
  const known = BUILTIN_RULES[name] || BUILTIN_RULES[folder] || {};

  let category = override.category || fm.category || known.category || '';
  if (!category) {
    const hay = `${name} ${folder} ${description}`;
    for (const rule of KEYWORD_HEURISTICS) {
      if (rule.regex.test(hay)) {
        category = rule.category;
        break;
      }
    }
  }
  if (!category) category = 'uncategorized';

  const tagSet = new Set([
    ...(known.tags || []),
    ...(fm.tags || []),
    ...(override.tags || []),
  ]);

  const summary = override.note || known.summary || description || '（暂无说明，可打开 SKILL.md 查看）';
  return {
    category,
    tags: [...tagSet],
    summary,
    pinned: Boolean(override.pinned),
    hidden: Boolean(override.hidden),
  };
}

export function scanAllSkills(config, cwd) {
  const roots = getScanRoots(cwd);
  const map = new Map();

  for (const root of roots) {
    if (!fs.existsSync(root.dir)) continue;
    let entries;
    try {
      entries = fs.readdirSync(root.dir, { withFileTypes: true });
    } catch {
      continue;
    }

    for (const entry of entries) {
      if (entry.name.startsWith('.')) continue;
      const fullDir = path.join(root.dir, entry.name);
      let isDir = entry.isDirectory();
      let isSymlink = entry.isSymbolicLink();
      if (!isDir && isSymlink) {
        try { isDir = fs.statSync(fullDir).isDirectory(); } catch { isDir = false; }
      }
      if (!isDir) continue;

      const skillMd = path.join(fullDir, 'SKILL.md');
      if (!fs.existsSync(skillMd)) continue;

      let content = '';
      try { content = fs.readFileSync(skillMd, 'utf8'); } catch { continue; }
      const fm = parseFrontmatter(content);
      const canonicalName = fm.name || entry.name;

      // Windows Junction check
      let junctionWarning = false;
      if (root.warnJunction) {
        try {
          const lst = fs.lstatSync(fullDir);
          if (lst.isSymbolicLink()) junctionWarning = true;
        } catch { /* ignore */ }
      }

      if (!map.has(canonicalName)) {
        const meta = classifySkill(canonicalName, entry.name, fm.description, fm, config);
        map.set(canonicalName, {
          name: canonicalName,
          folder: entry.name,
          description: fm.description || '',
          summary: meta.summary,
          category: meta.category,
          tags: meta.tags,
          pinned: meta.pinned,
          hidden: meta.hidden,
          builtin: root.builtin,
          disableModelInvocation: fm.disableModelInvocation,
          sources: [{ id: root.id, label: root.label, path: skillMd, junctionWarning }],
          primaryPath: skillMd,
          junctionWarning,
        });
      } else {
        const existing = map.get(canonicalName);
        if (!existing.sources.some(s => s.id === root.id)) {
          existing.sources.push({ id: root.id, label: root.label, path: skillMd, junctionWarning });
        }
        if (!root.builtin) existing.builtin = false;
        if (junctionWarning) existing.junctionWarning = true;
        if (!existing.description && fm.description) existing.description = fm.description;
      }
    }
  }

  const catOrder = new Map(config.categories.map((c, idx) => [c.id, idx]));
  return [...map.values()]
    .filter(s => !s.hidden)
    .sort((a, b) => {
      if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
      if (a.builtin !== b.builtin) return a.builtin ? 1 : -1;
      const ca = catOrder.has(a.category) ? catOrder.get(a.category) : 99;
      const cb = catOrder.has(b.category) ? catOrder.get(b.category) : 99;
      if (ca !== cb) return ca - cb;
      return a.name.localeCompare(b.name);
    });
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function generateHtml(skills, config, mode = 'inline') {
  const isStandalone = mode === 'standalone';
  const payload = JSON.stringify({
    categories: config.categories,
    skills,
    generatedAt: new Date().toLocaleString('zh-CN', { hour12: false }),
    configPath: CONFIG_PATH,
  }).replace(/<\/script/gi, '<\\/script');

  const standaloneExtraCss = isStandalone
    ? `
    html { background: var(--background, #0f1117); color: var(--foreground, #f4f4f5); }
    html[data-theme="light"] {
      --background: #f8fafc; --foreground: #0f172a; --card: #ffffff;
      --secondary: #f1f5f9; --muted: #e2e8f0; --muted-foreground: #64748b;
      --border: #e2e8f0; --primary: #2563eb; --primary-foreground: #ffffff;
      --accent-surface: rgba(37,99,235,0.10); --warning: #d97706; --warning-surface: rgba(217,119,6,0.12);
    }
    body { max-width: 1120px; margin: 0 auto; padding: 24px 20px 48px; }
    .standalone-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 18px; flex-wrap: wrap; }
    .standalone-title { font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }
    .standalone-sub { font-size: 12px; color: var(--muted-foreground, #a1a1aa); margin-top: 2px; }
    `
    : `
    html, body { background: transparent; margin: 0; padding: 0; }
    `;

  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Skill 分类检索看板</title>
<style>
  :root {
    --r: var(--radius, 10px);
    --fg: var(--foreground, #f4f4f5);
    --fg-muted: var(--muted-foreground, #a1a1aa);
    --bg-card: var(--card, #18181b);
    --bg-sec: var(--secondary, #27272a);
    --bd: var(--border, #2e2e36);
    --pri: var(--primary, #3b82f6);
    --pri-fg: var(--primary-foreground, #ffffff);
    --acc-bg: var(--accent-surface, rgba(59,130,246,0.14));
    --warn: var(--warning, #f59e0b);
    --warn-bg: var(--warning-surface, rgba(245,158,11,0.14));
    --ok: var(--success, #10b981);
    --sans: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif);
    --mono: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);
  }
  * { box-sizing: border-box; }
  body {
    font-family: var(--sans);
    color: var(--fg);
    font-size: 13px;
    line-height: 1.45;
  }
  ${standaloneExtraCss}

  .toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    margin-bottom: 10px;
  }
  .search-wrap {
    position: relative;
    flex: 1 1 200px;
    min-width: 170px;
  }
  .search-icon {
    position: absolute;
    left: 10px;
    top: 50%;
    transform: translateY(-50%);
    color: var(--fg-muted);
    font-size: 13px;
    pointer-events: none;
  }
  .search-input {
    width: 100%;
    padding: 7px 28px 7px 30px;
    border-radius: var(--r);
    border: 1px solid var(--bd);
    background: var(--bg-card);
    color: var(--fg);
    font-size: 13px;
    font-family: var(--sans);
    outline: none;
    transition: border-color .15s;
  }
  .search-input:focus { border-color: var(--pri); }
  .search-clear {
    position: absolute;
    right: 8px;
    top: 50%;
    transform: translateY(-50%);
    border: none;
    background: transparent;
    color: var(--fg-muted);
    cursor: pointer;
    font-size: 14px;
    display: none;
    padding: 2px 4px;
  }
  .seg-group {
    display: inline-flex;
    background: var(--bg-sec);
    border: 1px solid var(--bd);
    border-radius: var(--r);
    padding: 2px;
    gap: 2px;
  }
  .seg-btn {
    border: none;
    background: transparent;
    color: var(--fg-muted);
    font-size: 12px;
    padding: 4px 9px;
    border-radius: calc(var(--r) - 3px);
    cursor: pointer;
    font-family: var(--sans);
    transition: all .15s;
    white-space: nowrap;
  }
  .seg-btn.active {
    background: var(--bg-card);
    color: var(--fg);
    font-weight: 600;
    box-shadow: 0 1px 2px rgba(0,0,0,.15);
  }
  .select-src {
    padding: 6px 10px;
    border-radius: var(--r);
    border: 1px solid var(--bd);
    background: var(--bg-card);
    color: var(--fg);
    font-size: 12px;
    font-family: var(--sans);
    cursor: pointer;
    outline: none;
  }

  .cat-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 12px;
  }
  .cat-chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid var(--bd);
    background: var(--bg-card);
    color: var(--fg);
    font-size: 12px;
    cursor: pointer;
    font-family: var(--sans);
    transition: all .15s;
  }
  .cat-chip:hover { border-color: var(--pri); }
  .cat-chip.active {
    background: var(--pri);
    color: var(--pri-fg);
    border-color: var(--pri);
    font-weight: 600;
  }
  .cat-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    flex-shrink: 0;
  }
  .cat-chip.active .cat-dot { background: currentColor !important; opacity: 0.85; }
  .cat-cnt {
    font-size: 11px;
    opacity: 0.72;
    font-family: var(--mono);
  }

  .status-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12px;
    color: var(--fg-muted);
    margin-bottom: 8px;
    flex-wrap: wrap;
    gap: 6px;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
    gap: 10px;
  }

  .card {
    background: var(--bg-card);
    border: 1px solid var(--bd);
    border-radius: var(--r);
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 7px;
    transition: border-color .15s, transform .12s;
    cursor: pointer;
  }
  .card:hover { border-color: var(--pri); }
  .card.expanded { grid-column: 1 / -1; border-color: var(--pri); }

  .card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .skill-name {
    font-family: var(--mono);
    font-weight: 700;
    font-size: 13px;
    color: var(--fg);
    overflow-wrap: anywhere;
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .pin-star { color: var(--warn); font-size: 12px; }
  .cat-badge {
    font-size: 11px;
    padding: 1px 7px;
    border-radius: 999px;
    background: var(--bg-sec);
    color: var(--fg-muted);
    white-space: nowrap;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
  }

  .skill-desc {
    font-size: 12px;
    color: var(--fg-muted);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 34px;
  }
  .card.expanded .skill-desc {
    -webkit-line-clamp: unset;
    color: var(--fg);
  }

  .tags-row {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }
  .tag-pill {
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 5px;
    background: var(--acc-bg);
    color: var(--fg);
  }

  .card-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    margin-top: auto;
    padding-top: 6px;
    border-top: 1px dashed var(--bd);
  }
  .sources-row {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }
  .src-pill {
    font-size: 10px;
    padding: 1px 5px;
    border-radius: 4px;
    background: var(--bg-sec);
    color: var(--fg-muted);
    font-family: var(--mono);
  }
  .src-pill.warn {
    background: var(--warn-bg);
    color: var(--warn);
  }
  .copy-btn {
    border: 1px solid var(--bd);
    background: var(--bg-sec);
    color: var(--fg);
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 6px;
    cursor: pointer;
    font-family: var(--sans);
    white-space: nowrap;
    flex-shrink: 0;
  }
  .copy-btn:hover { border-color: var(--pri); }
  .copy-btn.copied { border-color: var(--ok); color: var(--ok); }

  .detail-box {
    display: none;
    margin-top: 6px;
    padding: 9px 10px;
    border-radius: 8px;
    background: var(--bg-sec);
    font-size: 12px;
    gap: 6px;
    flex-direction: column;
  }
  .card.expanded .detail-box { display: flex; }
  .detail-line { display: flex; gap: 8px; flex-wrap: wrap; }
  .detail-k { color: var(--fg-muted); min-width: 68px; flex-shrink: 0; }
  .detail-v { font-family: var(--mono); font-size: 11px; word-break: break-all; color: var(--fg); }
  .warn-note {
    font-size: 11px;
    color: var(--warn);
    background: var(--warn-bg);
    padding: 5px 8px;
    border-radius: 6px;
  }

  .empty-state {
    text-align: center;
    padding: 32px 16px;
    color: var(--fg-muted);
    border: 1px dashed var(--bd);
    border-radius: var(--r);
  }
</style>
</head>
<body>
${isStandalone ? `
  <div class="standalone-header">
    <div>
      <div class="standalone-title">Skill 分类检索看板</div>
      <div class="standalone-sub" id="metaSub">扫描中...</div>
    </div>
    <button class="copy-btn" id="themeToggle" style="padding:5px 10px;font-size:12px;">切换明暗</button>
  </div>
` : ''}

  <div class="toolbar">
    <div class="search-wrap">
      <span class="search-icon">⌕</span>
      <input id="searchInput" class="search-input" type="text" placeholder="搜索名称、用途、标签或平台..." autocomplete="off" />
      <button id="clearBtn" class="search-clear" title="清空">×</button>
    </div>

    <div class="seg-group" id="scopeGroup">
      <button class="seg-btn active" data-scope="user">已安装</button>
      <button class="seg-btn" data-scope="all">全部</button>
      <button class="seg-btn" data-scope="builtin">内置</button>
    </div>

    <select id="sourceSelect" class="select-src" title="按工具筛选">
      <option value="all">全部工具</option>
      <option value="antigravity">Antigravity / T3</option>
      <option value="agy-cli">AGY CLI</option>
      <option value="claude">Claude Code</option>
      <option value="codex">Codex</option>
      <option value="agents">通用 .agents</option>
      <option value="builtin">AGY 内置</option>
    </select>
  </div>

  <div class="cat-bar" id="catBar"></div>

  <div class="status-row">
    <span id="statusText"></span>
    <span>点击卡片展开路径与完整说明</span>
  </div>

  <div class="grid" id="skillGrid"></div>

<script>
const DATA = ${payload};
const CAT_MAP = Object.fromEntries(DATA.categories.map(c => [c.id, c]));

let state = {
  query: '',
  scope: 'user', // user | all | builtin
  source: 'all',
  category: 'all',
  expanded: null,
};

function catColor(catId) {
  const c = CAT_MAP[catId];
  return c ? \`var(\${c.color}, \${c.fallback})\` : '#71717a';
}

function catLabel(catId) {
  return (CAT_MAP[catId] && CAT_MAP[catId].label) || catId;
}

function getScopedSkills() {
  return DATA.skills.filter(s => {
    if (state.scope === 'user' && s.builtin) return false;
    if (state.scope === 'builtin' && !s.builtin) return false;
    if (state.source !== 'all' && !s.sources.some(src => src.id === state.source)) return false;
    if (state.query) {
      const q = state.query.toLowerCase();
      const hay = [
        s.name, s.folder, s.summary, s.description,
        catLabel(s.category),
        ...(s.tags || []),
        ...s.sources.map(x => x.label)
      ].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderCategories(scoped) {
  const counts = {};
  for (const s of scoped) counts[s.category] = (counts[s.category] || 0) + 1;

  const bar = document.getElementById('catBar');
  const chips = [
    \`<button class="cat-chip \${state.category === 'all' ? 'active' : ''}" data-cat="all">全部 <span class="cat-cnt">\${scoped.length}</span></button>\`
  ];
  for (const cat of DATA.categories) {
    const cnt = counts[cat.id] || 0;
    if (cnt === 0 && state.category !== cat.id) continue;
    chips.push(\`
      <button class="cat-chip \${state.category === cat.id ? 'active' : ''}" data-cat="\${cat.id}" title="\${cat.desc || ''}">
        <span class="cat-dot" style="background:\${catColor(cat.id)}"></span>
        <span>\${cat.label}</span>
        <span class="cat-cnt">\${cnt}</span>
      </button>
    \`);
  }
  bar.innerHTML = chips.join('');
}

function esc(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function renderGrid() {
  const scoped = getScopedSkills();
  renderCategories(scoped);

  const visible = state.category === 'all'
    ? scoped
    : scoped.filter(s => s.category === state.category);

  document.getElementById('statusText').textContent =
    \`显示 \${visible.length} / \${DATA.skills.length} 个 Skill · 配置文件 ~/.agents/skill-catalog.json\`;

  const grid = document.getElementById('skillGrid');
  if (!visible.length) {
    grid.innerHTML = '<div class="empty-state">没有匹配的 Skill，试试切换范围或清空搜索词。</div>';
    return;
  }

  grid.innerHTML = visible.map(s => {
    const isExp = state.expanded === s.name;
    const invokeCmd = \`/\${s.name}\`;
    const srcHtml = s.sources.map(src =>
      \`<span class="src-pill \${src.junctionWarning ? 'warn' : ''}" title="\${esc(src.path)}\${src.junctionWarning ? ' (Junction 可能被 Antigravity 跳过)' : ''}">\${esc(src.label)}\${src.junctionWarning ? ' ⚠' : ''}</span>\`
    ).join('');
    const tagsHtml = (s.tags || []).slice(0, 4).map(t => \`<span class="tag-pill">\${esc(t)}</span>\`).join('');

    return \`
      <div class="card \${isExp ? 'expanded' : ''}" data-name="\${esc(s.name)}">
        <div class="card-top">
          <div class="skill-name">\${s.pinned ? '<span class="pin-star">★</span>' : ''}\${esc(s.name)}</div>
          <span class="cat-badge">
            <span class="cat-dot" style="background:\${catColor(s.category)}"></span>
            \${esc(catLabel(s.category))}
          </span>
        </div>
        <div class="skill-desc">\${esc(s.summary)}</div>
        \${tagsHtml ? \`<div class="tags-row">\${tagsHtml}</div>\` : ''}
        <div class="detail-box">
          \${s.description && s.description !== s.summary ? \`<div class="detail-line"><span class="detail-k">原始描述</span><span style="color:var(--fg-muted)">\${esc(s.description)}</span></div>\` : ''}
          <div class="detail-line"><span class="detail-k">主文件路径</span><span class="detail-v">\${esc(s.primaryPath)}</span></div>
          <div class="detail-line"><span class="detail-k">改分类命令</span><span class="detail-v">node ~/.agents/skills/skill-catalog/scripts/catalog.mjs tag \${esc(s.name)} --category &lt;分类id&gt;</span></div>
          \${s.junctionWarning ? '<div class="warn-note">⚠ 检测到该 Skill 在 ~/.gemini/config/skills 下是 Junction，Windows 版 Antigravity 可能会跳过；建议改为实体目录复制。</div>' : ''}
        </div>
        <div class="card-foot">
          <div class="sources-row">\${srcHtml}</div>
          <button class="copy-btn" data-copy="\${esc(invokeCmd)}" title="复制标准指令 \${esc(invokeCmd)}">\${esc(invokeCmd)}</button>
        </div>
      </div>
    \`;
  }).join('');
}

document.getElementById('searchInput').addEventListener('input', e => {
  state.query = e.target.value.trim();
  document.getElementById('clearBtn').style.display = state.query ? 'block' : 'none';
  renderGrid();
});
document.getElementById('clearBtn').addEventListener('click', () => {
  const inp = document.getElementById('searchInput');
  inp.value = '';
  state.query = '';
  document.getElementById('clearBtn').style.display = 'none';
  renderGrid();
});
document.getElementById('scopeGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  state.scope = btn.dataset.scope;
  state.category = 'all';
  document.querySelectorAll('#scopeGroup .seg-btn').forEach(b => b.classList.toggle('active', b === btn));
  renderGrid();
});
document.getElementById('sourceSelect').addEventListener('change', e => {
  state.source = e.target.value;
  if (state.source === 'builtin') {
    state.scope = 'builtin';
    document.querySelectorAll('#scopeGroup .seg-btn').forEach(b => b.classList.toggle('active', b.dataset.scope === 'builtin'));
  } else if (state.source !== 'all' && state.scope === 'builtin') {
    state.scope = 'all';
    document.querySelectorAll('#scopeGroup .seg-btn').forEach(b => b.classList.toggle('active', b.dataset.scope === 'all'));
  }
  renderGrid();
});
document.getElementById('catBar').addEventListener('click', e => {
  const chip = e.target.closest('.cat-chip');
  if (!chip) return;
  state.category = chip.dataset.cat;
  renderGrid();
});
document.getElementById('skillGrid').addEventListener('click', e => {
  const copyBtn = e.target.closest('.copy-btn');
  if (copyBtn) {
    e.stopPropagation();
    const txt = copyBtn.dataset.copy;
    let ok = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(() => { ok = true; }).catch(() => {});
      ok = true;
    }
    if (!ok) {
      try {
        const ta = document.createElement('textarea');
        ta.value = txt; ta.style.position = 'fixed'; ta.style.top = '-9999px';
        document.body.appendChild(ta); ta.select();
        ok = document.execCommand('copy');
        document.body.removeChild(ta);
      } catch {}
    }
    const old = copyBtn.textContent;
    copyBtn.textContent = '已复制 ✓';
    copyBtn.classList.add('copied');
    setTimeout(() => { copyBtn.textContent = old; copyBtn.classList.remove('copied'); }, 1200);
    return;
  }
  const card = e.target.closest('.card');
  if (!card) return;
  const name = card.dataset.name;
  state.expanded = state.expanded === name ? null : name;
  renderGrid();
});

const metaSub = document.getElementById('metaSub');
if (metaSub) {
  metaSub.textContent = \`共索引 \${DATA.skills.length} 个 Skill · 更新于 \${DATA.generatedAt}\`;
}
const themeToggle = document.getElementById('themeToggle');
if (themeToggle) {
  themeToggle.addEventListener('click', () => {
    const html = document.documentElement;
    html.dataset.theme = html.dataset.theme === 'light' ? 'dark' : 'light';
  });
}

renderGrid();
</script>
</body>
</html>`;
}

function parseArgs(argv) {
  const pos = [];
  const flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const k = a.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) flags[k] = true;
      else { flags[k] = next; i++; }
    } else {
      pos.push(a);
    }
  }
  return { cmd: pos[0] || 'list', pos: pos.slice(1), flags };
}

function resolveCategoryId(input, categories) {
  if (!input) return '';
  const low = input.trim().toLowerCase();
  const found = categories.find(c => c.id.toLowerCase() === low || c.label.toLowerCase() === low);
  return found ? found.id : input.trim();
}

function main() {
  const { cmd, pos, flags } = parseArgs(process.argv.slice(2));
  const config = loadConfig();

  if (cmd === 'categories') {
    const skills = scanAllSkills(config, flags.cwd);
    const counts = {};
    for (const s of skills) {
      if (!flags['include-builtin'] && s.builtin) continue;
      counts[s.category] = (counts[s.category] || 0) + 1;
    }
    for (const c of config.categories) {
      console.log(`${c.id.padEnd(14)} | ${c.label.padEnd(8)} | ${String(counts[c.id] || 0).padStart(2)} | ${c.desc || ''}`);
    }
    return;
  }

  if (cmd === 'tag') {
    const skillName = pos[0];
    if (!skillName) {
      console.error('Usage: catalog.mjs tag <skill-name> [--category <id|label>] [--tags a,b] [--note "..."] [--pin|--unpin]');
      process.exit(1);
    }
    const cur = config.overrides[skillName] || {};
    if (flags.category) {
      const catId = resolveCategoryId(flags.category, config.categories);
      if (!config.categories.some(c => c.id === catId)) {
        config.categories.push({ id: catId, label: flags.category, color: '--chart-1', fallback: '#3b82f6', desc: '自定义分类' });
      }
      cur.category = catId;
    }
    if (flags.tags) {
      cur.tags = String(flags.tags).split(',').map(s => s.trim()).filter(Boolean);
    }
    if (flags.note !== undefined) cur.note = String(flags.note);
    if (flags.pin) cur.pinned = true;
    if (flags.unpin) cur.pinned = false;
    if (flags.hide) cur.hidden = true;
    if (flags.unhide) cur.hidden = false;

    config.overrides[skillName] = cur;
    saveConfig(config);
    console.log(`Updated "${skillName}" in ${CONFIG_PATH}:`, JSON.stringify(cur));
    return;
  }

  const skills = scanAllSkills(config, flags.cwd);

  if (cmd === 'render') {
    const mode = flags.mode === 'inline' ? 'inline' : 'standalone';
    const outPath = flags.out || (mode === 'inline' ? path.join(HOME, '.agents', 'skill-catalog-inline.html') : DEFAULT_HTML_OUT);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, generateHtml(skills, config, mode), 'utf8');
    console.log(`Rendered (${mode}, ${skills.length} skills) -> ${outPath}`);
    return;
  }

  // list or find
  const query = cmd === 'find' ? pos.join(' ') : (flags.query || '');
  const catFilter = flags.category ? resolveCategoryId(flags.category, config.categories) : '';
  const srcFilter = flags.source || '';
  const includeBuiltin = Boolean(flags['include-builtin'] || flags.all || srcFilter === 'builtin');

  const filtered = skills.filter(s => {
    if (!includeBuiltin && s.builtin && !query) return false;
    if (catFilter && s.category !== catFilter) return false;
    if (srcFilter && !s.sources.some(x => x.id === srcFilter)) return false;
    if (query) {
      const q = query.toLowerCase();
      const catLabel = (config.categories.find(c => c.id === s.category) || {}).label || '';
      const hay = [s.name, s.folder, s.summary, s.description, catLabel, ...s.tags].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (flags.json) {
    console.log(JSON.stringify({ categories: config.categories, skills: filtered }, null, 2));
    return;
  }

  const catMap = Object.fromEntries(config.categories.map(c => [c.id, c.label]));
  const grouped = new Map();
  for (const s of filtered) {
    if (!grouped.has(s.category)) grouped.set(s.category, []);
    grouped.get(s.category).push(s);
  }
  if (!filtered.length) {
    console.log('未找到匹配的 Skill。');
    return;
  }
  for (const [catId, list] of grouped.entries()) {
    console.log(`\n## ${catMap[catId] || catId} (${list.length})`);
    for (const s of list) {
      const srcs = s.sources.map(x => x.label + (x.junctionWarning ? '⚠' : '')).join(', ');
      const pin = s.pinned ? '★ ' : '';
      console.log(`- ${pin}${s.name} [${srcs}] — ${s.summary}`);
    }
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main();
}
