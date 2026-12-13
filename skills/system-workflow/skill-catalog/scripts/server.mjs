#!/usr/bin/env node
/**
 * Local zero-token Skill Catalog Web App Server (127.0.0.1:47891).
 * Live-scans all global skill folders on every refresh and lets you edit categories/tags/pins in the UI.
 */
import http from 'node:http';
import fs from 'node:fs';
import { execFile } from 'node:child_process';
import { loadConfig, saveConfig, scanAllSkills, CONFIG_PATH } from './catalog.mjs';

const HOST = '127.0.0.1';
const PORT = Number(process.env.SKILL_CATALOG_PORT || 47891);

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', chunk => {
      data += chunk;
      if (data.length > 512 * 1024) {
        reject(new Error('Body too large'));
        req.destroy();
      }
    });
    req.on('end', () => {
      if (!data) return resolve({});
      try { resolve(JSON.parse(data)); }
      catch { reject(new Error('Invalid JSON')); }
    });
    req.on('error', reject);
  });
}

function getAllowedSkillPaths() {
  const cfg = loadConfig();
  const skills = scanAllSkills(cfg);
  const allowed = new Set();
  for (const s of skills) {
    allowed.add(s.primaryPath);
    for (const src of s.sources) allowed.add(src.path);
  }
  return allowed;
}

