#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const home = os.homedir();
const filesToCopy = ['SKILL.md', path.join('agents', 'openai.yaml')];

function resolveRealSafe(targetPath) {
  try {
    return fs.realpathSync(targetPath).toLowerCase();
  } catch {
    return path.resolve(targetPath).toLowerCase();
  }
}

function collectTargetSkillRoots() {
  const roots = [
    path.join(home, '.agents', 'skills'),
    path.join(home, '.claude', 'skills'),
    path.join(home, '.codex', 'skills'),
    path.join(home, '.gemini', 'config', 'skills'),
    path.join(home, '.gemini', 'antigravity-cli', 'skills'),
  ];

  const seenReal = new Set(roots.map((r) => resolveRealSafe(r)));
  const t3Root = path.join(home, '.t3', 'userdata', 'providers', 'antigravity');
  if (fs.existsSync(t3Root)) {
    for (const entry of fs.readdirSync(t3Root, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue;
      const skillsDir = path.join(t3Root, entry.name, 'config', 'skills');
      const real = resolveRealSafe(skillsDir);
      if (!seenReal.has(real)) {
        seenReal.add(real);
        roots.push(skillsDir);
      }
    }
  }
  return roots;
}

function installSkillTo(skillDir) {
  // Replace symlink/junction if one exists so Antigravity on Windows reads real files reliably
  try {
    const st = fs.lstatSync(skillDir);
    if (st.isSymbolicLink()) {
      fs.unlinkSync(skillDir);
    }
  } catch {
    // does not exist yet
  }

  for (const rel of filesToCopy) {
    const src = path.join(__dirname, rel);
    const dst = path.join(skillDir, rel);
    fs.mkdirSync(path.dirname(dst), { recursive: true });
    fs.copyFileSync(src, dst);
  }
}

const isCheck = process.argv.includes('--check');
const roots = collectTargetSkillRoots();

for (const root of roots) {
  const target = path.join(root, 'mem');
  if (isCheck) {
    const ok = filesToCopy.every((rel) => fs.existsSync(path.join(target, rel)));
    console.log(`${ok ? 'OK  ' : 'MISS'} ${target}`);
  } else {
    installSkillTo(target);
    console.log(`SYNC ${target}`);
  }
}
