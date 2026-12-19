#!/usr/bin/env node
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const MARK_FILE = 'MARK.md';
const MARK_THRESHOLD = 15;
const IS_WIN = process.platform === 'win32';

const PROTECTED_ROOT_NAMES = new Set(['.git', MARK_FILE]);

function print(line) {
  process.stdout.write(`${line}\n`);
}

function normRel(p) {
  let s = String(p || '').replace(/\\/g, '/').trim();
  while (s.startsWith('./')) s = s.slice(2);
  s = s.replace(/\/+/g, '/').replace(/^\/+/, '');
  if (s.endsWith('/') && s.length > 1) s = s.slice(0, -1);
  return s;
}

function cmpKey(p) {
  return IS_WIN ? normRel(p).toLowerCase() : normRel(p);
}

function isInside(child, parent) {
  const c = cmpKey(child);
  const p = cmpKey(parent);
  return c === p || c.startsWith(p + '/');
}

function isProperAncestor(parent, child) {
  const c = cmpKey(child);
  const p = cmpKey(parent);
  return c !== p && c.startsWith(p + '/');
}

function isProtectedPath(rel) {
  const k = cmpKey(rel);
  return k === '.git' || k.startsWith('.git/') || k === cmpKey(MARK_FILE);
}

function safeResolveRoot(explicitRoot) {
  if (explicitRoot) {
    return path.resolve(explicitRoot);
  }
  try {
    const out = execFileSync('git', ['rev-parse', '--show-toplevel'], {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    if (out) return path.resolve(out);
  } catch {
    // not a git repo
  }
  return process.cwd();
}

function assertSafeRoot(root) {
  const resolved = path.resolve(root);
  const home = path.resolve(os.homedir());
  const parsed = path.parse(resolved);
  const tmp = path.resolve(os.tmpdir());
  const blocked = new Set(
    [
      parsed.root,
      home,
      path.join(home, 'Desktop'),
      path.join(home, 'Downloads'),
      path.join(home, 'Documents'),
      tmp,
    ].map((d) => (IS_WIN ? path.resolve(d).toLowerCase() : path.resolve(d)))
  );
  const key = IS_WIN ? resolved.toLowerCase() : resolved;
  if (blocked.has(key)) {
    throw new Error(`Refusing to operate on generic OS directory: ${resolved}`);
  }
}

function getGitCommonDir(root) {
  try {
    const out = execFileSync('git', ['rev-parse', '--git-common-dir'], {
      cwd: root,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    if (!out) return null;
    return path.resolve(root, out);
  } catch {
    return null;
  }
}

function ensureGitExclude(root) {
  const commonDir = getGitCommonDir(root);
  if (!commonDir) return { isGit: false, updated: false };

  try {
    execFileSync('git', ['check-ignore', '-q', MARK_FILE], { cwd: root, stdio: 'ignore' });
    return { isGit: true, updated: false };
  } catch {
    // not ignored yet
  }
  try {
    execFileSync('git', ['ls-files', '--error-unmatch', MARK_FILE], { cwd: root, stdio: 'ignore' });
    return { isGit: true, updated: false };
  } catch {
    // not tracked
  }

  const excludePath = path.join(commonDir, 'info', 'exclude');
  fs.mkdirSync(path.dirname(excludePath), { recursive: true });
  let content = fs.existsSync(excludePath) ? fs.readFileSync(excludePath, 'utf8') : '';
  const lines = content.split(/\r?\n/);
  if (lines.some((l) => l.trim() === `/${MARK_FILE}` || l.trim() === MARK_FILE)) {
    return { isGit: true, updated: false };
  }
  if (content.length > 0 && !content.endsWith('\n')) content += '\n';
  content += `/${MARK_FILE}\n`;
  fs.writeFileSync(excludePath, content, 'utf8');
  return { isGit: true, updated: true };
}

function removeGitExclude(root) {
  const commonDir = getGitCommonDir(root);
  if (!commonDir) return false;
  const excludePath = path.join(commonDir, 'info', 'exclude');
  if (!fs.existsSync(excludePath)) return false;
  const content = fs.readFileSync(excludePath, 'utf8');
  const eol = content.includes('\r\n') ? '\r\n' : '\n';
  const lines = content.split(/\r?\n/);
  const filtered = lines.filter((l) => l.trim() !== `/${MARK_FILE}` && l.trim() !== MARK_FILE);
  if (filtered.length === lines.length) return false;
  fs.writeFileSync(excludePath, filtered.join(eol), 'utf8');
  return true;
}

function getGitUntracked(root) {
  const commonDir = getGitCommonDir(root);
  if (!commonDir) return null;
  const out = execFileSync(
    'git',
    ['status', '--porcelain=v1', '-z', '--untracked-files=normal'],
    { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }
  );
  const items = [];
  const entries = out.split('\0').filter(Boolean);
  for (let i = 0; i < entries.length; i++) {
    const entry = entries[i];
    const status = entry.slice(0, 2);
    const filePath = entry.slice(3);
    if (status.startsWith('R') || status.startsWith('C')) {
      i++; // skip rename/copy source
      continue;
    }
    if (status === '??') {
      const rel = normRel(filePath);
      if (rel && !isProtectedPath(rel)) items.push(rel);
    }
  }
  return items;
}

function getGitTrackedSet(root, relPaths) {
  const commonDir = getGitCommonDir(root);
  if (!commonDir || relPaths.length === 0) return new Set();
  const tracked = new Set();
  const chunkSize = 200;
  for (let i = 0; i < relPaths.length; i += chunkSize) {
    const chunk = relPaths.slice(i, i + chunkSize).map((p) => normRel(p));
    try {
      const out = execFileSync('git', ['ls-files', '-z', '--', ...chunk], {
        cwd: root,
        encoding: 'utf8',
        stdio: ['ignore', 'pipe', 'ignore'],
      });
      for (const f of out.split('\0').filter(Boolean)) {
        tracked.add(cmpKey(f));
      }
    } catch {
      // ignore ls-files failure
    }
  }
  return tracked;
}

function lstatSafe(fullPath) {
  try {
    return fs.lstatSync(fullPath);
  } catch {
    return null;
  }
}

function resolveInsideRoot(root, rel) {
  const cleaned = normRel(rel);
  if (!cleaned || cleaned === '.') {
    throw new Error(`Invalid empty/root path: "${rel}"`);
  }
  if (path.isAbsolute(rel) || /^[a-zA-Z]:/.test(rel)) {
    throw new Error(`Absolute path not allowed: "${rel}"`);
  }
  const segs = cleaned.split('/');
  if (segs.includes('..')) {
    throw new Error(`Path traversal not allowed: "${rel}"`);
  }
  const abs = path.resolve(root, ...segs);
  const relBack = path.relative(root, abs);
  if (relBack.startsWith('..') || path.isAbsolute(relBack)) {
    throw new Error(`Path escapes workspace root: "${rel}"`);
  }
  return abs;
}

function formatEntry(root, rel) {
  const r = normRel(rel);
  const abs = resolveInsideRoot(root, r);
  const st = lstatSafe(abs);
  if (st && st.isDirectory() && !st.isSymbolicLink()) return r + '/';
  return r;
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

function parseMarkFile(root) {
  const filePath = path.join(root, MARK_FILE);
  if (!fs.existsSync(filePath)) return null;
  const raw = fs.readFileSync(filePath, 'utf8');
  const lines = raw.split(/\r?\n/);
  let mode = 'mark';
  let updated = null;
  const drop = [];
  const keep = [];
  let section = null;

  for (const line of lines) {
    const t = line.trim();
    const modeMatch = t.match(/mode:\s*(mark|keep)/i);
    if (modeMatch) mode = modeMatch[1].toLowerCase();
    const timeMatch = t.match(/^>\s*(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?)/);
    if (timeMatch) updated = timeMatch[1];

    if (/^##\s+Drop\b/i.test(t)) {
      section = 'drop';
      continue;
    }
    if (/^##\s+Keep\b/i.test(t)) {
      section = 'keep';
      continue;
    }
    if (/^##\s+/.test(t)) {
      section = null;
      continue;
    }
    if (section && /^-\s+/.test(t)) {
      let item = t.replace(/^-\s+/, '').trim();
      // Strip optional backticks wrapping the path
      if (item.startsWith('`') && item.endsWith('`') && item.length >= 2) {
        item = item.slice(1, -1).trim();
      }
      const rel = normRel(item);
      if (rel && !isProtectedPath(rel)) {
        if (section === 'drop') drop.push(rel);
        else keep.push(rel);
      }
    }
  }

  return { mode, updated, drop, keep, filePath };
}

function dedupeKeepCase(arr) {
  const map = new Map();
  for (const item of arr) {
    const rel = normRel(item);
    if (!rel || isProtectedPath(rel)) continue;
    const k = cmpKey(rel);
    if (!map.has(k)) map.set(k, rel);
  }
  return [...map.values()].sort((a, b) => a.localeCompare(b));
}

function pruneRedundant(paths, oppositePaths = []) {
  const unique = dedupeKeepCase(paths);
  unique.sort((a, b) => a.split('/').length - b.split('/').length || a.localeCompare(b));
  const out = [];
  for (const p of unique) {
    const shadowedByParent = out.some((parent) => {
      if (!isInside(p, parent)) return false;
      const blocked = oppositePaths.some(
        (opp) => isProperAncestor(parent, opp) && isInside(p, opp)
      );
      return !blocked;
    });
    if (!shadowedByParent) out.push(p);
  }
  return out.sort((a, b) => a.localeCompare(b));
}

function classifyPath(rel, baseMode, dropList, keepList) {
  if (isProtectedPath(rel)) return 'keep';
  let bestLen = -1;
  let bestType = null;

  for (const d of dropList) {
    if (isInside(rel, d) && cmpKey(d).length > bestLen) {
      bestLen = cmpKey(d).length;
      bestType = 'drop';
    }
  }
  for (const k of keepList) {
    if (isInside(rel, k) && cmpKey(k).length > bestLen) {
      bestLen = cmpKey(k).length;
      bestType = 'keep';
    }
  }
  if (bestType) return bestType;
  return baseMode === 'keep' ? 'drop' : 'keep';
}

function listDirNames(absDir) {
  try {
    return fs.readdirSync(absDir);
  } catch {
    return [];
  }
}

function existsInRoot(root, rel) {
  try {
    return Boolean(lstatSafe(resolveInsideRoot(root, rel)));
  } catch {
    return false;
  }
}

/**
 * Given exact effective drop/keep intent, compute compact rules for targetMode ('mark' or 'keep').
 * Only recurses along ancestors of explicit rules so huge single-owner dirs are never walked.
 */
function buildRulesForMode(root, targetMode, sourceMode, rawDrop, rawKeep) {
  const allRules = [...rawDrop, ...rawKeep];
  const dropOut = [];
  const keepOut = [];

  function hasExceptionInside(rel, expectedStatus) {
    return allRules.some((r) => isProperAncestor(rel, r) && classifyPath(r, sourceMode, rawDrop, rawKeep) !== expectedStatus);
  }

  function visit(rel, isTop) {
    if (isProtectedPath(rel)) return;
    const status = classifyPath(rel, sourceMode, rawDrop, rawKeep);
    const desiredDefault = targetMode === 'keep' ? 'drop' : 'keep';
    const hasMixedChildren = hasExceptionInside(rel, status);

    const abs = resolveInsideRoot(root, rel);
    const st = lstatSafe(abs);
    const isDir = st && st.isDirectory() && !st.isSymbolicLink();

    if (!isDir || !hasMixedChildren) {
      if (status !== desiredDefault) {
        if (status === 'drop') dropOut.push(rel);
        else keepOut.push(rel);
      }
      return;
    }

    // Folder has mixed descendants.
    // Option 1: emit folder itself if non-default, plus explicit exceptions below it (only when few).
    const exceptions = [];
    const collectExceptions = (curRel, parentStatus) => {
      const curStatus = classifyPath(curRel, sourceMode, rawDrop, rawKeep);
      const curMixed = hasExceptionInside(curRel, curStatus);
      const curAbs = resolveInsideRoot(root, curRel);
      const curSt = lstatSafe(curAbs);
      const curIsDir = curSt && curSt.isDirectory() && !curSt.isSymbolicLink();
      if (curStatus !== parentStatus) {
        exceptions.push({ rel: curRel, status: curStatus });
      }
      if (curIsDir && curMixed) {
        for (const name of listDirNames(curAbs)) {
          const child = `${curRel}/${name}`;
          if (!isProtectedPath(child)) collectExceptions(child, curStatus);
        }
      }
    };
    for (const name of listDirNames(abs)) {
      const child = `${rel}/${name}`;
      if (!isProtectedPath(child)) collectExceptions(child, status);
    }

    if (status !== desiredDefault && exceptions.length > 0 && exceptions.length <= 5) {
      if (status === 'drop') dropOut.push(rel);
      else keepOut.push(rel);
      for (const ex of exceptions) {
        if (ex.status === 'drop') dropOut.push(ex.rel);
        else keepOut.push(ex.rel);
      }
      return;
    }

    // Otherwise expand children (never expands deeper than rule depth).
    if (isTop || isDir) {
      for (const name of listDirNames(abs)) {
        const child = `${rel}/${name}`;
        if (!isProtectedPath(child)) visit(child, false);
      }
    }
  }

  for (const name of listDirNames(root)) {
    if (!PROTECTED_ROOT_NAMES.has(name) && !isProtectedPath(name)) {
      visit(name, true);
    }
  }

  return {
    mode: targetMode,
    drop: pruneRedundant(dropOut, keepOut),
    keep: pruneRedundant(keepOut, dropOut),
  };
}

function nowStamp() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function formatMarkMd(root, plan) {
  const lines = ['# MARK', ''];
  if (plan.mode === 'mark') {
    lines.push(`> ${nowStamp()} | mode: mark`);
    lines.push('> Delete `Drop` except `Keep`.');
  } else {
    lines.push(`> ${nowStamp()} | mode: keep`);
    lines.push('> Keep `Keep` (and `.git/`), delete everything else (and `Drop`).');
  }

  if (plan.mode === 'mark') {
    if (plan.drop.length > 0) {
      lines.push('', '## Drop');
      for (const p of plan.drop) lines.push(`- ${formatEntry(root, p)}`);
    }
    if (plan.keep.length > 0) {
      lines.push('', '## Keep');
      for (const p of plan.keep) lines.push(`- ${formatEntry(root, p)}`);
    }
  } else {
    if (plan.keep.length > 0) {
      lines.push('', '## Keep');
      for (const p of plan.keep) lines.push(`- ${formatEntry(root, p)}`);
    }
    if (plan.drop.length > 0) {
      lines.push('', '## Drop');
      for (const p of plan.drop) lines.push(`- ${formatEntry(root, p)}`);
    }
  }

  return lines.join('\n') + '\n';
}

function collectClearTargets(root, parsed) {
  const targets = [];
  const allRules = [...parsed.drop, ...parsed.keep];

  function hasDifferentDescendant(rel, status) {
    return allRules.some(
      (r) => isProperAncestor(rel, r) && classifyPath(r, parsed.mode, parsed.drop, parsed.keep) !== status
    );
  }

  function visit(rel) {
    if (isProtectedPath(rel)) return;
    const status = classifyPath(rel, parsed.mode, parsed.drop, parsed.keep);
    const mixed = hasDifferentDescendant(rel, status);
    let abs;
    try {
      abs = resolveInsideRoot(root, rel);
    } catch {
      return;
    }
    const st = lstatSafe(abs);
    if (!st) return;
    const isDir = st.isDirectory() && !st.isSymbolicLink();

    if (!isDir || !mixed) {
      if (status === 'drop') targets.push({ rel, abs, isDir, st });
      return;
    }

    for (const name of listDirNames(abs)) {
      visit(`${rel}/${name}`);
    }
  }

  for (const name of listDirNames(root)) {
    if (!PROTECTED_ROOT_NAMES.has(name) && !isProtectedPath(name)) {
      visit(name);
    }
  }

  targets.sort((a, b) => a.rel.localeCompare(b.rel));
  return targets;
}

function measureEntry(abs, st, capBytes = 0, stats = { files: 0, bytes: 0, newerMtimeMs: 0 }) {
  if (!st) return stats;
  if (st.mtimeMs > stats.newerMtimeMs) stats.newerMtimeMs = st.mtimeMs;
  if (st.isSymbolicLink() || !st.isDirectory()) {
    stats.files += 1;
    stats.bytes += st.size || 0;
    return stats;
  }
  const names = listDirNames(abs);
  for (const name of names) {
    const child = path.join(abs, name);
    const cst = lstatSafe(child);
    if (!cst) continue;
    measureEntry(child, cst, capBytes, stats);
    if (stats.files > 50000) break; // bound work on gigantic trees
  }
  return stats;
}

function parseListFlag(args, flag) {
  const values = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === flag && args[i + 1] !== undefined) {
      const parts = args[i + 1].split(',').map((s) => s.trim()).filter(Boolean);
      values.push(...parts);
      i++;
    }
  }
  return values;
}

function getFlagValue(args, flag) {
  const idx = args.indexOf(flag);
  if (idx !== -1 && args[idx + 1] !== undefined) return args[idx + 1];
  return null;
}

function cmdStatus(args) {
  const root = safeResolveRoot(getFlagValue(args, '--root'));
  assertSafeRoot(root);
  const existing = parseMarkFile(root);
  const topNames = listDirNames(root).filter((n) => !PROTECTED_ROOT_NAMES.has(n));
  const gitUntracked = getGitUntracked(root);

  print(`root: ${root}`);
  print(`git: ${gitUntracked !== null ? 'yes' : 'no'}`);
  print(`top-level entries: ${topNames.length} (${topNames.slice(0, 20).map((n) => formatEntry(root, n)).join(', ')}${topNames.length > 20 ? ', ...' : ''})`);
  if (gitUntracked !== null) {
    print(`git untracked (collapsed): ${gitUntracked.length}${gitUntracked.length ? ' -> ' + gitUntracked.slice(0, 20).join(', ') + (gitUntracked.length > 20 ? ', ...' : '') : ''}`);
  }
  if (existing) {
    print(`MARK.md: mode=${existing.mode}, updated=${existing.updated || 'unknown'}, drop=${existing.drop.length}, keep=${existing.keep.length}`);
  } else {
    print('MARK.md: missing');
  }
}

function cmdWrite(args) {
  const root = safeResolveRoot(getFlagValue(args, '--root'));
  assertSafeRoot(root);
  const requestedMode = (getFlagValue(args, '--mode') || 'auto').toLowerCase();
  const useGitUntracked = args.includes('--git-untracked');
  const replace = args.includes('--replace');

  const addDrop = parseListFlag(args, '--drop').map(normRel).filter((p) => p && !isProtectedPath(p));
  const addKeep = parseListFlag(args, '--keep').map(normRel).filter((p) => p && !isProtectedPath(p));

  const existing = !replace ? parseMarkFile(root) : null;
  let sourceMode = existing ? existing.mode : 'mark';
  let dropList = existing ? existing.drop.filter((p) => existsInRoot(root, p)) : [];
  let keepList = existing ? existing.keep.filter((p) => existsInRoot(root, p)) : [];

  if (useGitUntracked) {
    const untracked = getGitUntracked(root);
    if (untracked) {
      for (const u of untracked) addDrop.push(u);
    }
  }

  // Apply explicit overrides: drop overrides exact keep; keep overrides exact drop.
  for (const d of addDrop) {
    resolveInsideRoot(root, d);
    keepList = keepList.filter((k) => cmpKey(k) !== cmpKey(d));
    if (!dropList.some((x) => cmpKey(x) === cmpKey(d))) dropList.push(d);
  }
  for (const k of addKeep) {
    resolveInsideRoot(root, k);
    dropList = dropList.filter((d) => cmpKey(d) !== cmpKey(k));
    if (!keepList.some((x) => cmpKey(x) === cmpKey(k))) keepList.push(k);
  }

  dropList = dedupeKeepCase(dropList.filter((p) => existsInRoot(root, p)));
  keepList = dedupeKeepCase(keepList.filter((p) => existsInRoot(root, p)));

  const topEntries = listDirNames(root).filter((n) => !PROTECTED_ROOT_NAMES.has(n));
  if (topEntries.length === 0) {
    print('empty: workspace has no files to mark.');
    return;
  }

  let plan;
  const candMark = buildRulesForMode(root, 'mark', sourceMode, dropList, keepList);
  const candKeep = buildRulesForMode(root, 'keep', sourceMode, dropList, keepList);
  const costMark = candMark.drop.length + candMark.keep.length;
  const costKeep = candKeep.keep.length + candKeep.drop.length;

  if (requestedMode === 'mark') {
    plan = candMark;
  } else if (requestedMode === 'keep') {
    plan = candKeep;
  } else if (!existing && dropList.length === 0 && keepList.length === 0) {
    // Baseline snapshot: record current user top-level items in keep mode.
    plan = {
      mode: 'keep',
      drop: [],
      keep: topEntries.sort((a, b) => a.localeCompare(b)),
    };
  } else if (costMark === 0) {
    plan = candKeep;
  } else if (costMark <= MARK_THRESHOLD || costMark <= costKeep) {
    plan = candMark;
  } else {
    plan = candKeep;
  }

  const excludeInfo = ensureGitExclude(root);
  const content = formatMarkMd(root, plan);
  const markPath = path.join(root, MARK_FILE);
  fs.writeFileSync(markPath, content, 'utf8');

  print(`wrote: ${markPath}`);
  print(`mode: ${plan.mode} (mark=${costMark}, keep=${costKeep}, threshold=${MARK_THRESHOLD})`);
  if (plan.drop.length) print(`drop (${plan.drop.length}): ${plan.drop.map((p) => formatEntry(root, p)).join(', ')}`);
  if (plan.keep.length) print(`keep (${plan.keep.length}): ${plan.keep.map((p) => formatEntry(root, p)).join(', ')}`);
  if (excludeInfo.updated) print(`git-exclude: added /${MARK_FILE}`);
}

function cmdClear(args) {
  const root = safeResolveRoot(getFlagValue(args, '--root'));
  assertSafeRoot(root);
  const yes = args.includes('--yes') || args.includes('-y');
  const keepMd = args.includes('--keep-md');
  const forceTracked = args.includes('--force-tracked');
  const useGitUntracked = args.includes('--git-untracked');
  const addDrop = parseListFlag(args, '--drop').map(normRel).filter((p) => p && !isProtectedPath(p));

  const parsed = parseMarkFile(root);
  if (!parsed) {
    const candidates = [...addDrop];
    if (useGitUntracked) {
      const untracked = getGitUntracked(root);
      if (untracked) candidates.push(...untracked);
    }
    const existingCandidates = pruneRedundant(candidates.filter((p) => existsInRoot(root, p)));

    if (existingCandidates.length === 0) {
      const topNames = listDirNames(root).filter((n) => !PROTECTED_ROOT_NAMES.has(n));
      const preview = topNames.slice(0, 30).map((n) => formatEntry(root, n));
      print(`missing: no MARK.md found and no inferred generated items.`);
      if (preview.length > 0) {
        print(`top-level (${topNames.length}):`);
        for (const label of preview) print(`- ${label}`);
        if (topNames.length > 30) print(`- ... (${topNames.length - 30} more)`);
        print('action: confirm which folders/files to delete, then re-run with --drop <paths> --yes.');
      } else {
        print('empty: workspace has no files.');
      }
      return;
    }

    const candTargets = existingCandidates
      .map((rel) => {
        const abs = resolveInsideRoot(root, rel);
        const st = lstatSafe(abs);
        if (!st) return null;
        return { rel, abs, isDir: st.isDirectory() && !st.isSymbolicLink(), st };
      })
      .filter(Boolean);
    const trackedSet = getGitTrackedSet(root, candTargets.map((t) => t.rel));

    let totalBytes = 0;
    let totalFiles = 0;
    let trackedCount = 0;
    const annotated = candTargets.map((t) => {
      const isTracked = trackedSet.has(cmpKey(t.rel)) || [...trackedSet].some((tr) => isProperAncestor(t.rel, tr));
      const stats = measureEntry(t.abs, t.st);
      if (isTracked) trackedCount++;
      totalBytes += stats.bytes;
      totalFiles += stats.files;
      return { ...t, isTracked, stats };
    });

    if (!yes) {
      print(`preview (no MARK.md, dry-run): targets=${annotated.length}, files~=${totalFiles}, size~=${formatBytes(totalBytes)}`);
      if (trackedCount) print(`warning: ${trackedCount} target(s) contain git-tracked files (skipped unless --force-tracked)`);
      for (const t of annotated) {
        const suffix = t.isTracked ? ' [TRACKED]' : '';
        const label = t.isDir ? `${t.rel}/` : t.rel;
        print(`- ${label} (${formatBytes(t.stats.bytes)})${suffix}`);
      }
      print('action: ask user confirmation before deleting.');
      return;
    }

    let deleted = 0;
    let skippedTracked = 0;
    for (const t of annotated) {
      if (t.isTracked && !forceTracked) {
        skippedTracked++;
        print(`skip [TRACKED]: ${t.rel}`);
        continue;
      }
      const st = lstatSafe(t.abs);
      if (!st) continue;
      if (st.isSymbolicLink()) fs.unlinkSync(t.abs);
      else if (st.isDirectory()) fs.rmSync(t.abs, { recursive: true, force: true });
      else fs.rmSync(t.abs, { force: true });
      deleted++;
    }
    print(`cleared (no MARK.md): ${deleted} target(s) (${formatBytes(totalBytes)})${skippedTracked ? `, skipped ${skippedTracked} tracked` : ''}`);
    return;
  }

  const markStat = lstatSafe(parsed.filePath);
  const markMtimeMs = markStat ? markStat.mtimeMs : 0;
  const targets = collectClearTargets(root, parsed);
  const trackedSet = getGitTrackedSet(root, targets.map((t) => t.rel));

  let totalBytes = 0;
  let totalFiles = 0;
  let trackedCount = 0;
  let newerCount = 0;

  const annotated = targets.map((t) => {
    const isTracked = trackedSet.has(cmpKey(t.rel)) || [...trackedSet].some((tr) => isProperAncestor(t.rel, tr));
    const stats = measureEntry(t.abs, t.st);
    const isNewer = markMtimeMs > 0 && stats.newerMtimeMs > markMtimeMs + 2000;
    if (isTracked) trackedCount++;
    if (isNewer) newerCount++;
    totalBytes += stats.bytes;
    totalFiles += stats.files;
    return { ...t, isTracked, isNewer, stats };
  });

  if (!yes) {
    print(`preview (dry-run): mode=${parsed.mode}, targets=${annotated.length}, files~=${totalFiles}, size~=${formatBytes(totalBytes)}`);
    if (trackedCount) print(`warning: ${trackedCount} target(s) contain git-tracked files (skipped unless --force-tracked)`);
    if (newerCount) print(`warning: ${newerCount} target(s) modified after MARK.md`);
    for (const t of annotated) {
      const flags = [];
      if (t.isTracked) flags.push('TRACKED');
      if (t.isNewer) flags.push('NEWER');
      const suffix = flags.length ? ` [${flags.join(',')}]` : '';
      const label = t.isDir ? `${t.rel}/` : t.rel;
      print(`- ${label} (${formatBytes(t.stats.bytes)})${suffix}`);
    }
    if (annotated.length === 0) {
      print('(nothing to delete)');
    }
    print(`mark-file: ${keepMd ? 'keep' : 'remove'} MARK.md`);
    return;
  }

  let deleted = 0;
  let skippedTracked = 0;
  for (const t of annotated) {
    if (t.isTracked && !forceTracked) {
      skippedTracked++;
      print(`skip [TRACKED]: ${t.rel}`);
      continue;
    }
    const st = lstatSafe(t.abs);
    if (!st) continue;
    if (st.isSymbolicLink()) {
      fs.unlinkSync(t.abs);
    } else if (st.isDirectory()) {
      fs.rmSync(t.abs, { recursive: true, force: true });
    } else {
      fs.rmSync(t.abs, { force: true });
    }
    deleted++;
  }

  let removedMd = false;
  let cleanedExclude = false;
  if (!keepMd && fs.existsSync(parsed.filePath) && skippedTracked === 0) {
    fs.rmSync(parsed.filePath, { force: true });
    removedMd = true;
    cleanedExclude = removeGitExclude(root);
  }

  print(`cleared: ${deleted} target(s) (${formatBytes(totalBytes)})${skippedTracked ? `, skipped ${skippedTracked} tracked` : ''}${removedMd ? ', removed MARK.md' : ''}${cleanedExclude ? ', cleaned git exclude' : ''}`);
}

const [cmd, ...rest] = process.argv.slice(2);
try {
  if (cmd === 'status') cmdStatus(rest);
  else if (cmd === 'write') cmdWrite(rest);
  else if (cmd === 'clear') cmdClear(rest);
  else {
    console.error('Usage: node mark.mjs <status|write|clear> [options]');
    process.exit(1);
  }
} catch (err) {
  console.error(`error: ${err.message}`);
  process.exit(1);
}