const APP_HTML = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Skill 分类管理器 (本地 0 Token)</title>
<style>
  :root {
    --bg: #0f1117;
    --bg-card: #161822;
    --bg-sec: #202331;
    --bg-hover: #262a3b;
    --fg: #f4f4f5;
    --fg-muted: #9ca3af;
    --bd: #2a2e3f;
    --pri: #3b82f6;
    --pri-fg: #ffffff;
    --acc-bg: rgba(59, 130, 246, 0.14);
    --warn: #f59e0b;
    --warn-bg: rgba(245, 158, 11, 0.14);
    --ok: #10b981;
    --danger: #ef4444;
    --r: 10px;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }
  html[data-theme="light"] {
    --bg: #f6f8fb;
    --bg-card: #ffffff;
    --bg-sec: #f1f5f9;
    --bg-hover: #e2e8f0;
    --fg: #0f172a;
    --fg-muted: #64748b;
    --bd: #e2e8f0;
    --pri: #2563eb;
    --pri-fg: #ffffff;
    --acc-bg: rgba(37, 99, 235, 0.10);
    --warn: #d97706;
    --warn-bg: rgba(217, 119, 6, 0.12);
    --ok: #059669;
    --danger: #dc2626;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--fg);
    font-family: var(--sans);
    font-size: 13px;
    line-height: 1.5;
  }
  .wrap {
    max-width: 1180px;
    margin: 0 auto;
    padding: 20px 20px 56px;
  }
  .header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 16px;
    flex-wrap: wrap;
  }
  .title-row { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
  .title { font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }
  .badge-local {
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.14);
    color: var(--ok);
    font-weight: 600;
  }
  .sub { font-size: 12px; color: var(--fg-muted); margin-top: 2px; }
  .header-actions { display: flex; gap: 8px; align-items: center; }

  .btn {
    border: 1px solid var(--bd);
    background: var(--bg-card);
    color: var(--fg);
    font-size: 12px;
    padding: 6px 11px;
    border-radius: 8px;
    cursor: pointer;
    font-family: var(--sans);
    display: inline-flex;
    align-items: center;
    gap: 5px;
    transition: border-color .15s, background .15s;
    white-space: nowrap;
  }
  .btn:hover { border-color: var(--pri); background: var(--bg-sec); }
  .btn-primary { background: var(--pri); border-color: var(--pri); color: var(--pri-fg); font-weight: 600; }
  .btn-primary:hover { filter: brightness(1.08); background: var(--pri); }
  .btn-sm { padding: 3px 8px; font-size: 11px; border-radius: 6px; }
  .btn.copied { border-color: var(--ok); color: var(--ok); }

  .toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    margin-bottom: 12px;
  }
  .search-wrap { position: relative; flex: 1 1 260px; min-width: 200px; }
  .search-icon {
    position: absolute; left: 11px; top: 50%; transform: translateY(-50%);
    color: var(--fg-muted); font-size: 14px; pointer-events: none;
  }
  .search-input {
    width: 100%;
    padding: 8px 32px 8px 32px;
    border-radius: var(--r);
    border: 1px solid var(--bd);
    background: var(--bg-card);
    color: var(--fg);
    font-size: 13px;
    font-family: var(--sans);
    outline: none;
  }
  .search-input:focus { border-color: var(--pri); }
  .search-clear {
    position: absolute; right: 8px; top: 50%; transform: translateY(-50%);
    border: none; background: transparent; color: var(--fg-muted);
    cursor: pointer; font-size: 15px; display: none; padding: 2px 5px;
  }
  .seg-group {
    display: inline-flex; background: var(--bg-sec); border: 1px solid var(--bd);
    border-radius: var(--r); padding: 2px; gap: 2px;
  }
  .seg-btn {
    border: none; background: transparent; color: var(--fg-muted); font-size: 12px;
    padding: 5px 10px; border-radius: 7px; cursor: pointer; font-family: var(--sans);
  }
  .seg-btn.active { background: var(--bg-card); color: var(--fg); font-weight: 600; }
  .select-src {
    padding: 7px 10px; border-radius: var(--r); border: 1px solid var(--bd);
    background: var(--bg-card); color: var(--fg); font-size: 12px;
    font-family: var(--sans); cursor: pointer; outline: none;
  }

  .cat-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; align-items: center; }
  .cat-chip {
    display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px;
    border-radius: 999px; border: 1px solid var(--bd); background: var(--bg-card);
    color: var(--fg); font-size: 12px; cursor: pointer; font-family: var(--sans);
  }
  .cat-chip:hover { border-color: var(--pri); }
  .cat-chip.active { background: var(--pri); color: var(--pri-fg); border-color: var(--pri); font-weight: 600; }
  .cat-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
  .cat-chip.active .cat-dot { background: currentColor !important; opacity: 0.85; }
  .cat-cnt { font-size: 11px; opacity: 0.72; font-family: var(--mono); }
  .cat-add { border-style: dashed; color: var(--fg-muted); }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
    gap: 12px;
  }
  .card {
    background: var(--bg-card);
    border: 1px solid var(--bd);
    border-radius: var(--r);
    padding: 13px 15px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    transition: border-color .15s;
  }
  .card:hover { border-color: var(--pri); }
  .card-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .name-wrap { display: flex; align-items: center; gap: 6px; min-width: 0; }
  .pin-btn {
    border: none; background: transparent; cursor: pointer; padding: 0;
    font-size: 14px; color: var(--fg-muted); line-height: 1;
  }
  .pin-btn.pinned { color: var(--warn); }
  .skill-name {
    font-family: var(--mono); font-weight: 700; font-size: 13.5px; color: var(--fg);
    overflow-wrap: anywhere;
  }
  .cat-badge {
    font-size: 11px; padding: 2px 8px; border-radius: 999px;
    background: var(--bg-sec); color: var(--fg-muted);
    display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; flex-shrink: 0;
  }
  .skill-desc {
    font-size: 12.5px; color: var(--fg-muted);
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
    overflow: hidden; min-height: 36px;
  }
  .tags-row { display: flex; flex-wrap: wrap; gap: 4px; }
  .tag-pill {
    font-size: 11px; padding: 1px 7px; border-radius: 5px;
    background: var(--acc-bg); color: var(--fg);
  }
  .sources-row { display: flex; flex-wrap: wrap; gap: 4px; }
  .src-pill {
    font-size: 10.5px; padding: 1px 6px; border-radius: 4px;
    background: var(--bg-sec); color: var(--fg-muted); font-family: var(--mono);
  }
  .src-pill.warn { background: var(--warn-bg); color: var(--warn); }
  .card-foot {
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
    margin-top: auto; padding-top: 8px; border-top: 1px dashed var(--bd); flex-wrap: wrap;
  }
  .card-btns { display: flex; gap: 5px; flex-wrap: wrap; }

  .empty {
    text-align: center; padding: 48px 16px; color: var(--fg-muted);
    border: 1px dashed var(--bd); border-radius: var(--r);
  }

  /* Modal */
  .modal-bg {
    position: fixed; inset: 0; background: rgba(0,0,0,0.58);
    display: none; align-items: center; justify-content: center; padding: 16px; z-index: 50;
  }
  .modal-bg.open { display: flex; }
  .modal {
    width: 100%; max-width: 560px; max-height: 85vh; overflow: auto;
    background: var(--bg-card); border: 1px solid var(--bd); border-radius: 12px;
    padding: 18px 20px; display: flex; flex-direction: column; gap: 12px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.4);
  }
  .modal.wide { max-width: 780px; }
  .modal-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .modal-title { font-size: 15px; font-weight: 700; }
  .field { display: flex; flex-direction: column; gap: 5px; }
  .field label { font-size: 12px; color: var(--fg-muted); font-weight: 600; }
  .field input, .field select, .field textarea {
    padding: 8px 10px; border-radius: 8px; border: 1px solid var(--bd);
    background: var(--bg); color: var(--fg); font-size: 13px; font-family: var(--sans);
    outline: none;
  }
  .field input:focus, .field select:focus, .field textarea:focus { border-color: var(--pri); }
  .modal-foot { display: flex; justify-content: flex-end; gap: 8px; margin-top: 4px; }
  .md-pre {
    margin: 0; padding: 12px; border-radius: 8px; background: var(--bg);
    border: 1px solid var(--bd); font-family: var(--mono); font-size: 12px;
    white-space: pre-wrap; word-break: break-word; max-height: 60vh; overflow: auto;
    line-height: 1.55;
  }
  .toast {
    position: fixed; bottom: 20px; right: 20px; background: var(--bg-card);
    border: 1px solid var(--ok); color: var(--fg); padding: 8px 14px;
    border-radius: 8px; font-size: 12px; opacity: 0; pointer-events: none;
    transition: opacity .2s; z-index: 80;
  }
  .toast.show { opacity: 1; }
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div>
      <div class="title-row">
        <span class="title">Skill 分类管理器</span>
        <span class="badge-local">纯本地 · 0 Token</span>
      </div>
      <div class="sub" id="metaSub">正在扫描本地 Skill 目录...</div>
    </div>
    <div class="header-actions">
      <button class="btn" id="refreshBtn" title="重新扫描磁盘所有 Skill 目录">↻ 重新扫描</button>
      <button class="btn" id="themeBtn">◐ 明暗</button>
    </div>
  </div>

  <div class="toolbar">
    <div class="search-wrap">
      <span class="search-icon">⌕</span>
      <input id="searchInput" class="search-input" type="text" placeholder="按 / 聚焦搜索：名称、用途、标签、平台..." autocomplete="off" />
      <button id="clearBtn" class="search-clear" title="清空">×</button>
    </div>

    <div class="seg-group" id="scopeGroup">
      <button class="seg-btn active" data-scope="user">已安装</button>
      <button class="seg-btn" data-scope="all">全部</button>
      <button class="seg-btn" data-scope="builtin">内置</button>
    </div>

    <select id="sourceSelect" class="select-src">
      <option value="all">全部工具</option>
      <option value="antigravity">Antigravity / T3</option>
      <option value="agy-plugin">AGY 插件</option>
      <option value="agy-cli">AGY CLI</option>
      <option value="claude">Claude Code</option>
      <option value="codex">Codex</option>
      <option value="agents">通用 .agents</option>
      <option value="builtin">AGY 内置</option>
    </select>
  </div>

  <div class="cat-bar" id="catBar"></div>
  <div class="grid" id="skillGrid"></div>
</div>

<!-- Edit Skill Modal -->
<div class="modal-bg" id="editModal">
  <div class="modal">
    <div class="modal-head">
      <span class="modal-title" id="editTitle">编辑 Skill 分类</span>
      <button class="btn btn-sm" onclick="closeModals()">✕</button>
    </div>
    <input type="hidden" id="editSkillName" />
    <div class="field">
      <label>所属分类</label>
      <select id="editCategory"></select>
    </div>
    <div class="field">
      <label>标签（英文逗号分隔）</label>
      <input id="editTags" type="text" placeholder="例如：前端, 设计, 高频" />
    </div>
    <div class="field">
      <label>自定义简介（留空恢复默认）</label>
      <textarea id="editNote" rows="3" placeholder="用一句话写清楚什么时候用它"></textarea>
    </div>
    <div class="modal-foot">
      <button class="btn" onclick="closeModals()">取消</button>
      <button class="btn btn-primary" id="saveEditBtn">保存</button>
    </div>
  </div>
</div>

<!-- New Category Modal -->
<div class="modal-bg" id="catModal">
  <div class="modal">
    <div class="modal-head">
      <span class="modal-title">新建分类</span>
      <button class="btn btn-sm" onclick="closeModals()">✕</button>
    </div>
    <div class="field">
      <label>分类名称</label>
      <input id="newCatLabel" type="text" placeholder="例如：写作与内容 / 数据分析" />
    </div>
    <div class="field">
      <label>颜色</label>
      <input id="newCatColor" type="color" value="#3b82f6" style="height:36px;width:80px;padding:3px;" />
    </div>
    <div class="field">
      <label>简短说明（可选）</label>
      <input id="newCatDesc" type="text" placeholder="这个分类主要放哪类 Skill" />
    </div>
    <div class="modal-foot">
      <button class="btn" onclick="closeModals()">取消</button>
      <button class="btn btn-primary" id="saveCatBtn">创建</button>
    </div>
  </div>
</div>

<!-- Read SKILL.md Modal -->
<div class="modal-bg" id="mdModal">
  <div class="modal wide">
    <div class="modal-head">
      <span class="modal-title" id="mdTitle">SKILL.md</span>
      <button class="btn btn-sm" onclick="closeModals()">✕</button>
    </div>
    <div id="mdPath" style="font-family:var(--mono);font-size:11px;color:var(--fg-muted);word-break:break-all;"></div>
    <pre class="md-pre" id="mdBody"></pre>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
let DATA = { categories: [], skills: [] };
let CAT_MAP = {};
const state = { query: '', scope: 'user', source: 'all', category: 'all' };

const savedTheme = localStorage.getItem('sk-theme');
if (savedTheme) document.documentElement.dataset.theme = savedTheme;

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => t.classList.remove('show'), 1800);
}

function esc(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function catColor(id) { return (CAT_MAP[id] && CAT_MAP[id].fallback) || '#71717a'; }
function catLabel(id) { return (CAT_MAP[id] && CAT_MAP[id].label) || id; }

async function loadData(silent = false) {
  const res = await fetch('/api/skills');
  DATA = await res.json();
  CAT_MAP = Object.fromEntries(DATA.categories.map(c => [c.id, c]));
  const userCnt = DATA.skills.filter(s => !s.builtin).length;
  document.getElementById('metaSub').textContent =
    \`共 \${DATA.skills.length} 个 Skill（已安装 \${userCnt} · 内置 \${DATA.skills.length - userCnt}）· 扫描于 \${DATA.scannedAt}\`;
  render();
  if (!silent) showToast('已重新扫描本地目录');
}

function getScoped() {
  return DATA.skills.filter(s => {
    if (state.scope === 'user' && s.builtin) return false;
    if (state.scope === 'builtin' && !s.builtin) return false;
    if (state.source !== 'all' && !s.sources.some(x => x.id === state.source)) return false;
    if (state.query) {
      const q = state.query.toLowerCase();
      const hay = [
        s.name, s.folder, s.summary, s.description,
        catLabel(s.category), ...(s.tags || []), ...s.sources.map(x => x.label)
      ].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function render() {
  const scoped = getScoped();
  const counts = {};
  for (const s of scoped) counts[s.category] = (counts[s.category] || 0) + 1;

  const chips = [
    \`<button class="cat-chip \${state.category === 'all' ? 'active' : ''}" data-cat="all">全部 <span class="cat-cnt">\${scoped.length}</span></button>\`
  ];
  for (const c of DATA.categories) {
    const cnt = counts[c.id] || 0;
    if (cnt === 0 && state.category !== c.id && c.id === 'uncategorized') continue;
    chips.push(\`
      <button class="cat-chip \${state.category === c.id ? 'active' : ''}" data-cat="\${esc(c.id)}" title="\${esc(c.desc || '')}">
        <span class="cat-dot" style="background:\${esc(c.fallback || '#71717a')}"></span>
        <span>\${esc(c.label)}</span>
        <span class="cat-cnt">\${cnt}</span>
      </button>
    \`);
  }
  chips.push('<button class="cat-chip cat-add" id="openNewCatBtn">+ 新建分类</button>');
  document.getElementById('catBar').innerHTML = chips.join('');

  const visible = state.category === 'all' ? scoped : scoped.filter(s => s.category === state.category);
  const grid = document.getElementById('skillGrid');
  if (!visible.length) {
    grid.innerHTML = '<div class="empty">没有匹配的 Skill，试试切换范围或清空搜索词。</div>';
    return;
  }

  grid.innerHTML = visible.map(s => {
    const tags = (s.tags || []).map(t => \`<span class="tag-pill">\${esc(t)}</span>\`).join('');
    const srcs = s.sources.map(x =>
      \`<span class="src-pill \${x.junctionWarning ? 'warn' : ''}" title="\${esc(x.path)}\${x.junctionWarning ? ' (Junction可能被Antigravity跳过)' : ''}">\${esc(x.label)}\${x.junctionWarning ? ' ⚠' : ''}</span>\`
    ).join('');
    return \`
      <div class="card">
        <div class="card-top">
          <div class="name-wrap">
            <button class="pin-btn \${s.pinned ? 'pinned' : ''}" data-action="pin" data-name="\${esc(s.name)}" data-pinned="\${s.pinned ? '1' : '0'}" title="\${s.pinned ? '取消置顶' : '置顶'}">\${s.pinned ? '★' : '☆'}</button>
            <span class="skill-name">\${esc(s.name)}</span>
          </div>
          <span class="cat-badge">
            <span class="cat-dot" style="background:\${catColor(s.category)}"></span>
            \${esc(catLabel(s.category))}
          </span>
        </div>
        <div class="skill-desc" title="\${esc(s.summary)}">\${esc(s.summary)}</div>
        \${tags ? \`<div class="tags-row">\${tags}</div>\` : ''}
        <div class="sources-row">\${srcs}</div>
        <div class="card-foot">
          <div class="card-btns">
            <button class="btn btn-sm" data-action="edit" data-name="\${esc(s.name)}">改分类</button>
            <button class="btn btn-sm" data-action="read" data-name="\${esc(s.name)}" data-path="\${esc(s.primaryPath)}">文档</button>
            <button class="btn btn-sm" data-action="open" data-path="\${esc(s.primaryPath)}">目录</button>
          </div>
          <button class="btn btn-sm" data-action="copy" data-copy="/\${esc(s.name)}" title="复制标准指令 /\${esc(s.name)}">/\${esc(s.name)}</button>
        </div>
      </div>
    \`;
  }).join('');
}

function closeModals() {
  document.querySelectorAll('.modal-bg').forEach(m => m.classList.remove('open'));
}
window.closeModals = closeModals;

function openEditModal(name) {
  const s = DATA.skills.find(x => x.name === name);
  if (!s) return;
  document.getElementById('editTitle').textContent = \`编辑：\${s.name}\`;
  document.getElementById('editSkillName').value = s.name;
  document.getElementById('editCategory').innerHTML = DATA.categories
    .map(c => \`<option value="\${esc(c.id)}" \${c.id === s.category ? 'selected' : ''}>\${esc(c.label)}</option>\`)
    .join('');
  document.getElementById('editTags').value = (s.tags || []).join(', ');
  document.getElementById('editNote').value = s.summary || '';
  document.getElementById('editModal').classList.add('open');
}

document.getElementById('saveEditBtn').addEventListener('click', async () => {
  const name = document.getElementById('editSkillName').value;
  const category = document.getElementById('editCategory').value;
  const tags = document.getElementById('editTags').value.split(/[,，]/).map(x => x.trim()).filter(Boolean);
  const note = document.getElementById('editNote').value.trim();
  await fetch('/api/skill', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, category, tags, note }),
  });
  closeModals();
  await loadData(true);
  showToast(\`已更新 \${name}\`);
});

document.getElementById('saveCatBtn').addEventListener('click', async () => {
  const label = document.getElementById('newCatLabel').value.trim();
  const fallback = document.getElementById('newCatColor').value;
  const desc = document.getElementById('newCatDesc').value.trim();
  if (!label) return;
  await fetch('/api/category', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ label, fallback, desc }),
  });
  document.getElementById('newCatLabel').value = '';
  document.getElementById('newCatDesc').value = '';
  closeModals();
  await loadData(true);
  showToast(\`已创建分类「\${label}」\`);
});

document.getElementById('refreshBtn').addEventListener('click', () => loadData(false));
document.getElementById('themeBtn').addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
  document.documentElement.dataset.theme = next;
  localStorage.setItem('sk-theme', next);
});

document.getElementById('searchInput').addEventListener('input', e => {
  state.query = e.target.value.trim();
  document.getElementById('clearBtn').style.display = state.query ? 'block' : 'none';
  render();
});
document.getElementById('clearBtn').addEventListener('click', () => {
  document.getElementById('searchInput').value = '';
  state.query = '';
  document.getElementById('clearBtn').style.display = 'none';
  render();
});
document.getElementById('scopeGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  state.scope = btn.dataset.scope;
  state.category = 'all';
  document.querySelectorAll('#scopeGroup .seg-btn').forEach(b => b.classList.toggle('active', b === btn));
  render();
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
  render();
});
document.getElementById('catBar').addEventListener('click', e => {
  if (e.target.closest('#openNewCatBtn')) {
    document.getElementById('catModal').classList.add('open');
    setTimeout(() => document.getElementById('newCatLabel').focus(), 50);
    return;
  }
  const chip = e.target.closest('.cat-chip');
  if (!chip || !chip.dataset.cat) return;
  state.category = chip.dataset.cat;
  render();
});

document.getElementById('skillGrid').addEventListener('click', async e => {
  const btn = e.target.closest('[data-action]');
  if (!btn) return;
  const act = btn.dataset.action;
  if (act === 'copy') {
    const txt = btn.dataset.copy;
    let ok = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try { await navigator.clipboard.writeText(txt); ok = true; } catch {}
    }
    if (!ok) {
      const ta = document.createElement('textarea');
      ta.value = txt; ta.style.position = 'fixed'; ta.style.top = '-9999px';
      document.body.appendChild(ta); ta.select();
      try { ok = document.execCommand('copy'); } catch {}
      document.body.removeChild(ta);
    }
    const old = btn.textContent;
    btn.textContent = ok ? '已复制 ✓' : txt;
    if (ok) btn.classList.add('copied');
    setTimeout(() => { btn.textContent = old; btn.classList.remove('copied'); }, 1200);
  } else if (act === 'pin') {
    const pinned = btn.dataset.pinned !== '1';
    await fetch('/api/skill', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: btn.dataset.name, pinned }),
    });
    await loadData(true);
    showToast(pinned ? '已置顶' : '已取消置顶');
  } else if (act === 'edit') {
    openEditModal(btn.dataset.name);
  } else if (act === 'open') {
    await fetch('/api/open-folder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: btn.dataset.path }),
    });
    showToast('已打开文件夹');
  } else if (act === 'read') {
    const r = await fetch('/api/read-md', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: btn.dataset.path }),
    });
    const j = await r.json();
    document.getElementById('mdTitle').textContent = btn.dataset.name + ' / SKILL.md';
    document.getElementById('mdPath').textContent = btn.dataset.path;
    document.getElementById('mdBody').textContent = j.content || '读取失败';
    document.getElementById('mdModal').classList.add('open');
  }
});

document.querySelectorAll('.modal-bg').forEach(bg => {
  bg.addEventListener('click', e => { if (e.target === bg) closeModals(); });
});

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    closeModals();
  } else if (e.key === '/' && document.activeElement.tagName !== 'INPUT' && document.activeElement.tagName !== 'TEXTAREA') {
    e.preventDefault();
    document.getElementById('searchInput').focus();
  }
});

loadData(true);
</script>
</body>
</html>`;

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${HOST}:${PORT}`);

  try {
    if (req.method === 'GET' && url.pathname === '/') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
      return res.end(APP_HTML);
    }

    if (req.method === 'GET' && url.pathname === '/api/health') {
      return sendJson(res, 200, { ok: true, pid: process.pid, port: PORT });
    }

    if (req.method === 'POST' && url.pathname === '/api/shutdown') {
      sendJson(res, 200, { ok: true });
      setTimeout(() => process.exit(0), 50);
      return;
    }

    if (req.method === 'GET' && url.pathname === '/api/skills') {
      const cfg = loadConfig();
      const skills = scanAllSkills(cfg);
      return sendJson(res, 200, {
        categories: cfg.categories,
        skills,
        configPath: CONFIG_PATH,
        scannedAt: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
      });
    }

    if (req.method === 'POST' && url.pathname === '/api/skill') {
      const body = await readBody(req);
      if (!body.name) return sendJson(res, 400, { error: 'Missing name' });
      const cfg = loadConfig();
      const cur = cfg.overrides[body.name] || {};
      if (typeof body.category === 'string' && body.category) cur.category = body.category;
      if (Array.isArray(body.tags)) cur.tags = body.tags;
      if (typeof body.note === 'string') {
        if (body.note) cur.note = body.note;
        else delete cur.note;
      }
      if (typeof body.pinned === 'boolean') cur.pinned = body.pinned;
      cfg.overrides[body.name] = cur;
      saveConfig(cfg);
      return sendJson(res, 200, { ok: true, override: cur });
    }

    if (req.method === 'POST' && url.pathname === '/api/category') {
      const body = await readBody(req);
      const label = String(body.label || '').trim();
      if (!label) return sendJson(res, 400, { error: 'Missing label' });
      const cfg = loadConfig();
      const id = 'cat-' + Date.now().toString(36);
      const cat = {
        id,
        label,
        color: '--chart-1',
        fallback: body.fallback || '#3b82f6',
        desc: String(body.desc || '').trim(),
      };
      // Insert before uncategorized if present
      const idx = cfg.categories.findIndex(c => c.id === 'uncategorized');
      if (idx >= 0) cfg.categories.splice(idx, 0, cat);
      else cfg.categories.push(cat);
      saveConfig(cfg);
      return sendJson(res, 200, { ok: true, category: cat });
    }

    if (req.method === 'POST' && url.pathname === '/api/open-folder') {
      const body = await readBody(req);
      const allowed = getAllowedSkillPaths();
      if (!body.path || !allowed.has(body.path)) return sendJson(res, 403, { error: 'Not allowed' });
      if (process.platform === 'win32') {
        execFile('explorer.exe', [`/select,${body.path}`]);
      }
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'POST' && url.pathname === '/api/read-md') {
      const body = await readBody(req);
      const allowed = getAllowedSkillPaths();
      if (!body.path || !allowed.has(body.path)) return sendJson(res, 403, { error: 'Not allowed' });
      const content = fs.readFileSync(body.path, 'utf8');
      return sendJson(res, 200, { ok: true, content });
    }

    sendJson(res, 404, { error: 'Not found' });
  } catch (err) {
    sendJson(res, 500, { error: err.message });
  }
});

server.listen(PORT, HOST, () => {
  console.log(`Skill Catalog running at http://${HOST}:${PORT}`);
});
